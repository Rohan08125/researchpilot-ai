# Learn ResearchPilot AI by following one request

An LLM is a model that predicts and generates text. In live ResearchPilot, Groq runs the model and LangChain turns Python messages and Pydantic schemas into provider requests. A structured response might say that claim 2 is relevant but has weak support. Python can inspect those fields directly. See [the provider adapter](../src/llm_provider.py) and [the schemas](../src/state.py).

An agent here is a workflow stage with a job. The planner chooses questions, the researcher calls a search tool, the analyst proposes findings, the critic evaluates them, and the writer formats the outcome. A tool call is an action such as querying Tavily through [the search adapter](../src/tools/web_search.py). The researcher owns that call and counts its attempts.

[The LangGraph StateGraph](../src/graph.py) connects nodes with edges. Each node reads shared state and returns updates. State carries the objective, sources, claims, decisions, and limits. The critic's conditional edge sends a run back to the researcher if new queries and budget remain. This creates a feedback loop. Otherwise the writer produces a report. An in-memory checkpoint records the graph state during a run, and [SQLite](../src/persistence.py) stores API session records for later retrieval.

Try **Compare Cedar and Flint telemetry** in offline mode. Open Sources to see excerpts, and open Verification to see their separate review flags. If a quote exactly matches an unrelated cooling report, it has provenance and can still fail relevance. A reported number can have support in one passage and still remain uncertain when another source gives a different number.

## Five hands-on exercises

1. **Trace a request.** Run the Cedar example. Compare the Workflow tab's search attempts with the researcher in [researcher.py](../src/agents/researcher.py). Lower the query limit and observe how the count changes.
2. **Add a relevance regression.** Copy the off-topic test in [test_workflow.py](../tests/test_workflow.py), use an unrelated verbatim excerpt, and verify that traceability passes while relevance fails.
3. **Exercise the feedback edge.** Run the conflict test twice, once with the original limits and once with one allowed query. Compare the transitions, pending follow-up, and report limitations.
4. **Inspect structured output.** Add a fixture-source title or date in a copy of [the challenge data](../evaluation/challenge.json). Predict which fields the critic will change, then compare the generated report with the source.
5. **Measure a retrieval change.** Adjust the challenge search page size in an experiment, rerun the benchmark, and explain how coverage, mean search calls, and latency change. Keep the published corpus and baseline settings available for comparison.
