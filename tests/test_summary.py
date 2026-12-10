from __future__ import annotations

from quote_assistant.application.summary import render_summary
from quote_assistant.domain.models import Alert, Citation, Company, Location, QuoteContext
from tests.fakes import FIXED_NOW

CIT = Citation(tool="t", source="s", fetched_at=FIXED_NOW)


def _ctx() -> QuoteContext:
    return QuoteContext(
        location=Location(label="Paris", insee="75101"),
        company=Company(name="ACME SA", siren="552100554"),
        alerts=[Alert(kind="sanctions", subject="ACME", detail="listed", citation=CIT)],
        citations={"location": CIT, "company": CIT},
        unresolved=["legal_entity"],
    )


def test_summary_is_deterministic_and_grounded() -> None:
    out1 = render_summary(_ctx())
    out2 = render_summary(_ctx())
    assert out1 == out2  # deterministic
    assert "AI-generated advisory" in out1
    assert "ACME SA" in out1
    assert "Paris" in out1
    assert "acknowledgement" in out1  # alert surfaced
    assert "legal_entity" in out1  # unresolved surfaced


def test_summary_mentions_budget_when_capped() -> None:
    ctx = _ctx()
    ctx.budget_capped = True
    assert "partial result" in render_summary(ctx)
