"""Composition root: wire the live adapters into the orchestrator and run one request."""

from __future__ import annotations

from quote_assistant.application.ports import ToolPort, TracePort
from quote_assistant.application.summary import render_summary
from quote_assistant.domain.models import QuoteContext, QuoteRequest
from quote_assistant.infrastructure.clock import SystemClock
from quote_assistant.infrastructure.graph import LangGraphOrchestrator
from quote_assistant.infrastructure.langfuse_trace import build_tracer
from quote_assistant.infrastructure.litellm_llm import LiteLLMLlm
from quote_assistant.infrastructure.mcp_tools import McpToolPort
from quote_assistant.infrastructure.settings import Settings, load_settings


def build_orchestrator(settings: Settings, tools: ToolPort, trace: TracePort) -> LangGraphOrchestrator:
    llm = LiteLLMLlm(
        model_tier=settings.litellm_model_tier,
        base_url=settings.litellm_base_url,
        api_key=settings.litellm_api_key,
    )
    return LangGraphOrchestrator(
        llm=llm, tools=tools, clock=SystemClock(), trace=trace, token_cap=settings.token_cap
    )


def run_quote(request: QuoteRequest, settings: Settings | None = None) -> tuple[QuoteContext, str]:
    cfg = settings or load_settings()
    tools = McpToolPort(cfg.mcp_cmd, SystemClock())
    tools.connect()
    trace = build_tracer(cfg.langfuse_enabled)
    try:
        ctx = build_orchestrator(cfg, tools, trace).run(request)
    finally:
        tools.close()
        trace.flush()
    return ctx, render_summary(ctx)
