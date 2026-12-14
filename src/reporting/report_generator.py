import re

from src.state import State


def plain(value: str) -> str:
    return re.sub(r"([\\`*_{}\[\]<>#|~!])", r"\\\1", " ".join(value.split()))


def render(state: State, mode: str, baseline: bool = False) -> str:
    claims = state["findings"].claims
    indexes = ([i for i in range(len(claims))] if baseline else
               [item.claim_index for item in state["review"].assessments if item.supported])
    approved = [claims[i] for i in indexes]
    uncertain = [(claims[item.claim_index], item.reason) for item in state["review"].assessments
                 if not item.supported and item.relevant is True and item.traceable is True]
    referenced = {claim.source_id for claim in approved} | {claim.source_id for claim, _ in uncertain}
    sources = {source.id: source for source in state["sources"]}
    refs = {sid: number for number, sid in enumerate(
        (sid for sid in sources if sid in referenced), start=1)}

    def cite(claim):
        if claim.source_id not in refs:
            return plain(claim.text) + " (citation unavailable)"
        sid = claim.source_id
        url = str(sources[sid].url).replace("(", "%28").replace(")", "%29")
        return f"{plain(claim.text)} [S{refs[sid]}]({url})"

    lines = ["# ResearchPilot AI report", "", f"Mode **{mode}**", "",
             "## Executive summary", ""]
    lines.extend(["- " + cite(claim) for claim in approved[:3]] or ["Insufficient evidence."])
    lines.extend(["", "## Research objective", "", plain(state["request"].objective)])
    for label, section in [("Key findings", None), ("Comparative analysis", "comparison"),
                           ("Opportunities", "opportunities"), ("Risks", "risks")]:
        lines.extend(["", f"## {label}", ""])
        selected = [claim for claim in approved if section is None or claim.section == section]
        if section == "comparison" and selected:
            lines.extend(["| Comparison |", "| --- |"])
            lines.extend([f"| {cite(claim)} |" for claim in selected])
        else:
            lines.extend(["- " + cite(claim) for claim in selected] or ["No supported entry."])
    lines.extend(["", "## Uncertain conclusions", ""])
    lines.extend([f"- **Unresolved** · {cite(claim)} — {plain(reason)}"
                  for claim, reason in uncertain] or ["No unresolved candidate was reported."])
    lines.extend(["", "## Evidence limitations", ""])
    limitations = list(state["review"].limitations) + state["errors"]
    if mode == "offline":
        limitations.append("Original synthetic fixture evidence. Results describe fictional scenarios.")
    if baseline:
        limitations.append("Single-pass benchmark output. Claims were not verified by a critic.")
    if state["findings"].contradictions:
        limitations.append("Potential contradictions were flagged in the analysis and require review.")
    if not baseline and state["queries"] and (
        state["iterations"] >= state["request"].max_iterations
        or state["calls"] >= state["request"].max_queries
        or len(state["sources"]) >= state["request"].max_sources
    ):
        limitations.append("A research budget was reached with follow-up queries pending.")
    lines.extend(["- " + plain(item) for item in dict.fromkeys(limitations)] or
                 ["Coverage is limited to retrieved excerpts."])
    lines.extend(["", "## Conclusion", "",
                  f"{len(approved)} findings and {len(uncertain)} unresolved candidates "
                  f"reported from {len(refs)} cited sources.",
                  "", "## References", ""])
    for sid, number in refs.items():
        source = sources[sid]
        url = str(source.url).replace("(", "%28").replace(")", "%29")
        lines.append(f"- S{number} [{plain(source.title)}]({url})"
                     + (f" ({plain(source.published)})" if source.published else ""))
    return "\n".join(lines) + "\n"
