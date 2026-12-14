"""Compare a single retrieval batch with the bounded offline graph."""
import argparse
import asyncio
import csv
import json
import platform
import re
from pathlib import Path
from statistics import mean
from time import perf_counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.agents.analyst import extract
from src.agents.critic import normalize, traceable
from src.agents.researcher import research
from src.config import Settings
from src.graph import initial, run
from src.reporting.report_generator import render
from src.state import Request

ROOT = Path(__file__).resolve().parent


async def single_pass(request, provider, started):
    state = initial(request)
    objective = request.objective[:320]
    state["queries"] = [objective, objective + " outcomes"]
    state.update(await research(state, provider, started + request.timeout_seconds))
    state["findings"] = extract(state["sources"])
    state["report"] = render(state, "offline", baseline=True)
    return state


async def score(task, variant, provider):
    objective = task["objective"]
    request = Request(objective=objective, depth="quick", max_sources=4, max_iterations=2,
                      max_queries=2, timeout_seconds=15)
    started = perf_counter()
    if variant == "agentic":
        state = await run(request, Settings(research_mode="offline"), search_provider=provider)
        approved = {item.claim_index for item in state["review"].assessments if item.supported}
        claims = [claim for index, claim in enumerate(state["findings"].claims) if index in approved]
    else:
        state = await single_pass(request, provider, started)
        claims = state["findings"].claims
    latency_ms = (perf_counter() - started) * 1000
    sources = {source.id: source for source in state["sources"]}
    annotated = {(normalize(item["text"]), item["url"]) for item in task["expected"]}
    candidate = {(normalize(claim.text), str(sources[claim.source_id].url))
                 for claim in claims if claim.source_id in sources}
    links = set(re.findall(r"\[S\d+\]\((https?://[^)\s]+)\)", state["report"]))
    citations = sum(claim.source_id in sources and
                    str(sources[claim.source_id].url) in links for claim in claims)
    supported = sum(traceable(claim, sources.get(claim.source_id)) and
                    normalize(claim.text) == normalize(claim.quote) for claim in claims)
    count = len(claims)
    return dict(task_id=task["id"], variant=variant, mode="offline",
                task_completion_rate=int(bool(state["report"] and claims)),
                finding_coverage=len(annotated & candidate) / len(annotated),
                citation_validity=citations / count if count else 0,
                claim_evidence_support_rate=supported / count if count else 0,
                unsupported_claim_rate=(count - supported) / count if count else 0,
                latency_ms=latency_ms, tool_calls=state["calls"], iterations=state["iterations"],
                tokens=state["tokens"])


async def evaluate(output: Path):
    from src.tools.web_search import FixtureSearch

    provider = FixtureSearch()
    tasks = json.loads((ROOT / "dataset.json").read_text(encoding="utf-8"))
    variants = ["baseline", "agentic"]
    rows = []
    for i, task in enumerate(tasks):
        for variant in variants if i % 2 == 0 else variants[::-1]:
            rows.append(await score(task, variant, provider))
    output.mkdir(parents=True, exist_ok=True)
    with (output / "offline_runs.csv").open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metrics = [key for key in rows[0] if key not in {"task_id", "variant", "mode", "tokens"}]
    summary = {variant: {metric: mean(row[metric] for row in rows if row["variant"] == variant)
                         for metric in metrics} | {"tokens": None} for variant in variants}
    result = {"mode": "offline", "python": platform.python_version(),
              "task_count": len(tasks), "summary": summary, "runs": rows}
    (output / "offline_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    chart, axes = plt.subplots(2, 4, figsize=(13, 6))
    for axis, metric in zip(axes.flat, metrics):
        axis.bar(variants, [summary[variant][metric] for variant in variants],
                 color=["#52637a", "#147c79"])
        axis.set_title(metric.replace("_", " ").capitalize(), fontsize=9)
        axis.grid(axis="y", alpha=.25)
    chart.suptitle("ResearchPilot AI · Offline fixture benchmark")
    chart.tight_layout()
    chart.savefig(output / "offline_comparison.png", dpi=160)
    plt.close(chart)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    asyncio.run(evaluate(parser.parse_args().output))
