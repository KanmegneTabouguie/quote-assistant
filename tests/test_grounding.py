from __future__ import annotations

import pytest

from quote_assistant.domain.grounding import GroundingError, QuoteContextBuilder
from quote_assistant.domain.models import Citation, Location
from tests.fakes import FIXED_NOW

CITATION = Citation(tool="geocode_address", source="BAN", fetched_at=FIXED_NOW)


def test_ground_sets_field_and_citation() -> None:
    b = QuoteContextBuilder()
    b.ground("location", Location(label="10 rue de Rivoli"), CITATION)
    ctx = b.build()
    assert ctx.location is not None
    assert ctx.location.label == "10 rue de Rivoli"
    assert ctx.citations["location"].source == "BAN"


def test_unknown_field_rejected() -> None:
    b = QuoteContextBuilder()
    with pytest.raises(GroundingError):
        b.ground("premium", object(), CITATION)


def test_unresolved_is_deduplicated() -> None:
    b = QuoteContextBuilder()
    b.mark_unresolved("company")
    b.mark_unresolved("company")
    assert b.build().unresolved == ["company"]


def test_build_rejects_field_without_citation() -> None:
    b = QuoteContextBuilder()
    # Bypass the builder to simulate a field set without a citation.
    b._ctx.location = Location(label="x")
    with pytest.raises(GroundingError):
        b.build()


def test_build_returns_independent_copy() -> None:
    b = QuoteContextBuilder()
    first = b.build()
    b.mark_unresolved("company")
    assert first.unresolved == []  # the earlier snapshot is not mutated
