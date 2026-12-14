"""Assemble and run the bounded research workflow."""
import asyncio
import logging
from collections.abc import Callable
from time import perf_counter as monotonic
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph

from src.agents.analyst import extract
from src.agents.critic import assess
from src.agents.planner import fallback_plan
from src.agents.researcher import research
from src.agents.writer import write
from src.config import Settings
from src.llm_provider import GroqModel, Model
from src.state import Agent, Assessment, Claim, Event, Findings, Plan, Request, Review, Source, State, Task
from src.tools.web_search import FixtureSearch, SearchProvider, Tavily

logger = logging.getLogger(__name__)
Observer = Callable[[State], None]


def initial(request: Request) -> State:
    return State(request=request, tasks=[], task_status={}, queries=[], searched=[], sources=[],
                 findings=Findings(claims=[], contradictions=[]),
                 review=Review(assessments=[], followups=[], limitations=[]),
                 events=[], errors=[], iterations=0, calls=0, tokens=None, report="")


def providers(settings: Settings) -> tuple[SearchProvider, Model | None]:
    if settings.research_mode == "offline":
        return FixtureSearch(), None
    if not settings.groq_api_key or not settings.tavily_api_key:
        raise ValueError("Live mode requires GROQ_API_KEY and TAVILY_API_KEY.")
    return (Tavily(settings.tavily_api_key.get_secret_value()),
            GroqModel(settings.groq_model, settings.groq_api_key.get_secret_value()))


async def run(request: Request, settings: Settings, observer: Observer | None = None,
              search_provider: SearchProvider | None = None) -> State:
    search, model = providers(settings)
    if search_provider is not None:
        search = search_provider
    started = monotonic()
    deadline = started + request.timeout_seconds
    latest = initial(request)
    last_verified = latest
    attempted: list[str] = []

    async def generate(state, schema, instruction, payload):
        if model is None:
            return None, {}
        try:
            result, tokens = await model.generate(schema, instruction, payload)
            return result, {"tokens": (state["tokens"] or 0) + tokens} if tokens is not None else {}
        except Exception as exc:
            logger.warning("model_failed schema=%s error_type=%s", schema.__name__, type(exc).__name__)
            return None, {"errors": [*state["errors"], f"{schema.__name__} provider call failed."]}

    async def planner(state):
        plan, updates = await generate(state, Plan,
            "Decompose the objective into up to four actionable tasks with concise web queries.",
            {"objective": request.objective, "depth": request.depth})
        fallback = fallback_plan(request.objective, request.depth)
        limit = {"quick": 1, "standard": 2, "deep": 4}[request.depth]
        tasks = [task for task in (plan or fallback).tasks if task.query.strip()][:limit]
        tasks = tasks or fallback.tasks
        queries = [task.query.strip()[:400] for task in tasks]
        return {**updates, "tasks": tasks, "queries": queries,
                "task_status": dict.fromkeys(queries, "pending")}

    async def researcher(state):
        return await research(state, search, deadline, attempted.append)

    async def analyst(state):
        evidence = [source.model_dump(mode="json") for source in state["sources"]]
        findings, updates = await generate(state, Findings,
            "Extract up to 24 relevant claims with an exact excerpt and source ID each. "
            "Identify comparisons, opportunities, risks and possible contradictions.",
            {"objective": request.objective, "sources": evidence})
        if findings:
            findings = Findings(claims=findings.claims[:24], contradictions=findings.contradictions[:8])
        fallback = extract(state["sources"]) if model is None else Findings(claims=[], contradictions=[])
        return {**updates, "findings": findings or fallback,
                "review": Review(assessments=[], followups=[], limitations=[])}

    async def critic(state):
        review, updates = await generate(state, Review,
            "For every claim, use supported for contextual entailment, relevant for direct "
            "relevance to the objective, contradictory for unresolved comparable evidence "
            "that disagrees, and quality for source authority and recency. Mark relevance "
            "explicitly, including false for incidental mentions. Explain each decision "
            "briefly and give targeted follow-up queries for missing or disputed evidence. "
            "Claim indexes are zero-based.",
            {"objective": request.objective,
             "claims": [claim.model_dump() for claim in state["findings"].claims],
             "contradictions": state["findings"].contradictions,
             "sources": [source.model_dump(mode="json") for source in state["sources"]]})
        review = assess(state, review, live=model is not None)
        searched = {query.casefold() for query in state["searched"]}
        followups = [query.strip()[:400] for query in review.followups
                     if query.strip() and query.strip()[:400].casefold() not in searched]
        return {**updates, "review": review, "queries": followups}

    async def writer(state):
        return write(state, settings.research_mode)

    def route(state):
        if (state["queries"] and monotonic() < deadline
                and state["iterations"] < request.max_iterations
                and state["calls"] < request.max_queries
                and len(state["sources"]) < request.max_sources):
            return "researcher"
        return "writer"

    def record(agent: Agent, operation):
        async def node(state):
            nonlocal latest, last_verified
            event = Event(agent=agent, status="running", detail=f"Running {agent}",
                          elapsed_ms=round((monotonic() - started) * 1000, 2))
            latest = {**state, "events": [*state["events"], event]}
            if observer:
                observer(latest)
            updates = await operation(state)
            detail = f"Completed {agent}"
            if agent == "critic":
                detail = ("Follow-up requested: " + " | ".join(updates["queries"])
                          if updates["queries"] else "Verification complete; no new follow-up query")
            done = event.model_copy(update={"status": "complete", "detail": detail,
                "elapsed_ms": round((monotonic() - started) * 1000, 2)})
            updates["events"] = [*latest["events"], done]
            latest = {**state, **updates}
            if agent == "critic":
                last_verified = latest
            if observer:
                observer(latest)
            return updates
        return node

    graph = StateGraph(State)
    for name, operation in [("planner", planner), ("researcher", researcher),
                            ("analyst", analyst), ("critic", critic), ("writer", writer)]:
        graph.add_node(name, record(name, operation))
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "analyst")
    graph.add_edge("analyst", "critic")
    graph.add_conditional_edges("critic", route, {"researcher": "researcher", "writer": "writer"})
    graph.add_edge("writer", END)
    checkpoint_models = (Request, Task, Source, Claim, Findings, Assessment, Review, Event)
    serializer = JsonPlusSerializer(allowed_msgpack_modules=[
        (schema.__module__, schema.__name__) for schema in checkpoint_models
    ])
    compiled = graph.compile(checkpointer=InMemorySaver(serde=serializer))
    try:
        async with asyncio.timeout_at(asyncio.get_running_loop().time() + max(0, deadline - monotonic())):
            return await compiled.ainvoke(latest, {"configurable": {"thread_id": uuid4().hex},
                                                "recursion_limit": 8 + 4 * request.max_iterations})
    except TimeoutError:
        latest = {**latest, "findings": last_verified["findings"],
                  "review": last_verified["review"], "searched": attempted, "calls": len(attempted),
                  "errors": [*latest["errors"], "Execution deadline reached."]}
        if latest["events"]:
            latest["events"] = [*latest["events"][:-1], latest["events"][-1].model_copy(
                update={"status": "limited", "detail": "Execution deadline reached",
                        "elapsed_ms": round((monotonic() - started) * 1000, 2)})]
        return {**latest, **write(latest, settings.research_mode)}
