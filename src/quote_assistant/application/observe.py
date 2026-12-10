"""Observe: map a tool result to a grounded QuoteContext field, or to unresolved.

This is deterministic domain logic. Tool output is treated as data only (an observation):
screening free-text lands inside an Alert, never in the agent's instructions.
"""

from __future__ import annotations

from typing import cast

from quote_assistant.application.ports import ToolResult
from quote_assistant.domain.grounding import QuoteContextBuilder
from quote_assistant.domain.models import (
    Alert,
    Citation,
    Company,
    LegalEntity,
    Location,
    MoneyNormalized,
    PerilExposure,
)

# Tool name -> the logical field it resolves (used for unresolved marking on failure).
_FIELD_FOR: dict[str, str] = {
    "geocode_address": "location",
    "lookup_company": "company",
    "lookup_lei": "legal_entity",
    "get_peril_exposure": "peril_exposure",
    "fx_convert": "sum_insured_normalized",
    "screen_entity": "sanctions_alerts",
    "screen_adverse_media": "adverse_media_alerts",
}


def observe(builder: QuoteContextBuilder, result: ToolResult) -> None:
    citation = Citation(tool=result.name, source=result.source, fetched_at=result.fetched_at)

    if not result.ok:
        builder.mark_unresolved(_FIELD_FOR.get(result.name, result.name))
        return

    d = result.data
    name = result.name

    if name == "geocode_address":
        builder.ground("location", Location(label=_str(d, "label"), insee=_opt(d, "insee")), citation)
    elif name == "lookup_company":
        builder.ground(
            "company",
            Company(name=_str(d, "name"), siren=_opt(d, "siren"), status=_opt(d, "status")),
            citation,
        )
    elif name == "lookup_lei":
        builder.ground("legal_entity", LegalEntity(lei=_str(d, "lei"), parent=_opt(d, "parent")), citation)
    elif name == "get_peril_exposure":
        builder.ground(
            "peril_exposure",
            PerilExposure(flood=_opt(d, "flood"), storm=_opt(d, "storm"), heat=_opt(d, "heat")),
            citation,
        )
    elif name == "fx_convert":
        builder.ground(
            "sum_insured_normalized",
            MoneyNormalized(
                amount=_float(d, "amount_converted"),
                currency=_str(d, "to_ccy"),
                rate=_float(d, "rate"),
            ),
            citation,
        )
    elif name == "screen_entity":
        for hit in _hits(d):
            builder.add_alert(
                Alert(kind="sanctions", subject=_str(hit, "name"), detail=_str(hit, "detail"), citation=citation)
            )
    elif name == "screen_adverse_media":
        for hit in _hits(d):
            builder.add_alert(
                Alert(kind="adverse_media", subject=_str(hit, "title"), detail=_str(hit, "snippet"), citation=citation)
            )
    else:
        builder.mark_unresolved(name)


def _str(d: dict[str, object], key: str, default: str = "") -> str:
    v = d.get(key)
    return v if isinstance(v, str) else default


def _opt(d: dict[str, object], key: str) -> str | None:
    v = d.get(key)
    return v if isinstance(v, str) else None


def _float(d: dict[str, object], key: str, default: float = 0.0) -> float:
    v = d.get(key)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else default


def _hits(d: dict[str, object]) -> list[dict[str, object]]:
    hits = d.get("hits")
    out: list[dict[str, object]] = []
    if isinstance(hits, list):
        for h in hits:
            if isinstance(h, dict):
                out.append(cast("dict[str, object]", h))
    return out
