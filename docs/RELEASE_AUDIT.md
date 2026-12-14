# Portfolio release audit

## Offline reproduction

The rerun reproduced all 30 published per-task result rows with latency excluded from equality checks. Both workflows completed 15 of 15 tasks and achieved 100% annotated finding coverage, citation validity, and exact excerpt support, with a 0% unsupported claim rate. The baseline averaged 1.73 searches and 3.56 ms per task. The agentic workflow averaged 1.00 search and 47.65 ms. Both averaged one research iteration. Offline provider token usage was unavailable. The earlier timing measurements remain in the original benchmark artifacts.

The citation audit checked 45 approved claims and 101 in-report citation links across the 15 agentic reports. Every approved claim matched the cited fixture excerpt after normalization. Every citation link resolved to a record in the fixture corpus. The reserved `.example` URLs identify synthetic records, so URL checks used the corpus rather than HTTP requests.

The browser run confirmed both services on the new default ports, submitted a sample objective, and captured the [report](../assets/research-workspace.png) and [verification](../assets/research-verification.png) views. The standard-depth fixture search also surfaced an off-topic but correctly quoted claim. The benchmark measures annotated finding coverage and evidence traceability. It has no relevance metric and cannot establish topical precision.

To reproduce with Python 3.11, run `python -m pytest -q` and `python -m evaluation.evaluate --output .runtime/audit-evaluation` in the project environment.

## Live validation

The project settings had neither Groq nor Tavily credentials. No provider calls, live URL checks, or live citation judgments were run. The following objectives are reserved for a separate live run.

| Objective | Status |
| --- | --- |
| Compare PostgreSQL and MongoDB for a fintech startup that needs transaction guarantees and an auditable data model. | Blocked by missing credentials |
| Compare the business models of three Indian quick-commerce companies using dated primary sources. | Blocked by missing credentials |
| Assess adoption barriers for AI tutoring in public higher education using recent published evaluations. | Blocked by missing credentials |

For each completed live task, record the provider and model, settings, timestamp, status, latency, iterations, search calls, provider tokens when available, and the report. For each claim, record the cited URL, whether it loads, and whether the source passage supports the claim in context. Keep these records separate from the synthetic fixture benchmark.

## GitHub release checks

Git exclusion rules cover dotenv files, Streamlit secrets, credential files, private folders, key files, databases, logs, environments, and machine-local tooling. An isolated Git index check confirmed representative exclusions and showed only intended project files as release candidates. The candidate text files passed a pattern scan for common provider tokens and private key headers. The project has no Git history or configured release remote in this workspace. Docker was unavailable, so Compose validation covered YAML and published port mappings.
