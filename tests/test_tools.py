import asyncio

import httpx
import pytest
from pydantic import ValidationError

from src.tools.calculator import Calculation, calculate
from src.tools.content_fetcher import FetchInput, fetch_text
from src.tools.web_search import SearchInput, Tavily


def test_calculator():
    assert calculate(Calculation(operation="divide", left=12, right=3)) == 4
    with pytest.raises(ValidationError):
        Calculation(operation="multiply", left=float("inf"), right=3)


@pytest.mark.parametrize("url, origins", [
    ("https://localhost/", {}),
    ("https://127.0.0.1/", {"127.0.0.1": "127.0.0.1"}),
    ("https://public.example/", {"public.example": "192.168.1.1"}),
    ("https://public.example:8443/", {"public.example": "8.8.8.8"}),
    ("https://user@public.example/", {"public.example": "8.8.8.8"}),
])
def test_fetch_rejects_untrusted_origins(url, origins):
    with pytest.raises(ValueError):
        asyncio.run(fetch_text(FetchInput(url=url), origins))


def test_file_urls_fail_validation():
    with pytest.raises(ValidationError):
        FetchInput(url="file:///example.txt")


def test_fetch_uses_pinned_address_and_hostname(monkeypatch):
    def respond(request):
        assert request.url.host == "8.8.8.8"
        assert request.headers["host"] == "public.example"
        assert request.extensions["sni_hostname"] == "public.example"
        return httpx.Response(200, text="Pinned transport fixture.")

    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs:
                        original(transport=httpx.MockTransport(respond), **kwargs))
    source = FetchInput(url="https://public.example/dataset.txt")
    assert asyncio.run(fetch_text(source, {"public.example": "8.8.8.8"})) == (
        "Pinned transport fixture."
    )


def test_search_request_and_invalid_results(monkeypatch):
    def respond(request):
        assert str(request.url) == "https://api.tavily.com/search"
        assert request.headers["authorization"] == "Bearer fixture-key"
        return httpx.Response(200, json={"results": [
            {"url": "file:///tmp/invalid", "content": "invalid"},
            {"url": "https://example.com", "title": "Evidence", "raw_content": "A source."},
        ]})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs:
                        original(transport=httpx.MockTransport(respond), **kwargs))
    sources = asyncio.run(Tavily("fixture-key").search(SearchInput(query="trial", limit=2)))
    assert len(sources) == 1
    assert sources[0].content == "A source."
