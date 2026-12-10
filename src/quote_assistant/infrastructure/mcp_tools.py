"""MCP stdio client adapter (ToolPort): consume #1 over the protocol (AD-0003).

The ``mcp`` SDK client is async; this adapter bridges it to the synchronous ToolPort by running a
private event loop in a background thread. The live connection (spawning #1) is exercised by the
opt-in online suite; the pure result mapping (``to_tool_result``) is unit-tested offline.
"""

from __future__ import annotations

import asyncio
import threading
from datetime import datetime
from typing import Any

from quote_assistant.application.ports import ClockPort, ToolResult, ToolSpec


def _parse_dt(value: object, default: datetime) -> datetime:
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return default
    return default


def to_tool_result(name: str, structured: dict[str, object] | None, is_error: bool, now: datetime) -> ToolResult:
    data = structured or {}
    source = data.get("source")
    return ToolResult(
        name=name,
        ok=not is_error,
        data=data,
        source=source if isinstance(source, str) else name,
        fetched_at=_parse_dt(data.get("fetched_at"), now),
    )


class McpToolPort:
    def __init__(self, cmd: list[str], clock: ClockPort) -> None:
        self._cmd = cmd
        self._clock = clock
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._client: Any = None
        self._cm: Any = None
        self._specs: list[ToolSpec] = []

    def _submit(self, coro: Any) -> Any:
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result()

    def connect(self) -> McpToolPort:
        self._thread.start()

        async def _open() -> list[ToolSpec]:
            from mcp import Client, StdioServerParameters

            server = StdioServerParameters(command=self._cmd[0], args=list(self._cmd[1:]))
            self._cm = Client(server)
            self._client = await self._cm.__aenter__()
            listed = await self._client.list_tools()
            return [ToolSpec(name=t.name, description=t.description or t.name) for t in listed.tools]

        self._specs = self._submit(_open())
        return self

    def list_tools(self) -> list[ToolSpec]:
        return self._specs

    def call(self, name: str, args: dict[str, object]) -> ToolResult:
        async def _call() -> ToolResult:
            result = await self._client.call_tool(name, args)
            structured = getattr(result, "structured_content", None)
            is_error = bool(getattr(result, "is_error", False))
            return to_tool_result(name, structured, is_error, self._clock.now())

        result: ToolResult = self._submit(_call())
        return result

    def close(self) -> None:
        async def _close() -> None:
            if self._cm is not None:
                await self._cm.__aexit__(None, None, None)

        try:
            self._submit(_close())
        finally:
            self._loop.call_soon_threadsafe(self._loop.stop)
