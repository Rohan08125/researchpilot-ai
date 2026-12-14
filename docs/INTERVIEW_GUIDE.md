# ResearchPilot AI interview guide

## 1. What is an agentic workflow?

A workflow that can choose a next action based on results. Here the critic can change the next queries and the graph can revisit retrieval.

## 2. Why use several agents?

Planning, discovery, synthesis and verification have different contracts. Independent contracts make the evidence gate and routing testable.

## 3. Are agents separate processes?

They are node functions within the same process. The planner, analyst and critic share a model adapter in live mode.

## 4. What is a StateGraph?

A LangGraph builder whose nodes read a typed state and return updates to its fields.

## 5. What is the state schema?

A TypedDict with Pydantic artifacts for input, tasks, sources, findings, review and events.

## 6. What does graph compilation do?

It creates an executable graph from the declared nodes and edges and applies the selected checkpointer.

## 7. Where is conditional routing used?

The critic edge checks for new queries, remaining time, a free source slot and remaining query and iteration budgets.

## 8. Which node acts as supervisor?

The planner produces the initial task list. The graph applies the supervisor's routing and budget policy after the critic.

## 9. What is LangChain doing here?

It supplies typed messages and the Groq chat adapter for schema-constrained responses.

## 10. Why choose structured outputs?

The application can validate the shape of model responses and run rules against claim indexes, excerpts and source IDs.

## 11. Does a valid schema establish truth?

Schema validation establishes types and shape. Evidence verification checks whether a cited excerpt is present and supports the claim.

## 12. How are tools called?

The model proposes search queries as structured data. The researcher invokes the configured search interface under application-owned limits.

## 13. Why avoid arbitrary model-controlled tool calls?

An explicit dispatch interface keeps credentials, network destinations and budgets within application control.

## 14. How does the safe fetch tool handle redirects?

It disables redirect following. It connects to a pinned public address while verifying the original hostname in TLS.

## 15. How do you defend against prompt injection?

External content is marked as untrusted input, tool execution is allowlisted, outputs are typed, and citations are checked deterministically. Model judgments can still be influenced.

## 16. How are citations produced?

The writer resolves approved claim source IDs to recorded source URLs and assigns stable display numbers within the report.

## 17. How does deterministic evidence verification work?

After case and whitespace normalization, the claimed excerpt must occur in the retrieved source with that ID. The offline critic checks excerpt equality for support and evaluates topical overlap separately. The live critic requires a separate model judgment of contextual support and relevance. See [critic.py](../src/agents/critic.py).

## 18. Can exact excerpts still be misleading?

Yes. An excerpt can lack context or come from a mistaken source. A live critic judgment adds an imperfect relevance and entailment check.

## 19. How are old sources treated?

A day-level publication date more than 730 days old triggers a limitation. Missing dates stay unknown.

## 20. How are contradictions handled?

The live analyst flags potential conflicts and the live critic marks unresolved claims. Independently, the Python critic detects differing numbers in otherwise matching statements from distinct sources. A bounded follow-up asks for independent reconciliation, and the writer puts unresolved claims in a separate section. See [critic.py](../src/agents/critic.py) and [graph.py](../src/graph.py).

## 21. What happens after a search fails?

The attempt counts toward the budget, a recoverable error enters the session, and other queries or a critic follow-up can continue.

## 22. How do you prevent an infinite graph?

The graph combines bounded searches, a round cap, a wall-clock deadline and a recursion bound.

## 23. What happens at the deadline?

Async work is cancelled and the writer renders a limited report from the most recent coherent artifacts.

## 24. What does checkpointing store?

The in-memory LangGraph saver stores graph state during each run. SQLite keeps observable session snapshots after the process exits.

## 25. Why SQLite?

It supplies transactional local persistence with no separate service. The supported deployment uses one API worker per database.

## 26. How do clients start a job?

POST returns a 202 and a session ID. Clients use that ID to poll status, inspect artifacts and retrieve exports.

## 27. How do API errors appear?

FastAPI handles validation errors and operational errors carry a structured code in the detail object.

## 28. What happens to interrupted jobs?

On startup the API marks queued or running sessions as failed. Completed sessions remain viewable.

## 29. What is the baseline?

It submits two predetermined queries in one search phase and extracts cited claims using the same extractor, fixture search and resource caps.

## 30. What is benchmark coverage?

For a task, the number of annotated normalized claim and source URL pairs recovered divided by the number annotated.

## 31. What is citation validity?

It measures how many emitted claims resolve to a retrieved URL included in the rendered report. It measures traceability.

## 32. What is the support rate measured here?

It is the fraction of emitted claims that exactly match a traceable fixture excerpt after normalization.

## 33. How do you interpret equal coverage?

The original fixture benchmark had equal coverage. The separate challenge improved coverage from 70% to 75% and withheld disputed findings, with higher latency. I would use the added stages when the cost of presenting an unresolved claim matters. For straightforward extraction, the original benchmark gives little reason to pay the orchestration cost. See [the final report](FINAL_RELEASE_REPORT.md).

## 34. How is latency measured?

A high-resolution wall-clock timer surrounds each workflow execution without including chart rendering or HTTP serving.

## 35. What does offline mode demonstrate?

It demonstrates orchestration, deterministic tool integration and application behavior on original synthetic records.

## 36. Can offline scores predict live performance?

They give a repeatable engineering signal. Live retrieval relevance, adversarial robustness and model entailment require independent real-world evaluation.

## 37. How would you evaluate live mode?

Freeze a dated corpus or search snapshot, pre-register matched budgets, independently annotate evidence, and report failures and token costs alongside quality.

## 38. How would you deploy this?

Run one backend service with a persistent SQLite volume and a separate Streamlit service that points at it. Use Compose for local deployment.

## 39. How would you scale the service?

Move jobs to a durable queue, use a shared transactional database and apply account-level authentication and spend quotas.

## 40. What would you improve first?

Collect longer documents with disagreement and irrelevant distractors, then measure semantic support against independent human annotation.
