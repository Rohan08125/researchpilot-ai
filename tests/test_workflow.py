import asyncio

from src.config import Settings
from src.graph import run
from src.state import Assessment, Claim, Findings, Plan, Request, Review, Source, Task
from src.agents.critic import assess
from src.graph import initial
from src.tools.web_search import merge_sources, source_from_result


class RetrySearch:
    def __init__(self, fail=False):
        self.queries = []
        self.fail = fail

    async def search(self, request):
        self.queries.append(request.query)
        if self.fail and len(self.queries) == 1:
            raise OSError("fixture failure")
        return [Source(id=str(len(self.queries)),
                       url=f"https://example.com/{len(self.queries)}",
                       title="Cedar telemetry pilot records",
                       content=f"The pilot recorded {len(self.queries)} readings per hour.")]


def execute(search, **options):
    request = Request(objective="Compare Cedar and Flint telemetry", depth="quick", **options)
    return asyncio.run(run(request, Settings(research_mode="offline"), search_provider=search))


def test_feedback_loop_reaches_writer():
    search = RetrySearch()
    result = execute(search)
    assert result["iterations"] == result["calls"] == 2
    assert "corroboration" in search.queries[1]
    assert [event.agent for event in result["events"] if event.status == "complete"] == [
        "planner", "researcher", "analyst", "critic", "researcher", "analyst", "critic", "writer"
    ]
    assert "https://example.com/2" in result["report"]


def test_iteration_limit():
    state = execute(RetrySearch(), max_iterations=1)
    assert state["iterations"] == 1
    assert state["calls"] == 1
    assert state["report"]


def test_query_limit():
    state = execute(RetrySearch(), max_queries=1)
    assert state["iterations"] == state["calls"] == 1


def test_recovery_after_failed_search():
    state = execute(RetrySearch(fail=True))
    assert state["calls"] == 2
    assert len(state["sources"]) == 1
    assert "Search request failed (OSError)" in state["report"]


def test_evidence_gate_blocks_invalid_reference():
    state = initial(Request(objective="Check the telemetry pilot"))
    state["findings"] = Findings(claims=[Claim(text="A proposed finding", source_id="made-up",
                                              quote="A fabricated source quote")], contradictions=[])
    review = assess(state, Review(assessments=[], followups=[], limitations=[]))
    assert review.assessments[0].supported is False


def test_relevance_is_independent_of_excerpt_support():
    sentence = "The insulated room used 12 kilowatt-hours over the six-hour test."
    source = Source(id="orchard", title="Mango Orchard cooling outcomes",
                    url="https://example.com/orchard", content=sentence)
    state = initial(Request(objective="Compare Cedar and Flint telemetry"))
    state["sources"] = [source]
    state["findings"] = Findings(claims=[
        Claim(text=sentence, quote=sentence, source_id=source.id)
    ], contradictions=[])
    decision = assess(state, None).assessments[0]
    assert decision.traceable and decision.evidence_support
    assert decision.relevant is False and decision.supported is False


def test_conflicts_trigger_targeted_query_and_remain_uncertain():
    class ConflictingSearch(RetrySearch):
        async def search(self, request):
            self.queries.append(request.query)
            if len(self.queries) > 1:
                return []
            return [Source(id=str(value), url=f"https://example.com/{value}",
                           title="Cedar telemetry readings",
                           content=f"Cedar telemetry recorded {value} readings per hour.")
                    for value in (11, 19)]

    search = ConflictingSearch()
    state = execute(search)
    assert state["iterations"] == 2
    assert "readings per hour" in search.queries[1]
    assert "independent reconciliation" in search.queries[1]
    assert all(item.contradictory and not item.supported for item in state["review"].assessments)
    summary, uncertain = state["report"].split("## Uncertain conclusions")
    assert "recorded 11 readings" not in summary
    assert "recorded 11 readings" in uncertain


def test_live_missing_judgment_withholds_an_exact_quote():
    sentence = "Cedar telemetry recorded 11 readings per hour."
    source = Source(id="cedar", title="Cedar telemetry", url="https://example.com/cedar",
                    content=sentence)
    state = initial(Request(objective="Compare Cedar telemetry reports"))
    state["sources"] = [source]
    state["findings"] = Findings(claims=[
        Claim(text=sentence, quote=sentence, source_id=source.id)
    ], contradictions=[])
    item = assess(state, None, live=True).assessments[0]
    assert item.traceable and item.evidence_support is None
    assert not item.supported


def test_deduplication():
    result = {"url": "https://example.com/a?utm_source=campaign#top",
              "content": "The evidence is identical."}
    source = source_from_result(result)
    assert str(source.url) == "https://example.com/a"
    mirror = source_from_result({**result, "url": "https://example.org/mirror"})
    assert merge_sources([source], [mirror, source], 3) == [source]


def test_deadline_yields_a_limited_report():
    class SlowSearch:
        async def search(self, request):
            await asyncio.sleep(60)
            return []

    state = execute(SlowSearch(), timeout_seconds=5)
    assert state["calls"] == 1
    assert state["events"][-1].status == "limited"
    assert "Execution deadline reached." in state["report"]


def test_mocked_live_orchestration(monkeypatch):
    sentence = "The pilot recorded 1 readings per hour."

    class StubModel:
        async def generate(self, schema, instruction, payload):
            responses = {
                Plan: Plan(tasks=[Task(question="Read the pilot", query="pilot")]),
                Findings: Findings(claims=[
                    Claim(text=sentence, quote=sentence, source_id="1"),
                    Claim(text="Fabricated details", quote="An invented long excerpt", source_id="1"),
                ], contradictions=[]),
                Review: Review(assessments=[
                    Assessment(claim_index=i, supported=True, quality="medium", reason="Stub",
                               relevant=True)
                    for i in range(2)
                ], followups=["independent pilot evidence"], limitations=[]),
            }
            return responses[schema], 10

    search = RetrySearch()
    monkeypatch.setattr("src.graph.providers", lambda settings: (search, StubModel()))
    result = asyncio.run(run(Request(objective="Read the pilot", max_iterations=2),
                             Settings(research_mode="live")))
    assert result["tokens"] == 50
    assert result["calls"] == 2
    assert sentence in result["report"]
    assert "Fabricated details" not in result["report"]
