# ResearchPilot AI final release report

## Technical changes

The five-node graph remains intact. The critic now records excerpt traceability, claim support, topical relevance, source quality, and unresolved conflict as separate decisions. Live verification requires explicit relevance and support judgments as well as a traceable quote. Offline verification uses exact excerpt support, lexical relevance, and a same-frame numeric conflict check. The writer cites unresolved candidates in a dedicated section and reports when follow-up queries remain at a budget limit.

The critic emits its proposed follow-up in the timeline. The conditional edge runs another search only when an unseen query and remaining budget are available. The planner, analyst, and critic can call the LLM. Retrieval and writing are deterministic application code. The top-level `langchain` package was removed from the requirements because the provider adapter uses `langchain-core` and `langchain-groq` directly. The two evaluations share the baseline implementation.

## Measured offline results

The original 15-task corpus and published artifacts are preserved. Its rerun on the updated graph again achieved 100% annotated coverage, exact excerpt support, and citation validity for both variants, with 1.73 versus 1.00 mean search calls for baseline and agentic. Both averaged one iteration. The rerun measured 7.25 ms baseline and 299.37 ms agentic mean latency. Timing varies with local process load.

The independent challenge contains 12 new tasks spanning short search pages, missing evidence, inconsistent numbers, distractors, a scripted search error, and capped budgets. Both variants saw the same per-task corpus, search implementation, limits, and simulated outage. The single-pass baseline can issue two preplanned queries in one round. The graph starts with one query and uses another round only when the critic proposes an unseen query. The budget case allows both one query.

| Challenge metric | Baseline | Agentic |
| --- | ---: | ---: |
| Finding coverage on 10 tasks with settled reference findings | 70% | 75% |
| Citation validity | 100% | 100% |
| Exact claim–excerpt support | 100% | 100% |
| Topical relevance | 94.44% | 100% |
| Unsupported findings by exact excerpt check, total | 0 | 0 |
| Disputed claims presented as findings, total | 4 | 0 |
| Mean search calls | 1.92 | 1.58 |
| Mean research iterations | 1.00 | 1.58 |
| Mean wall-clock latency | 2.53 ms | 105.84 ms |

Results are deterministic fixture judgments except for wall-clock timing. Relevance and settled findings use frozen source annotations, with one candidate claim per document. Citation validity checks emitted links against retrieved sources. Support checks normalized excerpt equality and provenance. Rates are macro-averages over applicable tasks. The two conflict tasks have no settled findings, so coverage is undefined on them. Claim-based rates are undefined when a workflow emits no findings. Live entailment, relevance, and source-quality judgments would come from the model and were outside this experiment.

For Harbor ferry, the critic's corroboration query found the second record and raised coverage from 50% to 100%. In the Cedar depot and Lumen grid cases, the graph searched for reconciliation and kept the conflicting values uncertain. Both systems stayed at 50% on the capped Westmere case. The scripted Delta outage consumed a search attempt and both recovered partial evidence. Some follow-ups returned duplicate evidence and did not improve coverage. The additional stages are useful when withholding disputed claims matters, but the extra latency is substantial for simple extractive tasks.

[Challenge data](../evaluation/challenge.json) · [Per-task CSV](../evaluation/results/challenge_runs.csv) · [JSON with queries and transitions](../evaluation/results/challenge_results.json) · [Comparison chart](../evaluation/results/challenge_comparison.png)

## Release verification

All 23 automated tests passed in 108.11 seconds on Python 3.11.9. New regressions cover off-topic exact quotes, conflict-driven follow-up, and missing live judgments. The parallel validation attempt timed out in the Streamlit test harness. The sequential rerun with a longer harness allowance passed.

The browser smoke test created an offline session through Streamlit, displayed the completed report and reviewed claims, and retrieved cited Markdown and PDF from the API. The harness later timed out waiting for headless Chrome to exit during cleanup. The persistence test opens the same SQLite database in a second app instance and retrieves the completed session. See the [report screenshot](../assets/research-workspace.png) and [verification screenshot](../assets/research-verification.png).

An isolated Git check confirmed representative credential and session-file exclusions. A pattern scan of releasable text found no recognized provider keys or private-key headers.

The application settings contained neither Groq nor Tavily credentials. The three planned live tasks remain blocked, so there are no live plans, retrieved sources, transitions, token counts, or citation judgments to publish. The [previous release audit](RELEASE_AUDIT.md) tracks the planned objectives. Offline URLs identify synthetic records. Docker execution requires an available Docker engine.

The lexical relevance rule can miss paraphrases or accept mixed-topic material under a relevant title. The numeric conflict rule detects incompatible measurements in near-identical statements and can miss semantically equivalent disagreements phrased differently. A source-quality judgment and a quote match provide limited evidence of reliability. Live citation support needs a human-reviewed audit against the full web sources.

## Start locally

From the repository root in PowerShell, use Python 3.11. For a fresh environment:

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install -r requirements.txt
```

Start the API and dashboard in separate terminals:

```powershell
.\.venv311\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 18001
```

```powershell
.\.venv311\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 18502
```

Open [the dashboard](http://127.0.0.1:18502) and [API docs](http://127.0.0.1:18001/docs). See the [README](../README.md) for Linux and Compose commands.

## Verified resume bullets

- Built a five-node LangGraph workflow with citation checks, claim relevance, and budget-bounded follow-up searches. Verified report generation through FastAPI, Streamlit, and SQLite.
- Evaluated the workflow on 12 independent offline tasks, increasing settled finding coverage from 70% to 75% and withholding four disputed claims that the single-pass baseline presented as findings.

## GitHub release checklist

- [x] Portable setup instructions and local ports 18001 and 18502.
- [x] Offline benchmark artifacts, screenshots, license, and interview materials.
- [x] Automated tests and browser/API workflow verified.
- [x] Git exclusions for secrets, session databases, and machine-local files.
- [ ] Run the three live tasks and independently review their source support.
- [ ] Run Compose with a Docker engine.
- [ ] Create the public remote and publish the reviewed files.
