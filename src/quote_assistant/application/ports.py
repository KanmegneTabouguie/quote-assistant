"""Ports: the interfaces the use-case depends on. Adapters implement these at the edge.

Keeping LangGraph, LiteLLM, the MCP client and Langfuse behind these ports is what lets the
offline eval drive the same loop with a scripted fake model and recorded tool results.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from quote_assistant.domain.models import QuoteContext, QuoteRequest


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any] | None = None


@dataclass(frozen=True)
class ToolResult:
    name: str
    ok: bool
    data: dict[str, object]
    source: str
    fetched_at: datetime
    error: str | None = None


@dataclass(frozen=True)
class ToolCall:
    tool: str
    args: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class PlannedAction:
    """The model's next move: call a tool, or finish. Exactly one is meaningful."""

    call: ToolCall | None = None
    done: bool = False


@dataclass(frozen=True)
class LlmUsage:
    tokens: int


class ToolPort(Protocol):
    def list_tools(self) -> list[ToolSpec]: ...

    def call(self, name: str, args: dict[str, object]) -> ToolResult: ...


class LlmPort(Protocol):
    def plan_next(
        self,
        request: QuoteRequest,
        context: QuoteContext,
        tools: list[ToolSpec],
    ) -> tuple[PlannedAction, LlmUsage]: ...


class TracePort(Protocol):
    def event(self, name: str, **attrs: object) -> None: ...


class ClockPort(Protocol):
    def now(self) -> datetime: ...
