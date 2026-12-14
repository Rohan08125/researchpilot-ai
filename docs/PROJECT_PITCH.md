# ResearchPilot AI project pitch

## Two-minute technical explanation

ResearchPilot turns a research objective into a cited report that exposes its plan, sources, and verification decisions. A FastAPI job starts a five-node LangGraph StateGraph and Streamlit polls its persisted snapshots. In live mode, the planner, analyst, and critic ask Groq for structured outputs through LangChain. Python runs the actual searches and writes the report.

The researcher records retrieved evidence and the analyst proposes claims. The critic first checks that each excerpt exists. It evaluates support, topical relevance, source quality, and conflict separately. When it detects an evidence gap, it can propose another query. The graph checks the remaining query count, source count, iteration limit, and deadline before taking the loop. When evidence disagrees, the report shows unresolved candidates separately from findings.

I used separate stages so that I can test retrieval, evidence verification, and routing independently and inspect where quality breaks down. Splitting the work also costs time and can increase the number of provider calls. The offline challenge measures that trade-off with frozen records and matched search budgets. The [release report](FINAL_RELEASE_REPORT.md) gives the measured results and explains which conclusions the fixture experiment supports.

## Demonstration sequence

1. Start the API and dashboard using the [startup commands](FINAL_RELEASE_REPORT.md).
2. Submit **Compare Cedar and Flint telemetry**. Show the plan, source excerpts, and verification decisions.
3. Open the report and download Markdown and PDF. Follow a source reference back to its fixture identifier.
4. Run the targeted conflict example to show the feedback edge and withholding of disputed findings.

   ```text
   python -m pytest -q tests/test_workflow.py -k conflicts_trigger
   ```

5. Open the challenge results and show a follow-up case, a budget-limited case, and the latency comparison. Explain that live provider execution requires configured keys.
