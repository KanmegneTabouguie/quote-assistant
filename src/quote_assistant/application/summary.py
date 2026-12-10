"""Deterministic advisory summary rendered from a QuoteContext. No LLM.

Rendering from the already-grounded context (rather than asking the model to write prose) means
the summary can contain nothing that is not in the context: no hallucination in the text a human
reads.
"""

from __future__ import annotations

from quote_assistant.domain.models import QuoteContext


def render_summary(ctx: QuoteContext) -> str:
    lines: list[str] = [
        "AI-generated advisory. Not a pricing or underwriting decision.",
        "",
    ]

    if ctx.location is not None:
        insee = f" (INSEE {ctx.location.insee})" if ctx.location.insee else ""
        lines.append(f"Location: {ctx.location.label}{insee}")
    if ctx.company is not None:
        siren = f", SIREN {ctx.company.siren}" if ctx.company.siren else ""
        lines.append(f"Company: {ctx.company.name}{siren}")
    if ctx.legal_entity is not None:
        parent = f", parent {ctx.legal_entity.parent}" if ctx.legal_entity.parent else ""
        lines.append(f"Legal entity: LEI {ctx.legal_entity.lei}{parent}")
    if ctx.peril_exposure is not None:
        p = ctx.peril_exposure
        perils = ", ".join(f"{k}={v}" for k, v in (("flood", p.flood), ("storm", p.storm), ("heat", p.heat)) if v)
        lines.append(f"Peril exposure: {perils or 'none reported'}")
    if ctx.sum_insured_normalized is not None:
        m = ctx.sum_insured_normalized
        lines.append(f"Sum insured (normalized): {m.amount} {m.currency} (rate {m.rate})")

    if ctx.alerts:
        lines.append("")
        lines.append(f"Screening alerts requiring human acknowledgement: {len(ctx.alerts)}")
        for a in ctx.alerts:
            lines.append(f"  - [{a.kind}] {a.subject}")

    if ctx.unresolved:
        lines.append("")
        lines.append("Unresolved (not grounded): " + ", ".join(ctx.unresolved))

    if ctx.budget_capped:
        lines.append("")
        lines.append("Note: token budget reached; this is a partial result.")

    return "\n".join(lines)
