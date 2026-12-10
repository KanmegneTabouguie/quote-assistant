from __future__ import annotations

import pytest

from quote_assistant.infrastructure.settings import load_settings


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "QUOTE_TOKEN_CAP",
        "LITELLM_BASE_URL",
        "UNDERWRITING_MCP_CMD",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
    s = load_settings()
    assert s.token_cap == 20_000
    assert s.litellm_base_url is None
    assert s.langfuse_enabled is False


def test_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUOTE_TOKEN_CAP", "500")
    monkeypatch.setenv("UNDERWRITING_MCP_CMD", "uv run x")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    s = load_settings()
    assert s.token_cap == 500
    assert s.mcp_cmd == ["uv", "run", "x"]
    assert s.langfuse_enabled is True
