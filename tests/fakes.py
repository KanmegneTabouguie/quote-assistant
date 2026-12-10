"""Offline test doubles: a fixed clock, a null tracer, a canned ToolPort, a scripted LlmPort.

These let the real assembly loop run with no live model and no network.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from quote_assistant.application.ports import (
    LlmUsage,
    PlannedAction,
    ToolCall,
    ToolResult,
    ToolSpec,
)
from quote_assistant.domain.models import QuoteContext, QuoteRequest

FIXED_NOW = datetime(2026, 11, 29, 12, 0, 0)


class FixedClock:
    def now(self) -> datetime:
        return FIXED_NOW


class NullTrace:
    def event(self, name: str, **attrs: object) -> None:
        return None


@dataclass
class RecordingTrace:
    events: list[str] = field(default_factory=list)

    def event(self, name: str, **attrs: object) -> None:
        self.events.append(name)


@dataclass
class FakeToolPort:
    results: dict[str, ToolResult]
    calls: list[ToolCall] = field(default_factory=list)

    def list_tools(self) -> list[ToolSpec]:
        return [ToolSpec(name=n, description=n) for n in self.results]

    def call(self, name: str, args: dict[str, object]) -> ToolResult:
        self.calls.append(ToolCall(tool=name, args=args))
        return self.results[name]


@dataclass
class ScriptedLlm:
    """Plays a fixed list of actions, then reports done. Charges a flat token cost per step."""

    actions: list[PlannedAction]
    tokens_per_step: int = 100
    _index: int = 0

    def plan_next(
        self,
        request: QuoteRequest,
        context: QuoteContext,
        tools: list[ToolSpec],
    ) -> tuple[PlannedAction, LlmUsage]:
        if self._index < len(self.actions):
            action = self.actions[self._index]
            self._index += 1
        else:
            action = PlannedAction(done=True)
        return action, LlmUsage(tokens=self.tokens_per_step)


def tool_result(name: str, data: dict[str, object], *, ok: bool = True, source: str = "upstream") -> ToolResult:
    return ToolResult(name=name, ok=ok, data=data, source=source, fetched_at=FIXED_NOW)
