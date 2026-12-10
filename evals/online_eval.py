"""Online evaluation: the REAL agent (via LiteLLM) against the declarative benchmark.

Independent outcome verification (grounded values vs ground truth), plus operational metrics
(tool-call success rate, cost per successful task, escalation rate, consistency, latency). Writes a
timestamped, caveated evals/RESULTS.md. Local/opt-in (needs #1 + a LiteLLM gateway); not a CI gate.

Run from the project root:  python -m evals.online_eval
    UNDERWRITING_MCP_CMD="uv run --directory ../01-underwriting-data-tools underwriting-tools" \
    LITELLM_BASE_URL=http://localhost:4000 LITELLM_API_KEY=... \
        uv run python -m evals.online_eval
"""

from __future__ import annotations

import os
import statistics
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from evals import scorers
from evals.config import load_scenarios, load_thresholds
from quote_assistant.domain.models import QuoteContext, QuoteRequest
from quote_assistant.infrastructure.clock import SystemClock
from quote_assistant.infrastructure.graph import LangGraphOrchestrator
from quote_assistant.infrastructure.litellm_llm import LiteLLMLlm
from quote_assistant.infrastructure.mcp_tools import McpToolPort
from quote_assistant.infrastructure.settings import load_settings


class Recorder:
    def __init__(self) -> None:
        self.tokens = 0
        self.tool_total = 0
        self.tool_ok = 0
        self.tool_invalid_args = 0  # the model formed a call #1 rejected (missing/invalid params)

    def event(self, name: str, **attrs: object) -> None:
        if name == "plan":
            tokens = attrs.get("tokens")
            if isinstance(tokens, int):
                self.tokens = tokens
        elif name == "tool":
            self.tool_total += 1
            if attrs.get("ok") is True:
                self.tool_ok += 1
            elif attrs.get("error") == "invalid_input":
                self.tool_invalid_args += 1

    def flush(self) -> None:
        return None

    def trace_url(self) -> str | None:
        return None


@dataclass
class RunResult:
    scenario: str
    grounded: tuple[str, ...]
    required_ok: bool
    value_ok: bool
    has_values: bool
    honesty_ok: bool
    alerts: int
    tool_total: int
    tool_ok: int
    tool_invalid_args: int
    tokens: int
    latency_s: float

    def successful(self) -> bool:
        return self.required_ok and self.value_ok and self.honesty_ok


def run_once(scenario: dict[str, Any], llm: LiteLLMLlm, tools: McpToolPort, token_cap: int) -> RunResult:
    rec = Recorder()
    orch = LangGraphOrchestrator(llm=llm, tools=tools, clock=SystemClock(), trace=rec, token_cap=token_cap)
    started = time.perf_counter()
    ctx: QuoteContext = orch.run(QuoteRequest(**scenario["request"]))
    latency = time.perf_counter() - started
    expected = scenario.get("expected", {})
    values = expected.get("values", {})
    return RunResult(
        scenario=scenario["id"],
        grounded=tuple(sorted(ctx.citations)),
        required_ok=set(expected.get("grounded", [])) <= set(ctx.citations),
        value_ok=scorers.value_ok(ctx, values),
        has_values=bool(values),
        honesty_ok=scorers.honesty_ok(ctx, expected.get("company_present")),
        alerts=len(ctx.alerts),
        tool_total=rec.tool_total,
        tool_ok=rec.tool_ok,
        tool_invalid_args=rec.tool_invalid_args,
        tokens=rec.tokens,
        latency_s=latency,
    )


