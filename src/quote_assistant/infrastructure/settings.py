"""Environment-driven settings. No secrets in code; sensible offline defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    token_cap: int = 20_000
    litellm_base_url: str | None = None
    litellm_api_key: str | None = None
    litellm_model_tier: str = "tier-premium"  # anthropic/sonnet via the gateway (see ADR-0006)
    mcp_cmd: list[str] = field(default_factory=lambda: ["uv", "run", "underwriting-tools"])
    langfuse_enabled: bool = False


def load_settings() -> Settings:
    cmd = os.getenv("UNDERWRITING_MCP_CMD", "uv run underwriting-tools").split()
    return Settings(
        token_cap=int(os.getenv("QUOTE_TOKEN_CAP", "20000")),
        litellm_base_url=os.getenv("LITELLM_BASE_URL") or None,
        litellm_api_key=os.getenv("LITELLM_API_KEY") or None,
        litellm_model_tier=os.getenv("LITELLM_MODEL_TIER", "tier-premium"),
        mcp_cmd=cmd,
        langfuse_enabled=bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")),
    )
