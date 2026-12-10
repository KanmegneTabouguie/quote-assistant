"""Tracing adapters (TracePort): a no-op by default, Langfuse when enabled.

Langfuse is an optional dependency and the client reads LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY /
LANGFUSE_HOST from the environment. One trace per request; events are attached to that trace id.
The import is guarded so the package works without langfuse installed.
"""

from __future__ import annotations

from typing import Any


class NoopTrace:
    def event(self, name: str, **attrs: object) -> None:
        return None

    def flush(self) -> None:
        return None

    def trace_url(self) -> str | None:
        return None


class LangfuseTrace:
    def __init__(self, client: Any, trace_id: str) -> None:
        self._client = client
        self._trace_id = trace_id

    def event(self, name: str, **attrs: object) -> None:
        try:
            self._client.create_event(
                trace_context={"trace_id": self._trace_id},
                name=name,
                metadata=dict(attrs),
            )
        except Exception:
            return None

    def flush(self) -> None:
        try:
            self._client.flush()
        except Exception:
            return None

    def trace_url(self) -> str | None:
        try:
            url: str | None = self._client.get_trace_url(trace_id=self._trace_id)
            return url
        except Exception:
            return None


def build_tracer(enabled: bool) -> NoopTrace | LangfuseTrace:
    if not enabled:
        return NoopTrace()
    try:
        from langfuse import Langfuse

        client = Langfuse()  # reads keys + host from the environment
        return LangfuseTrace(client, client.create_trace_id())
    except Exception:
        return NoopTrace()
