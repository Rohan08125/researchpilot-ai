"""Bounded search providers and source normalization."""
import json
import re
from hashlib import sha256
from pathlib import Path
from typing import Protocol
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from pydantic import BaseModel, Field, HttpUrl, ValidationError

from src.state import Source


class SearchInput(BaseModel):
    query: str = Field(min_length=1, max_length=400)
    limit: int = Field(ge=1, le=20)


class SearchProvider(Protocol):
    async def search(self, request: SearchInput) -> list[Source]: ...


def source_from_result(result: dict) -> Source:
    url = HttpUrl(result["url"])
    if url.username or url.password:
        raise ValueError("Credentials in source URL")
    parts = urlsplit(str(url))
    params = [(k, v) for k, v in parse_qsl(parts.query) if not k.startswith("utm_")]
    canonical = urlunsplit((parts.scheme, parts.netloc, parts.path,
                           urlencode(sorted(params)), ""))
    content = result.get("raw_content") or result.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Missing evidence")
    return Source(id=sha256(canonical.encode()).hexdigest()[:16], url=canonical,
                  title=str(result.get("title") or url.host)[:250],
                  content=content.strip()[:3000],
                  published=result.get("published_date"))


def merge_sources(existing: list[Source], new: list[Source], limit: int) -> list[Source]:
    merged = {source.id: source for source in existing}
    contents = {" ".join(source.content.casefold().split()) for source in existing}
    for source in new:
        signature = " ".join(source.content.casefold().split())
        if source.id not in merged and signature not in contents:
            merged[source.id] = source
            contents.add(signature)
    return list(merged.values())[:limit]


class Tavily:
    def __init__(self, key: str):
        self.key = key

    async def search(self, request: SearchInput) -> list[Source]:
        async with httpx.AsyncClient(timeout=12, trust_env=False) as client:
            response = await client.post("https://api.tavily.com/search",
                headers={"Authorization": f"Bearer {self.key}"},
                json={"query": request.query, "max_results": request.limit,
                      "search_depth": "basic", "include_raw_content": "markdown",
                      "include_published_date": True})
            response.raise_for_status()
        sources = []
        for result in response.json()["results"]:
            try:
                if isinstance(result, dict):
                    sources.append(source_from_result(result))
            except (KeyError, ValueError, ValidationError):
                continue
        return sources


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.casefold())) - {
        "a", "an", "the", "of", "and", "for", "what", "compare", "research",
        "analyse", "analyze", "in", "is", "are", "their", "to", "with", "how"
    }


class FixtureSearch:
    def __init__(self):
        path = Path(__file__).resolve().parents[2] / "evaluation" / "fixtures" / "corpus.json"
        self.documents = json.loads(path.read_text(encoding="utf-8"))

    async def search(self, request: SearchInput) -> list[Source]:
        terms = words(request.query)
        ranked = sorted(self.documents, key=lambda doc: -len(terms & words(doc["title"])))
        return [source_from_result(doc) for doc in ranked
                if terms & words(doc["title"])][:request.limit]
