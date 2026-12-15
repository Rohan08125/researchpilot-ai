# ResearchPilot AI

[![CI](https://github.com/Rohan08125/researchpilot-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Rohan08125/researchpilot-ai/actions/workflows/ci.yml)

**Agentic research with evidence verification and bounded follow-up searches**

ResearchPilot AI takes a research objective, builds a search plan, gathers evidence, checks proposed claims, and renders a cited report. The critic can request a second search before the writer publishes the report. This project focuses on research decisions, evidence quality and bounded execution.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit] --> API[FastAPI jobs]
    API --> P[Planner]
    API <--> DB[(SQLite)]
    P --> R[Researcher]
    R <--> S[Search provider]
    R --> A[Analyst]
    A --> C[Critic]
    C -->|Evidence gap and budget available| R
    C -->|Ready or out of budget| W[Report writer]
    W --> API
```

| Agent | Output |
| --- | --- |
| Planner | Actionable questions and bounded search queries |
| Researcher | Validated, deduplicated source evidence and query outcomes |
| Analyst | Candidate findings, excerpts, citations and potential contradictions |
| Critic | Claim-level support decisions, quality judgments, limitations and follow-up queries |
| Writer | Structured report rendered from approved claims and retrieved source IDs |

## Workspace preview

![Completed offline research session in Streamlit](assets/research-workspace.png)

[View the verification tab screenshot](assets/research-verification.png).

## Run locally

Use Python 3.11. Run all commands from the repository root.

**Windows PowerShell**

Open PowerShell in the repository root in each terminal. If the `.venv311` environment already exists, skip the environment creation and installation commands.

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install -r requirements.txt
.\.venv311\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 18001
```

In another PowerShell terminal:

```powershell
.\.venv311\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 18502
```

**Linux**

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 18001
```

In another terminal:

```bash
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 18502
```

Open [Streamlit](http://127.0.0.1:18502) or [Swagger UI](http://127.0.0.1:18001/docs). Offline mode requires no keys. Try **Compare Cedar and Flint telemetry**. Fixture URLs are synthetic identifiers under the reserved `.example` domain.

For live mode, copy `.env.example` to `.env`, set `RESEARCH_MODE=live`, add `GROQ_API_KEY` and `TAVILY_API_KEY`, and restart the API. Set `GROQ_MODEL` to a model available in your account that supports tool-based structured output. Tavily documents a free monthly credit allocation. [Groq model catalog](https://console.groq.com/docs/models) · [Tavily pricing](https://www.tavily.com/pricing)

| Configuration | Purpose |
| --- | --- |
| `RESEARCH_MODE` | `offline` fixture search and deterministic stages, or `live` Groq and Tavily |
| `GROQ_MODEL` | Configurable model name |
| `RESEARCH_DB` | SQLite database path, default `data/research.sqlite3` |
| `RESEARCH_API` | Streamlit API origin, default `http://127.0.0.1:18001` |

The request also sets research depth, maximum sources, maximum iterations, maximum queries and timeout. For Compose, run `docker compose up --build`. The default host ports are 18001 for the API and 18502 for Streamlit. Set `RESEARCH_API_PORT` or `RESEARCH_UI_PORT` before running Compose to change its host mappings. A named volume holds the database.

## API

| Method and path | Behavior |
| --- | --- |
| GET `/health` | Service mode and status |
| POST `/sessions` | Submit a job and return a session ID with HTTP 202 |
| GET `/sessions` | List recent sessions |
| GET `/sessions/{id}` | Fetch status, plan, evidence, findings and workflow events |
| GET `/sessions/{id}/report?format=md` | Download Markdown. Use `format=pdf` for PDF |
| DELETE `/sessions/{id}` | Delete a terminal session |

```bash
curl -X POST http://127.0.0.1:18001/sessions \
  -H 'Content-Type: application/json' \
  -d '{"objective":"Compare Cedar and Flint telemetry","depth":"quick"}'
```

## Offline fixture evaluation

The **12-task challenge** compares a single-pass baseline against the agentic workflow with matched per-task limits. The cases cover incomplete retrieval, contradictory evidence, distractors, search failure, and budget exhaustion. Finding coverage uses the 10 cases with settled reference findings.

| Metric | Single-pass baseline | Agentic workflow |
| --- | ---: | ---: |
| Finding coverage | 70% | 75% |
| Topical relevance | 94.44% | 100% |
| Disputed claims presented as findings (total) | 4 | 0 |
| Mean search calls | 1.92 | 1.58 |
| Mean wall-clock latency | 2.53 ms | 105.84 ms |

The agentic workflow recovered an additional annotated finding, withheld four disputed claims, and made fewer searches. Its mean latency was **103.31 ms higher** on this fixture run. These results measure deterministic fixture behavior and wall-clock time. Live LLM validation remains pending.

![Offline 12-task challenge benchmark comparing the single-pass and agentic workflows](evaluation/results/challenge_comparison.png)

[Challenge dataset](evaluation/challenge.json) · [Per-task CSV](evaluation/results/challenge_runs.csv) · [JSON results](evaluation/results/challenge_results.json)

The original **15-task offline fixture benchmark** remains available. The release audit rerun achieved 100% annotated finding coverage, citation validity, and exact excerpt support for both workflows. [Original benchmark results](evaluation/results/offline_results.json)

Run the test suite and both benchmarks with the project’s Python 3.11 environment:

```bash
python -m pip check
python -m pytest -q
python -m evaluation.challenge
python -m evaluation.evaluate --output .runtime/offline-reproduction
```

## Release verification

The [release audit](docs/FINAL_RELEASE_REPORT.md) recorded **23 passing tests** on Python 3.11.9. The tests cover relevance filtering, conflict-triggered follow-up, fail-closed verification without a live judgment, persistence, and report exports. GitHub Actions installs the pinned requirements and runs `pip check` and `pytest` in offline mode without API credentials.

The evidence checks use lexical relevance and exact excerpts in offline mode. They can miss paraphrases or conflicts expressed differently. Docker execution and live Groq and Tavily validation remain pending.

## Technical documentation

- [Architecture and trust boundaries](docs/ARCHITECTURE.md)
- [Beginner guide and exercises](docs/BEGINNER_GUIDE.md)
- [Code map](docs/CODE_MAP.md)
- [Final release report](docs/FINAL_RELEASE_REPORT.md)
- [Live validation status](docs/RELEASE_AUDIT.md)

## Acknowledgements

AI assistance was used in implementation, testing, documentation, and release preparation. The reported test and benchmark results come from recorded runs.

The software uses the [MIT License](LICENSE). The synthetic fixture records use [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). API references include [LangGraph StateGraph](https://reference.langchain.com/python/langgraph/graph/state/StateGraph), [ChatGroq](https://docs.langchain.com/oss/python/integrations/chat/groq), [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search), and [Streamlit fragments](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment).
