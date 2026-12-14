from time import monotonic, sleep

from fastapi.testclient import TestClient

from api.main import create_app
from src.config import Settings


def test_session_lifecycle(tmp_path):
    settings = Settings(research_mode="offline", research_db=str(tmp_path / "test.sqlite"))
    with TestClient(create_app(settings)) as client:
        assert client.get("/health").json()["mode"] == "offline"
        assert client.post("/sessions", json={"objective": "  "}).status_code == 422
        response = client.post("/sessions", json={
            "objective": "Compare Cedar and Flint telemetry", "depth": "quick"})
        assert response.status_code == 202
        session = response.json()["id"]
        path = "/sessions/" + session
        deadline = monotonic() + 10
        while monotonic() < deadline:
            detail = client.get(path).json()
            if detail["status"] not in {"queued", "running"}:
                break
            sleep(0.02)
        assert detail["status"] == "completed"
        markdown = client.get(path + "/report")
        assert markdown.status_code == 200
        assert "[S1](https://fixtures.researchpilot.example/" in markdown.text
        pdf = client.get(path + "/report?format=pdf")
        assert pdf.headers["content-type"] == "application/pdf"
        assert pdf.content.startswith(b"%PDF-")
        assert b"/URI" in pdf.content
        assert b"https://fixtures.researchpilot.example/" in pdf.content
        assert client.get("/sessions").json()[0]["id"] == session
    with TestClient(create_app(settings)) as client:
        assert client.get(path).json()["status"] == "completed"
        assert client.delete(path).status_code == 204
        assert client.get(path).status_code == 404


def test_live_mode_requires_credentials(tmp_path):
    settings = Settings(research_mode="live", research_db=str(tmp_path / "test.sqlite"),
                        groq_api_key=None, tavily_api_key=None)
    with TestClient(create_app(settings)) as client:
        response = client.post("/sessions", json={"objective": "Compare two examples"})
        assert response.status_code == 503
