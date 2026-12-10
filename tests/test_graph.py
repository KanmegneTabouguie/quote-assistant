from __future__ import annotations

from quote_assistant.application.assemble import AssembleQuoteContext
from quote_assistant.application.ports import PlannedAction, ToolCall, ToolResult
from quote_assistant.domain.models import QuoteRequest
from quote_assistant.infrastructure.graph import LangGraphOrchestrator
from tests.fakes import FakeToolPort, FixedClock, NullTrace, ScriptedLlm, tool_result

REQUEST = QuoteRequest(sum_insured=1_000_000, currency="USD", address="10 rue de Rivoli", company_or_siren="552100554")


def _results() -> dict[str, ToolResult]:
    return {
        "geocode_address": tool_result("geocode_address", {"label": "Paris", "insee": "75101"}, source="BAN"),
        "lookup_company": tool_result("lookup_company", {"name": "ACME SA", "siren": "552100554"}, source="RE"),
    }


def test_graph_matches_plain_loop() -> None:
    actions = [
        PlannedAction(call=ToolCall(tool="geocode_address")),
        PlannedAction(call=ToolCall(tool="lookup_company")),
        PlannedAction(done=True),
    ]
    plain_agent = AssembleQuoteContext(ScriptedLlm(list(actions)), FakeToolPort(_results()), FixedClock(), NullTrace())
    graph_agent = LangGraphOrchestrator(ScriptedLlm(list(actions)), FakeToolPort(_results()), FixedClock(), NullTrace())
    plain = plain_agent.run(REQUEST)
    graphed = graph_agent.run(REQUEST)

    assert graphed.location == plain.location
    assert graphed.company == plain.company
    assert graphed.citations.keys() == plain.citations.keys()
    assert graphed.unresolved == plain.unresolved


def test_graph_budget_cap_returns_partial() -> None:
    llm = ScriptedLlm([PlannedAction(call=ToolCall(tool="geocode_address"))] * 10, tokens_per_step=100)
    tools = FakeToolPort({"geocode_address": tool_result("geocode_address", {"label": "x"})})
    ctx = LangGraphOrchestrator(llm, tools, FixedClock(), NullTrace(), token_cap=150).run(REQUEST)

    assert ctx.budget_capped is True
    assert len(tools.calls) <= 1
