"""FastAPI service. Run one worker per session database."""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Response

from api.schemas import JobAccepted, SessionDetail, SessionSummary
from src.config import Settings
from src.graph import run
from src.persistence import Sessions
from src.reporting.export import pdf_bytes
from src.state import Request

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        app.state.sessions = Sessions(config.research_db)
        app.state.sessions.recover()
        app.state.jobs = set()
        yield
        jobs = list(app.state.jobs)
        for job in jobs:
            job.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)

    app = FastAPI(title="ResearchPilot AI", version="1.0.0", lifespan=lifespan)

    async def execute(session_id: str, request: Request):
        store = app.state.sessions
        try:
            state = await run(request, config, lambda state: store.update(session_id, "running", state))
            status = "limited" if any(event.status == "limited" for event in state["events"]) else "completed"
            store.update(session_id, status, state)
            logger.info("research_finished session=%s status=%s calls=%d", session_id, status, state["calls"])
        except asyncio.CancelledError:
            store.update(session_id, "failed", error="Worker shut down.")
            raise
        except Exception as exc:
            logger.error("research_failed session=%s error_type=%s", session_id, type(exc).__name__)
            store.update(session_id, "failed", error="Workflow failed. Check the server log.")

    def lookup(session_id: str):
        row = app.state.sessions.get(session_id)
        if row is None:
            raise HTTPException(404, detail={"code": "session_not_found"})
        return row

    @app.get("/health")
    async def health():
        return {"status": "ok", "mode": config.research_mode}

    @app.post("/sessions", status_code=202, response_model=JobAccepted)
    async def start(request: Request):
        if config.research_mode == "live" and not (config.groq_api_key and config.tavily_api_key):
            raise HTTPException(503, detail={"code": "provider_credentials_missing"})
        if len(app.state.jobs) >= 4:
            raise HTTPException(429, detail={"code": "worker_capacity_reached"})
        session_id = app.state.sessions.create(request, config.research_mode)
        job = asyncio.create_task(execute(session_id, request))
        app.state.jobs.add(job)
        job.add_done_callback(app.state.jobs.discard)
        return JobAccepted(id=session_id)

    @app.get("/sessions", response_model=list[SessionSummary])
    async def list_sessions(limit: int = Query(30, ge=1, le=100)):
        return app.state.sessions.list(limit)

    @app.get("/sessions/{session_id}", response_model=SessionDetail)
    async def status(session_id: str):
        return lookup(session_id)

    @app.get("/sessions/{session_id}/report", responses={
        200: {"content": {"text/markdown": {}, "application/pdf": {}}}})
    async def report(session_id: str, format: str = Query("md", pattern="^(md|pdf)$")):
        row = lookup(session_id)
        if row["status"] not in {"completed", "limited"}:
            raise HTTPException(409, detail={"code": "report_unavailable"})
        markdown = row["snapshot"]["report"]
        media = "application/pdf" if format == "pdf" else "text/markdown"
        content = await asyncio.to_thread(pdf_bytes, markdown) if format == "pdf" else markdown
        return Response(content, media_type=media,
                        headers={"Content-Disposition": f'attachment; filename="research.{format}"'})

    @app.delete("/sessions/{session_id}", status_code=204)
    async def delete(session_id: str):
        lookup(session_id)
        if not app.state.sessions.delete(session_id):
            raise HTTPException(409, detail={"code": "session_active"})
        return Response(status_code=204)

    return app


app = create_app()
