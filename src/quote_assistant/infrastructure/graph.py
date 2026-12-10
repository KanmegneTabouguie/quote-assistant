"""LangGraph orchestrator (infrastructure adapter) for the tool-calling loop.

This wires the SAME application/domain step logic (plan via LlmPort, call via ToolPort, observe
via domain code) into a LangGraph ``StateGraph``. The grounding and assembly stay deterministic and
framework-free (see ``application``), so the offline eval can drive the loop without LangGraph; this
adapter is the runtime orchestration only (ADR AD1).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from quote_assistant.application.observe import observe
from quote_assistant.application.ports import (
    ClockPort,
    LlmPort,
    PlannedAction,
    ToolPort,
    ToolSpec,
    TracePort,
)
from quote_assistant.application.screening import run_screening
from quote_assistant.domain.grounding import QuoteContextBuilder
from quote_assistant.domain.models import QuoteContext, QuoteRequest


class GraphState(TypedDict):
    request: QuoteRequest
    specs: list[ToolSpec]
    tokens: int
    builder: QuoteContextBuilder
    action: PlannedAction | None


@dataclass
class LangGraphOrchestrator:
    llm: LlmPort
    tools: ToolPort
    clock: ClockPort
    trace: TracePort
    token_cap: int = 20_000
    recursion_limit: int = 50

    def _plan(self, state: GraphState) -> dict[str, Any]:
        builder = state["builder"]
        action, usage = self.llm.plan_next(state["request"], builder.build(), state["specs"])
        tokens = state["tokens"] + usage.tokens
        if tokens > self.token_cap:
            builder.cap_budget()
            self.trace.event("plan", tokens=tokens, done=True, budget_capped=True)
            return {"tokens": tokens, "action": PlannedAction(done=True)}
        self.trace.event("plan", tokens=tokens, done=action.done)
        return {"tokens": tokens, "action": action}

    def _route(self, state: GraphState) -> str:
        action = state["action"]
        if action is None or action.done or action.call is None:
            return "end"
        return "call"

    def _call_tool(self, state: GraphState) -> dict[str, Any]:
        action = state["action"]
        assert action is not None and action.call is not None  # guaranteed by _route
        result = self.tools.call(action.call.tool, action.call.args)
        self.trace.event("tool", tool=result.name, ok=result.ok, source=result.source, error=result.error)
        observe(state["builder"], result)
        return {}

    def _compile(self) -> Any:
        graph = StateGraph(GraphState)
        graph.add_node("plan", self._plan)
        graph.add_node("call_tool", self._call_tool)
        graph.set_entry_point("plan")
        graph.add_conditional_edges("plan", self._route, {"call": "call_tool", "end": END})
        graph.add_edge("call_tool", "plan")
        return graph.compile()

    def run(self, request: QuoteRequest) -> QuoteContext:
        builder = QuoteContextBuilder()
        identity = getattr(self.llm, "prompt_identity", None)
        if callable(identity):
            self.trace.event("prompt", **identity())
        state: GraphState = {
            "request": request,
            "specs": self.tools.list_tools(),
            "tokens": 0,
            "builder": builder,
            "action": None,
        }
        self._compile().invoke(state, config={"recursion_limit": self.recursion_limit})
        # Deterministic screening stage (always runs, alert-not-decision).
        run_screening(builder, self.tools, request, {s.name for s in self.tools.list_tools()})
        return builder.build()
