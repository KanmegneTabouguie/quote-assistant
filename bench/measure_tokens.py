"""FinOps measurement: the token cost of the agent's per-turn tool payload, and of a full run.

Mirrors Project #1's honest tiktoken approach. Two measurements:

1. Tool-schema payload (deterministic, needs only #1): the function-calling `tools=` payload sent on
   every turn, measured full vs optimized (relevant tools only + trimmed schemas), with the per-turn
   shrink as fields get grounded.
2. End-to-end run (optional, needs LiteLLM too): the real total token cost of one quote.

Run:
    UNDERWRITING_MCP_CMD="uv run --directory ../01-underwriting-data-tools underwriting-tools" \
        uv run python bench/measure_tokens.py
Add LITELLM_BASE_URL + LITELLM_API_KEY to also measure a live end-to-end run.
"""

from __future__ import annotations

import json
import os
import sys

import tiktoken

from quote_assistant.application.ports import ToolSpec
from quote_assistant.domain.models import GROUNDED_FIELDS, Citation, QuoteContext, QuoteRequest
from quote_assistant.infrastructure.clock import SystemClock
from quote_assistant.infrastructure.litellm_llm import TOOL_FIELD, action_tool_schema, relevant_tools
from quote_assistant.infrastructure.mcp_tools import McpToolPort

ENC = tiktoken.get_encoding("o200k_base")  # GPT-4o/4.1 proxy; Claude differs by a few percent


def toks(obj: object) -> int:
    return len(ENC.encode(json.dumps(obj)))


def _function_full(spec: ToolSpec) -> dict[str, object]:
    return {
        "type": "function",
        "function": {
            "name": spec.name,
            "description": spec.description,
            "parameters": spec.parameters or {"type": "object"},
        },
    }


def _core(specs: list[ToolSpec]) -> list[ToolSpec]:
    return [s for s in specs if TOOL_FIELD.get(s.name) in GROUNDED_FIELDS]


def _ctx_with(grounded: list[str]) -> QuoteContext:
    cit = Citation(tool="t", source="s", fetched_at=SystemClock().now())
    return QuoteContext(citations={f: cit for f in grounded})


def measure_schema(specs: list[ToolSpec]) -> None:
    core = _core(specs)
    full = [_function_full(s) for s in core]
    full.append({"type": "function", "function": {"name": "finish", "description": "Finish", "parameters": {}}})
    trimmed = action_tool_schema(core)

    print("## Tool-schema payload per turn (tiktoken o200k_base)\n")
    print("| Payload | Tools | Tokens |")
    print("|---------|------:|-------:|")
    print(f"| Full (all core tools, raw #1 schemas) | {len(core)} | {toks(full)} |")
    print(f"| Optimized (all core tools, trimmed schemas) | {len(core)} | {toks(trimmed)} |")
    delta = 100 * (toks(trimmed) - toks(full)) / toks(full)
    print(f"\nTrim-only delta: **{delta:.0f}%** (same tools, descriptions/patterns/$defs dropped).\n")

    print("### Per-turn shrink as fields get grounded (optimized)\n")
    print("| Grounded fields | Tools offered | Tokens |")
    print("|----------------:|--------------:|-------:|")
    request = QuoteRequest(sum_insured=1_000, currency="USD", company_or_siren="ACME", address="Paris")
    grounded: list[str] = []
    for i in range(len(GROUNDED_FIELDS) + 1):
        ctx = _ctx_with(grounded)
        offered = relevant_tools(request, ctx, core)
        print(f"| {i} | {len(offered)} | {toks(action_tool_schema(offered))} |")
        if i < len(GROUNDED_FIELDS):
            grounded.append(GROUNDED_FIELDS[i])


class _Recorder:
    def __init__(self) -> None:
        self.total_tokens = 0
        self.steps = 0
        self.tool_calls = 0

    def event(self, name: str, **attrs: object) -> None:
        if name == "plan":
            self.steps += 1
            tokens = attrs.get("tokens")
            if isinstance(tokens, int):
                self.total_tokens = tokens
        elif name == "tool":
            self.tool_calls += 1

    def flush(self) -> None:
        return None

    def trace_url(self) -> str | None:
        return None


def measure_run() -> None:
    from quote_assistant.app import build_orchestrator
    from quote_assistant.infrastructure.settings import load_settings

    cfg = load_settings()
    tools = McpToolPort(cfg.mcp_cmd, SystemClock())
    tools.connect()
    rec = _Recorder()
    try:
        request = QuoteRequest(
            sum_insured=1_000_000,
            currency="USD",
            company_or_siren="Carrefour",
            address="1 rue de Rivoli, 75001 Paris",
        )
        ctx = build_orchestrator(cfg, tools, rec).run(request)
    finally:
        tools.close()

    print("\n## End-to-end run (live)\n")
    print("| Metric | Value |")
    print("|--------|------:|")
    print(f"| LLM calls (steps) | {rec.steps} |")
    print(f"| Tool calls | {rec.tool_calls} |")
    print(f"| Total tokens | {rec.total_tokens} |")
    print(f"| Fields grounded | {len(ctx.citations)}/{len(GROUNDED_FIELDS)} |")
    print(f"| Budget capped | {ctx.budget_capped} |")


def main() -> None:
    cmd = os.getenv("UNDERWRITING_MCP_CMD")
    if not cmd:
        print("Set UNDERWRITING_MCP_CMD to #1's launch command.")
        sys.exit(1)
    tools = McpToolPort(cmd.split(), SystemClock())
    tools.connect()
    try:
        specs = tools.list_tools()
    finally:
        tools.close()
    measure_schema(specs)
    if os.getenv("LITELLM_BASE_URL") and os.getenv("LITELLM_API_KEY"):
        measure_run()
    else:
        print("\n(Set LITELLM_BASE_URL + LITELLM_API_KEY to also measure a live end-to-end run.)")


if __name__ == "__main__":
    main()