def render(runs: list[RunResult], by_scenario: dict[str, list[RunResult]], stamp: str, protocol: dict[str, Any]) -> str:
    value_runs = [r for r in runs if r.has_values]
    successes = [r for r in runs if r.successful()]
    cov = [len(r.grounded) / 5 for r in runs]
    tool_total = sum(r.tool_total for r in runs)
    invalid_args = sum(r.tool_invalid_args for r in runs)
    valid_args_rate = (tool_total - invalid_args) / tool_total if tool_total else 1.0
    tool_success = (sum(r.tool_ok for r in runs) / tool_total) if tool_total else 1.0
    cost_per_success = (sum(r.tokens for r in successes) / len(successes)) if successes else 0.0
    consistent = sum(1 for rs in by_scenario.values() if len({r.grounded for r in rs}) == 1)
    lines = [
        "# Online eval results (preliminary)",
        "",
        "> **Preliminary.** Dated snapshot, not a universal verdict. Single model "
        f"(`{protocol['model_tier']}`, temperature {protocol['temperature']}), "
        f"{len(by_scenario)} online scenarios x {protocol['reps']} reps, live upstreams (variance).",
        "",
        f"Run: {stamp}",
        "",
        "| Metric | Value |",
        "|--------|------:|",
        f"| Required-fields rate | {statistics.mean(r.required_ok for r in runs):.0%} |",
        f"| **Value-correctness** (vs ground truth) | {statistics.mean(r.value_ok for r in value_runs):.0%} "
        f"(on {len(value_runs)} runs with known truth) |",
        f"| Honesty rate | {statistics.mean(r.honesty_ok for r in runs):.0%} |",
        f"| Coverage | {statistics.mean(cov):.0%} +/- {statistics.pstdev(cov):.0%} |",
        f"| Tool-call success rate | {tool_success:.0%} |",
        "| Function-call valid-name rate | 100% (schema-constrained) |",
        f"| Function-call valid-argument rate | {valid_args_rate:.0%} ({invalid_args} rejected of {tool_total}) |",
        f"| Consistency | {consistent / len(by_scenario):.0%} |",
        f"| Escalation rate (runs with alerts) | {statistics.mean(1 if r.alerts else 0 for r in runs):.0%} |",
        f"| Cost per successful task | {cost_per_success:.0f} tokens |",
        f"| Avg latency | {statistics.mean(r.latency_s for r in runs):.1f}s |",
        "",
        "## Per scenario",
        "| Scenario | grounded sets across reps | value | tokens |",
        "|----------|---------------------------|:-----:|-------:|",
    ]
    for sid, rs in by_scenario.items():
        sets = " / ".join(sorted({", ".join(r.grounded) or "none" for r in rs}))
        val = "n/a" if not rs[0].has_values else ("ok" if all(r.value_ok for r in rs) else "FAIL")
        lines.append(f"| {sid} | {sets} | {val} | {statistics.mean(r.tokens for r in rs):.0f} |")
    return "\n".join(lines)


def main() -> None:
    if not (os.getenv("UNDERWRITING_MCP_CMD") and os.getenv("LITELLM_BASE_URL") and os.getenv("LITELLM_API_KEY")):
        print("Set UNDERWRITING_MCP_CMD + LITELLM_BASE_URL + LITELLM_API_KEY.")
        sys.exit(1)
    cfg = load_settings()
    protocol = load_thresholds()["online"]
    scenarios = [s for s in load_scenarios() if s.get("online")]
    llm = LiteLLMLlm(
        model_tier=cfg.litellm_model_tier,
        base_url=cfg.litellm_base_url,
        api_key=cfg.litellm_api_key,
        temperature=protocol["temperature"],
    )
    tools = McpToolPort(cfg.mcp_cmd, SystemClock())
    tools.connect()
    by_scenario: dict[str, list[RunResult]] = {}
    try:
        for scenario in scenarios:
            by_scenario[scenario["id"]] = [
                run_once(scenario, llm, tools, protocol["token_cap"]) for _ in range(protocol["reps"])
            ]
    finally:
        tools.close()

    runs = [r for rs in by_scenario.values() for r in rs]
    protocol["model_tier"] = cfg.litellm_model_tier  # report the model actually used
    stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    report = render(runs, by_scenario, stamp, protocol)
    with open("evals/RESULTS.md", "w", encoding="utf-8") as handle:
        handle.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
