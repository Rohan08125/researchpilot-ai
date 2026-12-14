# ResearchPilot AI

**Autonomous multi-agent research and intelligence platform**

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

## Evaluation

Run `python -m pytest -q` and `python -m evaluation.evaluate` with the environment Python. Use `--output PATH` to keep successive benchmark runs. Scoring uses 15 tasks and 30 original CC0 fixture documents. Each mode can spend two searches, four source slots, two iterations and 15 seconds per objective. The baseline issues two predetermined queries in one pass. The graph plans one initial query and spends a second one only if the critic requests follow-up. Both use the same fixture searcher and extractive analysis. Task order alternates between baseline-first and agentic-first.

| Metric | Per-task definition |
| --- | --- |
| Task completion | 1 if a report contains at least one emitted claim, otherwise 0 |
| Finding coverage | Fraction of annotated normalized claim–URL pairs present in emitted claims |
| Citation validity | Fraction of emitted claims whose source ID resolves to a URL included in the report |
| Claim–evidence support | Fraction of emitted claims whose text equals a normalized, traceable excerpt from that claim's cited source |
| Unsupported claim rate | Fraction of emitted claims failing the deterministic support check |
| Latency | Wall-clock milliseconds for the workflow, excluding chart generation |
| Tool calls | Attempted search invocations, including failed calls |
| Iterations | Passes through the research stage |
| Tokens | Provider-reported usage when available. Offline values are null |

Reported rates are macro-averages over 15 tasks. Claim-based rates are recorded as zero when there are no emitted claims. These checks measure coverage and exact provenance. Live semantic entailment and source quality are model judgments and require a separate evaluation. The fixture baseline uses the same extractor, so high offline support is expected for both workflows.

### Measured offline results

Python 3.11.9 on Windows. Each workflow completed all 15 tasks.

| Metric | Single-pass baseline | Agentic workflow |
| --- | ---: | ---: |
| Task completion | 100% | 100% |
| Ground-truth finding coverage | 100% | 100% |
| Citation validity | 100% | 100% |
| Exact claim–evidence support | 100% | 100% |
| Unsupported claim rate | 0% | 0% |
| Mean latency | 2.89 ms | 42.58 ms |
| Mean search calls | 1.73 | 1.00 |
| Mean research iterations | 1.00 | 1.00 |
| Provider tokens | Unavailable | Unavailable |

The graph used fewer search calls and took longer. The initial query returned enough fixture evidence to avoid critic follow-ups on all 15 tasks. The automated tests exercise follow-up routing, failed searches and upper bounds separately.

[Per-task CSV](evaluation/results/offline_runs.csv) · [JSON results](evaluation/results/offline_results.json) · [Comparison chart](evaluation/results/offline_comparison.png)

Local validation covered browser submission to the running API, SQLite session persistence, cited Markdown and PDF, and 20 automated tests. Live Groq and Tavily execution requires credentials that were unavailable during validation. Docker was unavailable on the validation machine.

## Limitations and future work

The offline corpus covers fictional pilots with short, internally consistent excerpts. It does not test real-world ambiguity, adversarial evidence or source independence. Live citations depend on the quality and context of Tavily's retrieved text and critic judgments. The local API has no authentication. SQLite stores session snapshots, while LangGraph checkpoints stay in memory for a single job. Direct URL fetch and calculation are typed helpers available for controlled extension. The default flow uses search-provided text. Human approval, durable job queues, independently annotated long-form evidence and authenticated deployment are future improvements.

## Portfolio materials

- [Final release report](docs/FINAL_RELEASE_REPORT.md)
- [Beginner guide and exercises](docs/BEGINNER_GUIDE.md)
- [Code map](docs/CODE_MAP.md)
- [Two-minute technical pitch and demo](docs/PROJECT_PITCH.md)

- [Architecture and trust boundaries](docs/ARCHITECTURE.md)
- [Walkthrough and two-minute presentation](docs/PROJECT_WALKTHROUGH.md)
- [40 interview questions and answers](docs/INTERVIEW_GUIDE.md)
- [Resume bullets](docs/RESUME_BULLETS.md)
- [Release audit and live validation status](docs/RELEASE_AUDIT.md)

**GitHub description** · Bounded multi-agent research with LangGraph, evidence verification, cited reports, and a reproducible comparison against a single-pass baseline.

**Suggested topics** · `agentic-ai`, `langgraph`, `langchain`, `multi-agent-systems`, `evidence-verification`, `llm-evaluation`, `fastapi`, `streamlit`, `python`

Implementation and fixture text are original. API references include [LangGraph StateGraph](https://reference.langchain.com/python/langgraph/graph/state/StateGraph), [ChatGroq](https://docs.langchain.com/oss/python/integrations/chat/groq), [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) and [Streamlit fragments](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment). The software uses the [MIT License](LICENSE). Fixture records use [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
