"""The grounding rule, as a builder: a field can only be set together with its citation.

This is what makes "no hallucinated field" a structural guarantee rather than a prompt wish:
the assembly code is the only thing that can populate a field, and it must supply a citation.
"""

from __future__ import annotations

from quote_assistant.domain.models import GROUNDED_FIELDS, Alert, Citation, QuoteContext


class GroundingError(ValueError):
    """Raised when a grounded field would be populated without a citation."""


class QuoteContextBuilder:
    def __init__(self) -> None:
        self._ctx = QuoteContext()

    def ground(self, field: str, value: object, citation: Citation) -> None:
        if field not in GROUNDED_FIELDS:
            raise GroundingError(f"unknown grounded field: {field}")
        setattr(self._ctx, field, value)
        self._ctx.citations[field] = citation

    def mark_unresolved(self, field: str) -> None:
        if field not in self._ctx.unresolved:
            self._ctx.unresolved.append(field)

    def add_alert(self, alert: Alert) -> None:
        self._ctx.alerts.append(alert)

    def cap_budget(self) -> None:
        self._ctx.budget_capped = True

    def build(self) -> QuoteContext:
        """Return an independent copy, after checking the grounding invariant."""
        for field in GROUNDED_FIELDS:
            if getattr(self._ctx, field) is not None and field not in self._ctx.citations:
                raise GroundingError(f"field '{field}' populated without a citation")
        return self._ctx.model_copy(deep=True)
