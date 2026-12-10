"""Tracing adapters (TracePort): a no-op by default, Langfuse when enabled.

Langfuse is an optional dependency; the import is guarded so the package works without it.
"""

from __future__ import annotations

from typing import Any


class NoopTrace:
    def event(self, name: str, **attrs: object) -> None:
        return None


class LangfuseTrace:
    def __init__(self, client: Any) -> None:
        self._client = client

    def event(self, name: str, **attrs: object) -> None:
        try:
            self._client.event(name=name, metadata=dict(attrs))
        except Exception:
            return None


def build_tracer(enabled: bool) -> NoopTrace | LangfuseTrace:
    if not enabled:
        return NoopTrace()
    try:
        import langfuse

        return LangfuseTrace(langfuse.Langfuse())
    except Exception:
        return NoopTrace()
