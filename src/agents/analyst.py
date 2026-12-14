from src.state import Claim, Findings, Source


def extract(sources: list[Source]) -> Findings:
    """Extract complete, attributable lines from the supplied evidence."""
    claims = []
    seen = set()
    for source in sources:
        for line in source.content.splitlines():
            text = line.strip()
            if len(text) < 25 or text in seen:
                continue
            seen.add(text)
            lower = text.casefold()
            section = "findings"
            if "compared with" in lower:
                section = "comparison"
            elif "risk" in lower or "limitation" in lower:
                section = "risks"
            elif "opportunity" in lower:
                section = "opportunities"
            claims.append(Claim(text=text[:500], source_id=source.id,
                                quote=text[:500], section=section))
            if len(claims) >= 24:
                return Findings(claims=claims, contradictions=[])
    return Findings(claims=claims, contradictions=[])
