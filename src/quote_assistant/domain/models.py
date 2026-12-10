"""Pure domain models and value objects. No I/O, no LLM, no framework.

The grounding guarantee lives in the shape of ``QuoteContext``: every populated grounded field
must have a matching entry in ``citations`` (enforced by the builder in ``grounding.py``).
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# The grounded fields of a QuoteContext (each must carry a citation when populated).
GROUNDED_FIELDS: tuple[str, ...] = (
    "location",
    "company",
    "legal_entity",
    "peril_exposure",
    "sum_insured_normalized",
)


class Citation(BaseModel):
    """Where a field's value came from: the tool, its upstream source, and when."""

    tool: str
    source: str
    fetched_at: datetime


class Location(BaseModel):
    label: str
    insee: str | None = None


class Company(BaseModel):
    name: str
    siren: str | None = None
    status: str | None = None


class LegalEntity(BaseModel):
    lei: str
    parent: str | None = None


class PerilExposure(BaseModel):
    flood: str | None = None
    storm: str | None = None
    heat: str | None = None


class MoneyNormalized(BaseModel):
    amount: float
    currency: str
    rate: float


AlertKind = Literal["sanctions", "adverse_media"]


class Alert(BaseModel):
    """A screening hit: an alert for a human, never an automated decision."""

    kind: AlertKind
    subject: str
    detail: str
    citation: Citation


class QuoteRequest(BaseModel):
    sum_insured: float
    currency: str
    address: str | None = None
    company_or_siren: str | None = None


class QuoteContext(BaseModel):
    """The grounded, cited bundle the agent assembles. Assembled by code, not by the model."""

    location: Location | None = None
    company: Company | None = None
    legal_entity: LegalEntity | None = None
    peril_exposure: PerilExposure | None = None
    sum_insured_normalized: MoneyNormalized | None = None

    alerts: list[Alert] = Field(default_factory=list)
    citations: dict[str, Citation] = Field(default_factory=dict)
    unresolved: list[str] = Field(default_factory=list)
    budget_capped: bool = False
