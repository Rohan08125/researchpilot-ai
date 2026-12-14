"""Run the independent fixture benchmark without provider credentials."""
import asyncio
import csv
import json
import re
from pathlib import Path
from statistics import mean
from time import perf_counter

from evaluation.evaluate import ROOT, plt, single_pass
from src.agents.critic import normalize, traceable
from src.config import Settings
from src.graph import run
from src.state import Request
from src.tools.web_search import source_from_result, words


class ChallengeSearch:
    """Rank a task's frozen corpus with a common keyword matcher and fixture limits."""

    def __init__(self, task):
        self.task = task

    async def search(self, request):
        query = words(request.query)
        scenario = self.task["scenario"]
        if scenario == "failure" and request.query == self.task["objective"]:
            raise OSError("Scripted first-query outage")
        ranked = sorted(self.task["documents"], key=lambda doc: -len(query & words(doc["title"])))
        # Model a provider that returns a short result page for some topics.
        limit = 1 if scenario in {"retry", "baseline", "failure", "cap"} else request.limit
        return [source_from_result(doc) for doc in ranked[:min(limit, request.limit)]]


async def measure(task, variant):
    request = Request(objective=task["objective"], depth="quick", max_sources=4,
                      max_queries=1 if task["scenario"] == "cap" else 2,
                      max_iterations=2, timeout_seconds=15)
    provider = ChallengeSearch(task)
    started = perf_counter()
    if variant == "agentic":
        state = await run(request, Settings(research_mode="offline"), search_provider=provider)
        claims = [state["findings"].claims[item.claim_index]
                  for item in state["review"].assessments if item.supported]
    else:
        state = await single_pass(request, provider, started)
        claims = state["findings"].claims
    latency = (perf_counter() - started) * 1000
    sources = {source.id: source for source in state["sources"]}
    emitted = {sources[claim.source_id].url for claim in claims}
    relevant = set(task["relevant"])
    expected = set(task["expected"])
    links = set(re.findall(r"\[S\d+\]\((https?://[^)\s]+)\)", state["report"]))
    exact = sum(traceable(claim, sources[claim.source_id])
                and normalize(claim.text) == normalize(claim.quote) for claim in claims)
    count = len(claims)
    return dict(task=task["id"], scenario=task["scenario"], variant=variant,
        finding_coverage=len(expected & emitted) / len(expected) if expected else None,
        citation_validity=sum(sources[claim.source_id].url in links for claim in claims) / count if count else None,
        claim_evidence_support=exact / count if count else None,
        topical_relevance=sum(sources[claim.source_id].url in relevant for claim in claims) / count if count else None,
        unsupported_claims=count - exact, disputed_as_findings=count if task["scenario"] == "conflict" else 0,
        findings=count, search_calls=state["calls"], iterations=state["iterations"], latency_ms=latency,
        queries=state["searched"], errors=state["errors"],
        transitions=[event.agent for event in state["events"] if event.status == "complete"],
        followups=state["review"].followups)


async def benchmark(output: Path):
    tasks = json.loads((ROOT / "challenge.json").read_text(encoding="utf-8"))
    variants = ["baseline", "agentic"]
    rows = [await measure(task, variant) for index, task in enumerate(tasks)
            for variant in (variants if index % 2 == 0 else variants[::-1])]
    keys = [key for key, value in rows[0].items() if value is None or isinstance(value, (int, float))]
    summary = {}
    for variant in variants:
        summary[variant] = {}
        for key in keys:
            values = [row[key] for row in rows if row["variant"] == variant and row[key] is not None]
            summary[variant][key] = mean(values) if values else None
    output.mkdir(parents=True, exist_ok=True)
    (output / "challenge_results.json").write_text(json.dumps(
        {"mode": "offline", "task_count": len(tasks), "summary": summary, "runs": rows}, indent=2),
        encoding="utf-8")
    with (output / "challenge_runs.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    chart, axes = plt.subplots(2, 4, figsize=(13, 6))
    for axis, key in zip(axes.flat, ["finding_coverage", "citation_validity", "claim_evidence_support",
            "topical_relevance", "disputed_as_findings", "search_calls", "iterations", "latency_ms"]):
        axis.bar(variants, [summary[variant][key] for variant in variants], color=["#52637a", "#147c79"])
        axis.set_title(key.replace("_", " ").capitalize(), fontsize=9)
        axis.grid(axis="y", alpha=.25)
    chart.suptitle("ResearchPilot AI · Independent offline challenge")
    chart.tight_layout()
    chart.savefig(output / "challenge_comparison.png", dpi=160)
    plt.close(chart)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(benchmark(ROOT / "results"))
