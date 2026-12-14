# Project walkthrough

## Two-minute interview presentation

I built ResearchPilot AI to turn a research objective into a cited report. The objective enters a FastAPI job service, and the interface shows the research plan, sources, verification decisions and exports as those artifacts become available.

I used LangGraph because research often needs a second pass. The planner proposes queries. The researcher invokes a bounded search provider and keeps normalized evidence. The analyst proposes findings, each with a source ID and exact excerpt. The critic checks that the excerpt exists and can request a targeted follow-up. The graph checks its remaining time, iterations and search budget before allowing another pass. The writer renders approved findings and source links.

For repeatable testing, I wrote 30 fictional pilot records and 15 research tasks with explicit claim and source annotations. I compare a single-pass baseline with the graph on the same corpus and budgets. The measurements cover evidence and citation quality, latency, calls and iterations. This lets me discuss quality and cost together. The offline run validates the workflow on fixture evidence, while a live benchmark would require independently annotated real-world records.

The API stores session snapshots in SQLite. Streamlit renders the same data as a research workspace, and users can export Markdown or PDF. I'd extend evaluation with conflicting sources and independent human judgments before deploying this for decision support.

## Five important files

| File | Responsibility |
| --- | --- |
| `src/graph.py` | LangGraph construction, node adapters, routing, checkpointing and deadline handling |
| `src/agents/critic.py` | Exact excerpt checking, support gate, dated-source limitations and follow-up suggestions |
| `src/tools/web_search.py` | Search contract, Tavily transport, fixture retrieval, result validation and deduplication |
| `api/main.py` | Job lifecycle, concurrency limit, status, exports and session management |
| `evaluation/evaluate.py` | Matched benchmark runs, deterministic scoring, CSV/JSON and comparison charts |

## Try a workflow

Enter **Compare Cedar and Flint telemetry** in offline mode. Read the citations in the report, then go to Verification to inspect the underlying excerpts. The Workflow tab shows the query assigned to each task and the ordered agent events. Use the CSV in the evaluation results for task-by-task comparisons.
