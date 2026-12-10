"""Deterministic screening stage: always screen the identified entity, as alerts for a human.

Hardened on purpose (FR7, governance): screening is NOT left to the model's discretion, which could
skip it or be steered by injected text. After grounding, the code screens the identified entity;
results become alerts, never a decision. A tool that is unavailable or disabled (e.g. #1's
SCREENING_ENABLED off) surfaces as unresolved ("screening not performed"), never a silent pass.
"""

from __future__ import annotations

from quote_assistant.application.observe import observe
from quote_assistant.application.ports import ToolPort
from quote_assistant.domain.grounding import QuoteContextBuilder
from quote_assistant.domain.models import QuoteRequest

SANCTIONS_TOOL = "screen_entity"
ADVERSE_TOOL = "screen_adverse_media"
_FIELD = {SANCTIONS_TOOL: "sanctions_alerts", ADVERSE_TOOL: "adverse_media_alerts"}


def run_screening(
    builder: QuoteContextBuilder,
    tools: ToolPort,
    request: QuoteRequest,
    available: set[str],
) -> None:
    context = builder.build()
    name = (context.company.name if context.company else "") or (request.company_or_siren or "")
    if not name:
        for field in _FIELD.values():
            builder.mark_unresolved(field)
        return

    screen_calls: tuple[tuple[str, dict[str, object]], ...] = (
        (SANCTIONS_TOOL, {"name": name, "entity_type": "company"}),
        (ADVERSE_TOOL, {"name": name}),
    )
    for tool, args in screen_calls:
        if tool not in available:
            builder.mark_unresolved(_FIELD[tool])
            continue
        try:
            result = tools.call(tool, args)
        except Exception:
            builder.mark_unresolved(_FIELD[tool])
            continue
        observe(builder, result)
