"""Combine excerpt checks with independently recorded relevance and support decisions."""
import re
from collections import defaultdict
from datetime import date

from src.state import Assessment, Claim, Review, Source, State
from src.tools.web_search import words

GENERIC = {"assess", "check", "describe", "determine", "evidence", "evaluate", "find",
           "findings", "identify", "investigate", "opportunities", "outcomes", "pilot",
           "project", "results", "review", "risks", "summarize", "study", "test", "trial"}
NUMBER = re.compile(r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)")


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def traceable(claim: Claim, source: Source | None) -> bool:
    return bool(source and len(normalize(claim.quote)) >= 16
                and normalize(claim.quote) in normalize(source.content))


def topic_terms(text: str) -> set[str]:
    return {word for word in words(text) - GENERIC if len(word) > 1 and not word.isdigit()}


def lexical_relevance(objective: str, claim: Claim, source: Source | None) -> bool:
    anchors = topic_terms(objective)
    title_matches = anchors & topic_terms(source.title) if source else set()
    return bool(anchors & topic_terms(claim.text) or len(title_matches) >= 2)


def numeric_conflicts(claims: list[Claim], assessments: list[Assessment]) -> set[int]:
    """Flag different measurements in near-identical statements from distinct sources."""
    frames = defaultdict(list)
    for item in assessments:
        claim = claims[item.claim_index]
        sentence = normalize(claim.text)
        values = tuple(NUMBER.findall(sentence))
        if item.relevant and item.evidence_support and values:
            frames[NUMBER.sub("<value>", sentence)].append((item.claim_index, claim.source_id, values))
    return {index for group in frames.values() for index, source, values in group
            if any(other != source and differing != values for _, other, differing in group)}


def assess(state: State, modeled: Review | None, *, live: bool = False) -> Review:
    sources = {source.id: source for source in state["sources"]}
    claims = state["findings"].claims
    objective = state["request"].objective
    judgments = {item.claim_index: item for item in modeled.assessments} if modeled else {}
    limitations = list(modeled.limitations[:8]) if modeled else []
    assessments = []
    for index, claim in enumerate(claims):
        source = sources.get(claim.source_id)
        judgment = judgments.get(index)
        found = traceable(claim, source)
        support = (judgment.supported if judgment else None) if live else (
            normalize(claim.text) == normalize(claim.quote))
        relevant = (judgment.relevant if judgment else None) if live else lexical_relevance(
            objective, claim, source)
        assessments.append(Assessment(claim_index=index, supported=False,
            traceable=found, evidence_support=(support if found else None), relevant=relevant,
            quality=judgment.quality if judgment else "unknown",
            contradictory=bool(judgment and judgment.contradictory), reason=""))

    conflicts = numeric_conflicts(claims, assessments)
    for item in assessments:
        item.contradictory |= item.claim_index in conflicts
        item.supported = (item.traceable is True and item.evidence_support is True
                          and item.relevant is True and not item.contradictory
                          and item.quality != "low")
        if not item.traceable:
            item.reason = "The cited excerpt could not be located."
        elif item.relevant is False:
            item.reason = "The excerpt is off-topic for the research objective."
        elif item.contradictory:
            item.reason = "Comparable evidence disagrees and the conflict is unresolved."
        elif item.evidence_support is not True or item.relevant is not True:
            item.reason = "Support or relevance could not be established."
        elif item.quality == "low":
            item.reason = "The source quality judgment calls for corroboration."
        else:
            judgment = judgments.get(item.claim_index)
            item.reason = judgment.reason if judgment else "Relevant fixture excerpt located."

    for source in sources.values():
        try:
            age = (date.today() - date.fromisoformat((source.published or "")[:10])).days
        except ValueError:
            continue
        if age > 730:
            limitations.append(f"Publication date for {source.title} is more than two years old.")
    accepted_sources = {claims[item.claim_index].source_id for item in assessments if item.supported}
    disputed = [item for item in assessments if item.relevant and item.contradictory]
    if not accepted_sources:
        limitations.append("Insufficient evidence for a supported finding.")
    elif len(accepted_sources) == 1:
        limitations.append("Supported findings draw on one retrieved source.")
    if any(item.relevant is False for item in assessments):
        limitations.append("Off-topic candidates were excluded.")
    if disputed:
        limitations.append("Conflicting evidence remains unresolved.")
    if any(item.supported and item.quality == "unknown" for item in assessments):
        limitations.append("Source quality is unassessed for some supported findings.")

    followups = list(modeled.followups[:3]) if modeled else []
    if not followups:
        if disputed:
            claim = claims[disputed[0].claim_index]
            metric = NUMBER.sub("", claim.text)[:95].strip()
            followups = [f"{objective[:230]} {metric} independent reconciliation"]
        elif len(accepted_sources) < 2:
            suffix = ("corroboration outcomes alternative source"
                      if state["errors"] else "corroboration outcomes")
            followups = [f"{objective[:320]} {suffix}"]
    return Review(assessments=assessments, followups=followups, limitations=limitations)
