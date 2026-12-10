"""MCP stdio client adapter (ToolPort): consume #1 over the protocol (AD-0003).

The ``mcp`` SDK client is async and task-affine (anyio cancel scopes must be entered and exited in
the same task). This adapter therefore runs the whole session in a single long-lived task on a
private event loop in a background thread: one task opens the client, serves a command queue, and
closes it. Synchronous ``call`` enqueues a request and waits on a future.

The pure result mapping (``to_tool_result``) is unit-tested offline; the live connection is covered
by the opt-in online suite.
"""

from __future__ import annotations

import asyncio
import threading
from datetime import datetime
from typing import Any

from quote_assistant.application.ports import ClockPort, ToolResult, ToolSpec

_SHUTDOWN = object()


def _parse_dt(value: object, default: datetime) -> datetime:
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return default
    return default


def to_tool_result(
    name: str,
    structured: dict[str, object] | None,
    is_error: bool,
    now: datetime,
    error: str | None = None,
) -> ToolResult:
    data = structured or {}
    source = data.get("source")
    return ToolResult(
        name=name,
        ok=not is_error,
        data=data,
        source=source if isinstance(source, str) else name,
        fetched_at=_parse_dt(data.get("fetched_at"), now),
        error=error,
    )


def _error_code(result: Any) -> str | None:
    # #1 returns its error code as the result content text (e.g. "invalid_input", "not_found").
    for block in getattr(result, "content", None) or []:
        text = getattr(block, "text", None)
        if isinstance(text, str) and text:
            return text
    return None


class McpToolPort:
    def __init__(self, cmd: list[str], clock: ClockPort) -> None:
        self._cmd = cmd
        self._clock = clock
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._queue: Any = None
        self._ready: Any = None
        self._runner: Any = None
        self._specs: list[ToolSpec] = []

    async def _session(self) -> None:
        from mcp import Client, StdioServerParameters

        server = StdioServerParameters(command=self._cmd[0], args=list(self._cmd[1:]))
        async with Client(server) as client:
            listed = await client.list_tools()
            self._specs = [
                ToolSpec(
                    name=t.name,
                    description=t.description or t.name,
                    parameters=getattr(t, "input_schema", None) or getattr(t, "inputSchema", None),
                )
                for t in listed.tools
            ]
            self._ready.set()
            while True:
                name, args, fut = await self._queue.get()
                if name is _SHUTDOWN:
                    break
                try:
                    result = await client.call_tool(name, args)
                    structured = getattr(result, "structured_content", None)
                    is_error = bool(getattr(result, "is_error", False))
                    error = _error_code(result) if is_error else None
                    fut.set_result(to_tool_result(name, structured, is_error, self._clock.now(), error=error))
                except Exception as exc:  # surface tool/transport errors to the caller
                    fut.set_exception(exc)

    def connect(self) -> McpToolPort:
        self._thread.start()

        async def _start() -> None:
            self._queue = asyncio.Queue()
            self._ready = asyncio.Event()
            self._runner = asyncio.create_task(self._session())
            await self._ready.wait()

        asyncio.run_coroutine_threadsafe(_start(), self._loop).result(timeout=30)
        return self

    def list_tools(self) -> list[ToolSpec]:
        return self._specs

    def call(self, name: str, args: dict[str, object]) -> ToolResult:
        async def _submit_and_wait() -> ToolResult:
            fut: Any = self._loop.create_future()
            await self._queue.put((name, args, fut))
            result: ToolResult = await fut
            return result

        out: ToolResult = asyncio.run_coroutine_threadsafe(_submit_and_wait(), self._loop).result(timeout=60)
        return out

    def close(self) -> None:
        async def _shutdown() -> None:
            await self._queue.put((_SHUTDOWN, None, None))
            await self._runner

        try:
            asyncio.run_coroutine_threadsafe(_shutdown(), self._loop).result(timeout=15)
        finally:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=5)
