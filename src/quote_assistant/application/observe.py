"""Observe: map a tool result to a grounded QuoteContext field, or to unresolved.

Deterministic domain logic. Tool output is data only (an observation): screening free-text lands
inside an Alert, never in the agent's instructions. The field keys below match Project #1's result
models (e.g. company 'denomination', lei 'parent_lei', screening hits 'caption').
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

TOOL_FIELD: dict[str, str] = {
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
        builder.mark_unresolved(TOOL_FIELD.get(result.name, result.name))
        return

    d = result.data
    name = result.name

    if name == "geocode_address":
        builder.ground("location", Location(label=_str(d, "label"), insee=_opt(d, "insee")), citation)
    elif name == "lookup_company":
        builder.ground(
            "company",
            Company(name=_str(d, "denomination"), siren=_opt(d, "siren"), status=_opt(d, "status")),
            citation,
        )
    elif name == "lookup_lei":
        builder.ground("legal_entity", LegalEntity(lei=_str(d, "lei"), parent=_opt(d, "parent_lei")), citation)
    elif name == "get_peril_exposure":
        builder.ground(
            "peril_exposure",
            PerilExposure(
                peril=_str(d, "peril"),
                metric=_str(d, "metric"),
                value=_float(d, "value"),
                unit=_str(d, "unit"),
                window=_str(d, "window"),
            ),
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
        for hit in _list(d, "hits"):
            builder.add_alert(
                Alert(
                    kind="sanctions",
                    subject=_str(hit, "caption"),
                    detail=str(hit.get("datasets") or hit.get("topics") or ""),
                    citation=citation,
                )
            )
    elif name == "screen_adverse_media":
        for article in _list(d, "articles"):
            builder.add_alert(
                Alert(
                    kind="adverse_media",
                    subject=_str(article, "title"),
                    detail=_str(article, "domain"),
                    citation=citation,
                )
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


def _list(d: dict[str, object], key: str) -> list[dict[str, object]]:
    value = d.get(key)
    out: list[dict[str, object]] = []
    if isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                out.append(cast("dict[str, object]", item))
    return out
