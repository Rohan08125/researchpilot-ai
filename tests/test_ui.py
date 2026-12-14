"""Exercise Streamlit's form and report view against the actual API app."""
from pathlib import Path

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from api.main import create_app
from src.config import Settings


def test_research_view(tmp_path, monkeypatch):
    settings = Settings(research_mode="offline", research_db=str(tmp_path / "ui.sqlite"))
    with TestClient(create_app(settings)) as client:
        def request(method, url, *, timeout=None, **kwargs):
            return client.request(method, "/" + url.split("/", 3)[-1], **kwargs)

        monkeypatch.setattr("httpx.request", request)
        app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py",
                                default_timeout=45).run()
        assert not app.exception
        assert app.title[0].value == "ResearchPilot AI"
        app.text_area[0].set_value("Compare Cedar and Flint telemetry")
        app.button[0].click().run()
        assert not app.exception
        assert client.get("/sessions").json()
