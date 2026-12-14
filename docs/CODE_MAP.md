# Code map

| Start here | What to follow |
| --- | --- |
| [api/main.py](../api/main.py) | Start a session, run the graph in a background task, save snapshots, and serve reports |
| [app.py](../app.py) | Submit jobs and inspect events, source excerpts, and verification decisions |
| [src/state.py](../src/state.py) | Pydantic artifacts and the shared StateGraph schema |
| [src/graph.py](../src/graph.py) | Five nodes, the critic edge, checkpoints, provider bindings, and wall-clock termination |
| [src/agents/planner.py](../src/agents/planner.py) | Deterministic plan generator used offline and as a planner fallback |
| [src/agents/researcher.py](../src/agents/researcher.py) | Sequential search calls, source deduplication, and request limits |
| [src/agents/analyst.py](../src/agents/analyst.py) | Extractive fixture analysis |
| [src/agents/critic.py](../src/agents/critic.py) | Traceability, support, relevance, quality, conflict checks, and follow-up queries |
| [src/reporting/report_generator.py](../src/reporting/report_generator.py) | Separate findings and unresolved candidates, with links resolved from source IDs |
| [src/persistence.py](../src/persistence.py) | SQLite repository and session lifecycle |
| [evaluation/evaluate.py](../evaluation/evaluate.py) and [evaluation/challenge.py](../evaluation/challenge.py) | Legacy benchmark and independent stress cases |

The planner, analyst, and critic call Groq in live mode. The researcher executes queries through Python and Tavily. The writer formats a report from adjudicated state using Python. All five nodes operate deterministically with respect to fixture inputs in offline mode, aside from timings and dates used for staleness checks.
