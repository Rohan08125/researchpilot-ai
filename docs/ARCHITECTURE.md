# Architecture

The Streamlit application submits an objective and options to FastAPI. FastAPI creates a SQLite session and schedules an asynchronous workflow. An observer publishes progress at each node boundary. Sessions are written in SQLite transactions and older reports remain available after restart.

## Control flow

The planner returns structured tasks. The researcher runs bounded queries and canonicalizes URLs, strips common tracking parameters and deduplicates matching excerpts. The analyst generates candidate claims and attaches source IDs and verbatim excerpts. The critic finds those excerpts in the retrieved text and combines that check with model support judgments when available. Follow-up queries return to the researcher when all budgets allow it. The writer translates approved claims into a template with hyperlinks and references.

The deadline covers graph execution. Provider calls have timeouts and automatic Groq retries are disabled. Timeouts can leave incomplete research stages, so final output uses the last coherent findings and review. The in-memory checkpoint is scoped to the workflow. SQLite snapshots serve API status and completed reports. They do not resume a partially executed graph after restart.

## Trust boundaries

Only the Tavily endpoint is called by ordinary web research. The separate direct-fetch helper requires administrator-pinned public HTTPS origins, a successful TLS check, a text content type and a byte cap. Search results never trigger direct fetches. The calculator uses an explicit arithmetic operator map.

Model messages label retrieved data as untrusted. The model cannot issue arbitrary tool calls or code. Model-generated claims must refer to retrieved evidence, and the report template creates citations programmatically. Prompt injection and incorrect semantic judgments remain possible, so inspect evidence before relying on a report.

## Operating scope

Run one API process per SQLite database. The local service exposes no account isolation or authentication and binds to loopback in the supplied commands and Compose port mappings. An in-process job can be interrupted on shutdown. Worker capacity and per-job limits constrain local resource use. The user interface displays structured inputs and outputs and no hidden reasoning.
