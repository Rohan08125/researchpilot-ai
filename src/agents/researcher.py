import logging
from asyncio import timeout
from collections.abc import Callable
from time import perf_counter

from src.state import State
from src.tools.web_search import SearchInput, SearchProvider, merge_sources

logger = logging.getLogger(__name__)


async def research(state: State, provider: SearchProvider, deadline: float,
                   on_attempt: Callable[[str], None] | None = None) -> dict:
    request = state["request"]
    sources = list(state["sources"])
    searched = list(state["searched"])
    errors = list(state["errors"])
    task_status = dict(state["task_status"])
    for query in state["queries"]:
        if (perf_counter() >= deadline or len(searched) >= request.max_queries
                or len(sources) >= request.max_sources):
            break
        if query.casefold() in {item.casefold() for item in searched}:
            continue
        searched.append(query)
        if on_attempt:
            on_attempt(query)
        try:
            async with timeout(max(0, deadline - perf_counter())):
                results = await provider.search(SearchInput(query=query, limit=min(
                    20, request.max_sources - len(sources))))
            task_status[query] = "searched" if results else "no_evidence"
            if not results:
                errors.append("A search returned no usable sources.")
            sources = merge_sources(sources, results, request.max_sources)
        except Exception as exc:
            task_status[query] = "failed"
            logger.warning("search_failed error_type=%s", type(exc).__name__)
            errors.append(f"Search request failed ({type(exc).__name__}).")
    return {"sources": sources, "searched": searched, "calls": len(searched),
            "errors": errors, "iterations": state["iterations"] + 1, "task_status": task_status}
