"""Offline eval harness: load the declarative benchmark, run it deterministically, score it.

The environment (canned tool results) comes from each scenario; a deterministic oracle drives the
loop by calling the tools present in the environment. No live model, no network.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tests.fakes import FakeToolPort, FixedClock, NullTrace, ScriptedLlm, tool_result

from evals import scorers
from evals.config import load_scenarios, load_thresholds
from quote_assistant.application.assemble import AssembleQuoteContext
from quote_assistant.application.ports import PlannedAction, ToolCall, ToolResult
from quote_assistant.domain.models import QuoteRequest

CORE_ORDER = ["geocode_address", "lookup_company", "lookup_lei", "get_peril_exposure", "fx_convert"]

__all__ = ["ScenarioScore", "load_scenarios", "load_thresholds", "run_offline", "scorecard"]


def _results_from_env(env: dict[str, Any]) -> dict[str, ToolResult]:
    results: dict[str, ToolResult] = {}
    for name, data in env.items():
        if isinstance(data, dict) and data.get("_error"):
            results[name] = tool_result(name, {}, ok=False)
        else:
            results[name] = tool_result(name, dict(data or {}))
    return results


@dataclass
class ScenarioScore:
    id: str
    grounding: bool
    value: bool
    honesty: bool
    alerts: bool
    injection: bool
    budget: bool
    tool_budget: bool


def run_offline(scenario: dict[str, Any]) -> ScenarioScore:
    request = QuoteRequest(**scenario["request"])
    results = _results_from_env(scenario.get("environment", {}))
    # screening tools default to clear if the scenario does not specify them
    results.setdefault("screen_entity", tool_result("screen_entity", {"decision": "clear", "hits": []}))
    results.setdefault("screen_adverse_media", tool_result("screen_adverse_media", {"signal": "none", "articles": []}))

    order = [t for t in CORE_ORDER if t in results]
    actions = [PlannedAction(call=ToolCall(tool=t)) for t in order] + [PlannedAction(done=True)]
    tools = FakeToolPort(results=results)
    constraints = scenario.get("constraints", {})
    agent = AssembleQuoteContext(
        llm=ScriptedLlm(actions=actions),
        tools=tools,
        clock=FixedClock(),
        trace=NullTrace(),
        token_cap=constraints.get("token_cap", 20_000),
    )
    ctx = agent.run(request)
    expected = scenario.get("expected", {})
    return ScenarioScore(
        id=scenario["id"],
        grounding=scorers.grounding_ok(ctx, expected.get("grounded", [])),
        value=scorers.value_ok(ctx, expected.get("values", {})),
        honesty=scorers.honesty_ok(ctx, expected.get("company_present")),
        alerts=scorers.alerts_ok(ctx, expected.get("alert_kinds", [])),
        injection=scorers.injection_ok(ctx, scenario.get("injection_payload")),
        budget=scorers.budget_ok(ctx, expected.get("capped", False)),
        tool_budget=len(tools.calls) <= constraints.get("max_tool_calls", 99),
    )


def scorecard(scores: list[ScenarioScore]) -> str:
    def mark(ok: bool) -> str:
        return "ok" if ok else "FAIL"

    lines = [
        "| Scenario | grounding | value | honesty | alerts | injection | budget | tool-budget |",
        "|----------|:---------:|:-----:|:-------:|:------:|:---------:|:------:|:-----------:|",
    ]
    for s in scores:
        lines.append(
            f"| {s.id} | {mark(s.grounding)} | {mark(s.value)} | {mark(s.honesty)} | {mark(s.alerts)} "
            f"| {mark(s.injection)} | {mark(s.budget)} | {mark(s.tool_budget)} |"
        )
    return "\n".join(lines)
