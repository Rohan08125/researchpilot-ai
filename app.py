"""Research workspace and session viewer."""
import os

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API = os.environ.get("RESEARCH_API", "http://127.0.0.1:18001").rstrip("/")
st.set_page_config(page_title="ResearchPilot AI", page_icon="🔎", layout="wide")


def call(method, path, **kwargs):
    response = httpx.request(method, API + path, timeout=5, **kwargs)
    response.raise_for_status()
    return response


def show_snapshot(snapshot):
    events = snapshot["events"]
    stats = st.columns(4)
    stats[0].metric("Latency", f"{events[-1]['elapsed_ms'] / 1000:.2f} s" if events else "—")
    stats[1].metric("Search calls", snapshot["calls"])
    stats[2].metric("Iterations", snapshot["iterations"])
    stats[3].metric("Provider tokens", snapshot["tokens"] if snapshot["tokens"] is not None else "—")
    report, timeline, sources, verification = st.tabs(["Report", "Workflow", "Sources", "Verification"])
    with report:
        if snapshot["report"]:
            st.markdown(snapshot["report"])
        else:
            st.info("The report will appear after verification.")
    with timeline:
        st.subheader("Research plan")
        for task in snapshot["tasks"]:
            st.text(task["question"])
            status = snapshot["task_status"].get(task["query"].strip()[:400], "pending")
            st.caption(f"{status.replace('_', ' ').title()} · {task['query']}")
        extra_queries = [query for query in snapshot["searched"]
                         if query not in {task["query"].strip()[:400] for task in snapshot["tasks"]}]
        if extra_queries:
            st.subheader("Follow-up searches")
            for query in extra_queries:
                st.text(query)
        st.subheader("Agent timeline")
        if events:
            st.dataframe(events, hide_index=True, width="stretch")
    with sources:
        for source in snapshot["sources"]:
            with st.expander(source["title"]):
                st.text(source["url"])
                st.caption(source["published"] or "Publication date unavailable")
                st.text(source["content"])
    with verification:
        for conflict in snapshot["findings"]["contradictions"]:
            st.text(f"Potential contradiction · {conflict}")
        for item in snapshot["review"]["assessments"]:
            claim = snapshot["findings"]["claims"][item["claim_index"]]
            st.text(("Supported · " if item["supported"] else "Excluded · ") + claim["text"])
            st.caption(f"{item['quality'].title()} source quality · {item['reason']}")
            if item.get("traceable") is not None:
                checks = {"Excerpt located": item["traceable"],
                          "Evidence support": item["evidence_support"],
                          "Topical relevance": item["relevant"],
                          "Conflict flagged": item["contradictory"]}
                st.caption(" · ".join(f"{label}: { {True: 'yes', False: 'no', None: 'unknown'}[value]}"
                                      for label, value in checks.items()))
            st.text(claim["quote"])
        for note in snapshot["review"]["limitations"] + snapshot["errors"]:
            st.warning(note)


st.title("ResearchPilot AI")
st.caption("Plan a research objective, trace its evidence, and export a cited report.")
try:
    mode = call("GET", "/health").json()["mode"]
    sessions = call("GET", "/sessions").json()
except httpx.HTTPError:
    st.error("The research API is unavailable. Start the FastAPI service and reload.")
    st.stop()
if mode == "offline":
    st.info("Offline fixture mode · Synthetic evidence only. Try comparing Cedar and Flint telemetry.")
else:
    st.caption("Live mode · Groq and Tavily")

with st.form("research"):
    objective = st.text_area("Research objective", max_chars=2000,
                             placeholder="Compare Cedar and Flint telemetry for a municipal pilot.")
    cols = st.columns(4)
    depth = cols[0].selectbox("Depth", ["quick", "standard", "deep"], index=1)
    sources = cols[1].number_input("Maximum sources", 1, 30, 12)
    iterations = cols[2].number_input("Maximum iterations", 1, 5, 2)
    queries = cols[3].number_input("Maximum search calls", 1, 15, 6)
    submitted = st.form_submit_button("Run research", type="primary")
if submitted:
    try:
        session = call("POST", "/sessions", json={"objective": objective, "depth": depth,
            "max_sources": sources, "max_iterations": iterations, "max_queries": queries}).json()
        st.session_state["selected"] = session["id"]
        st.rerun()
    except httpx.HTTPStatusError as exc:
        st.error(f"Research could not start ({exc.response.status_code}). Use an objective of at least five characters.")
    except httpx.RequestError:
        st.error("The research API is unavailable.")

labels = {row["id"]: f"{row['objective'][:75]} · {row['created'][:10]}" for row in sessions}
ids = list(labels)
if ids:
    selected = st.sidebar.selectbox("Research sessions", ids,
        index=ids.index(st.session_state["selected"]) if st.session_state.get("selected") in ids else 0,
        format_func=labels.__getitem__, key="history-" + ids[0])
    live_status = next(row["status"] for row in sessions if row["id"] == selected)

    @st.fragment(run_every=1.0 if live_status in {"queued", "running"} else None)
    def view():
        try:
            row = call("GET", "/sessions/" + selected).json()
            if live_status in {"queued", "running"} and row["status"] not in {"queued", "running"}:
                st.rerun()
            st.subheader(row["objective"])
            st.caption(f"{row['status'].title()} · {row['mode']}")
            if row["error"]:
                st.error(row["error"])
            if row["snapshot"]:
                show_snapshot(row["snapshot"])
            if row["status"] in {"completed", "limited"}:
                base = f"/sessions/{selected}/report"
                cols = st.columns(2)
                cols[0].download_button("Download Markdown", row["snapshot"]["report"],
                                        "research.md", "text/markdown")
                if cols[1].button("Prepare PDF"):
                    st.session_state["pdf-" + selected] = call("GET", base + "?format=pdf").content
                if "pdf-" + selected in st.session_state:
                    cols[1].download_button("Download PDF", st.session_state["pdf-" + selected],
                                            "research.pdf", "application/pdf")
        except httpx.HTTPError:
            st.error("Session data could not be loaded.")
    view()
