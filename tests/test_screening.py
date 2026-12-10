from __future__ import annotations

from quote_assistant.application.screening import run_screening
from quote_assistant.domain.grounding import QuoteContextBuilder
from quote_assistant.domain.models import QuoteRequest
from tests.fakes import FakeToolPort, tool_result

REQUEST = QuoteRequest(sum_insured=1_000, currency="EUR", company_or_siren="ACME SA")
AVAILABLE = {"screen_entity", "screen_adverse_media"}


def _tools_with(sanctions_hit: bool) -> FakeToolPort:
    entity = (
        {"decision": "review", "hits": [{"caption": "ACME SA", "match_score": 0.9, "datasets": ["eu_sanctions"]}]}
        if sanctions_hit
        else {"decision": "clear", "hits": []}
    )
    return FakeToolPort(
        results={
            "screen_entity": tool_result("screen_entity", entity, source="OpenSanctions/yente"),
            "screen_adverse_media": tool_result(
                "screen_adverse_media", {"signal": "none", "articles": []}, source="GDELT"
            ),
        }
    )


def test_sanctions_hit_becomes_alert() -> None:
    builder = QuoteContextBuilder()
    run_screening(builder, _tools_with(sanctions_hit=True), REQUEST, AVAILABLE)
    ctx = builder.build()
    sanctions = [a for a in ctx.alerts if a.kind == "sanctions"]
    assert len(sanctions) == 1
    assert sanctions[0].subject == "ACME SA"


def test_clear_screen_has_no_alerts_and_no_unresolved() -> None:
    builder = QuoteContextBuilder()
    run_screening(builder, _tools_with(sanctions_hit=False), REQUEST, AVAILABLE)
    ctx = builder.build()
    assert ctx.alerts == []
    assert ctx.unresolved == []


def test_unavailable_tools_mark_unresolved() -> None:
    builder = QuoteContextBuilder()
    run_screening(builder, _tools_with(sanctions_hit=False), REQUEST, available=set())
    ctx = builder.build()
    assert "sanctions_alerts" in ctx.unresolved
    assert "adverse_media_alerts" in ctx.unresolved


def test_no_entity_name_marks_unresolved() -> None:
    builder = QuoteContextBuilder()
    request = QuoteRequest(sum_insured=1_000, currency="EUR")  # no company_or_siren
    run_screening(builder, _tools_with(sanctions_hit=False), request, AVAILABLE)
    ctx = builder.build()
    assert "sanctions_alerts" in ctx.unresolved
    assert "adverse_media_alerts" in ctx.unresolved
