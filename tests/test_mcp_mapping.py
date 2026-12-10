from __future__ import annotations

from datetime import UTC, datetime

from quote_assistant.infrastructure.mcp_tools import to_tool_result

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_maps_ok_result_with_source_and_time() -> None:
    r = to_tool_result(
        "fx_convert",
        {"source": "Frankfurter", "fetched_at": "2026-11-29T00:00:00Z", "amount_converted": 100.0},
        is_error=False,
        now=NOW,
    )
    assert r.ok is True
    assert r.name == "fx_convert"
    assert r.source == "Frankfurter"
    assert r.fetched_at.year == 2026 and r.fetched_at.month == 11


def test_error_result_defaults_source_to_tool_name() -> None:
    r = to_tool_result("geocode_address", None, is_error=True, now=NOW)
    assert r.ok is False
    assert r.source == "geocode_address"
    assert r.fetched_at == NOW
    assert r.data == {}


def test_error_code_is_captured() -> None:
    r = to_tool_result("geocode_address", None, is_error=True, now=NOW, error="invalid_input")
    assert r.ok is False
    assert r.error == "invalid_input"
