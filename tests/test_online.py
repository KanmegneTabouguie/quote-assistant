"""Opt-in live integration tests. Skipped by default (and in CI).

Run the MCP half (no credentials needed):
    UNDERWRITING_MCP_CMD="uv run --directory ../01-underwriting-data-tools underwriting-tools" \
        uv run pytest -m online -k mcp

Run the full agent end-to-end (needs the LiteLLM gateway + a key):
    LITELLM_BASE_URL=http://localhost:4000 LITELLM_API_KEY=... \
    UNDERWRITING_MCP_CMD="uv run --directory ../01-underwriting-data-tools underwriting-tools" \
        uv run pytest -m online
"""

from __future__ import annotations

import os

import pytest

from quote_assistant.domain.models import QuoteContext, QuoteRequest
from quote_assistant.infrastructure.clock import SystemClock
from quote_assistant.infrastructure.mcp_tools import McpToolPort

pytestmark = pytest.mark.online

_MCP_CMD = os.getenv("UNDERWRITING_MCP_CMD")
_HAS_LLM = bool(os.getenv("LITELLM_BASE_URL") and os.getenv("LITELLM_API_KEY"))

requires_mcp = pytest.mark.skipif(not _MCP_CMD, reason="set UNDERWRITING_MCP_CMD to #1's launch command")
requires_llm = pytest.mark.skipif(not _HAS_LLM, reason="set LITELLM_BASE_URL + LITELLM_API_KEY")

EXPECTED_TOOLS = {
    "geocode_address",
    "lookup_company",
    "get_peril_exposure",
    "fx_convert",
    "list_public_holidays",
    "screen_entity",
    "lookup_lei",
    "screen_adverse_media",
}


@requires_mcp
def test_mcp_live_lists_and_calls_tools() -> None:
    tools = McpToolPort(_MCP_CMD.split(), SystemClock())  # type: ignore[union-attr]
    tools.connect()
    try:
        names = {t.name for t in tools.list_tools()}
        assert names >= EXPECTED_TOOLS
        result = tools.call("fx_convert", {"amount": 100, "from_ccy": "EUR", "to_ccy": "EUR"})
        assert result.ok is True
        assert result.data.get("rate") == 1.0
    finally:
        tools.close()


@requires_mcp
def test_mcp_live_upstream_schemas() -> None:
    """Hit real public upstreams to catch schema/behaviour drift (the point of the nightly run)."""
    tools = McpToolPort(_MCP_CMD.split(), SystemClock())  # type: ignore[union-attr]
    tools.connect()
    try:
        fx = tools.call("fx_convert", {"amount": 100, "from_ccy": "EUR", "to_ccy": "USD"})
        assert fx.ok is True, fx.error
        assert isinstance(fx.data.get("rate"), (int, float)) and float(fx.data["rate"]) > 0  # type: ignore[arg-type]

        geo = tools.call("geocode_address", {"query": "8 boulevard du Port 95000"})
        assert geo.ok is True, geo.error
        assert isinstance(geo.data.get("insee"), str)
    finally:
        tools.close()


@requires_mcp
@requires_llm
def test_agent_live_end_to_end() -> None:
    from quote_assistant.app import run_quote

    request = QuoteRequest(
        sum_insured=1_000_000,
        currency="USD",
        company_or_siren="552100554",
        address="10 rue de Rivoli, Paris",
    )
    ctx, summary = run_quote(request)

    assert isinstance(ctx, QuoteContext)
    assert "advisory" in summary.lower()
    # grounding holds: nothing populated without a citation
    for name in ("location", "company", "legal_entity", "peril_exposure", "sum_insured_normalized"):
        if getattr(ctx, name) is not None:
            assert name in ctx.citations
