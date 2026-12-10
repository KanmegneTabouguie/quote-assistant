"""The AssembleQuoteContext use-case: the bounded tool-calling loop.

Only tool *selection* (Plan) is model-driven; grounding, assembly and termination are
deterministic. A hard token cap guarantees a bounded, cost-safe exit.
"""

from __future__ import annotations

from dataclasses import dataclass

from quote_assistant.application.observe import observe
from quote_assistant.application.ports import ClockPort, LlmPort, ToolPort, TracePort
from quote_assistant.application.screening import run_screening
from quote_assistant.domain.grounding import QuoteContextBuilder
from quote_assistant.domain.models import QuoteContext, QuoteRequest


@dataclass
class AssembleQuoteContext:
    llm: LlmPort
    tools: ToolPort
    clock: ClockPort
    trace: TracePort
    token_cap: int = 20_000
    max_steps: int = 16

    def run(self, request: QuoteRequest) -> QuoteContext:
        builder = QuoteContextBuilder()
        specs = self.tools.list_tools()
        tokens = 0

        identity = getattr(self.llm, "prompt_identity", None)
        if callable(identity):
            self.trace.event("prompt", **identity())

        for _ in range(self.max_steps):
            action, usage = self.llm.plan_next(request, builder.build(), specs)
            tokens += usage.tokens
            self.trace.event("plan", tokens=tokens, done=action.done)

            if tokens > self.token_cap:
                builder.cap_budget()
                break
            if action.done or action.call is None:
                break

            result = self.tools.call(action.call.tool, action.call.args)
            self.trace.event("tool", tool=result.name, ok=result.ok, source=result.source, error=result.error)
            observe(builder, result)

        # Deterministic screening stage (always runs, alert-not-decision).
        run_screening(builder, self.tools, request, {s.name for s in specs})
        self.trace.event("screening", done=True)
        return builder.build()
