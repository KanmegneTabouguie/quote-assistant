# Concept — MCP client & tool calling

**Where in the code:** `src/quote_assistant/infrastructure/mcp_tools.py` · ADR-0003.

## The idea
An **MCP server** (Project #1) exposes tools; an **MCP client** (this agent) connects to it and
calls them. Over the **stdio** transport, the client *launches the server as a subprocess* and
talks JSON-RPC over its stdin/stdout — there is no network endpoint, so **no API key** (identity is
the local OS user). Contrast with an HTTP/SSE MCP transport, which would need auth.

## What you have to know
- **Discovery:** `list_tools()` returns the server's tools, each with a name, description and an
  **`input_schema`** (JSON Schema). That schema is what lets the model produce valid arguments.
- **Calling:** `call_tool(name, args)` returns a result that is either data (`structured_content`)
  or an error (`is_error=True`, with the error code in the content text, e.g. `invalid_input`).
- **Async-to-sync bridge:** the `mcp` SDK is async and *task-affine* (anyio cancel scopes must be
  opened and closed in the **same** task). So the adapter runs the whole session in **one** task on
  a private event loop in a background thread, serving a command queue. Opening/closing the client
  in different tasks raises "cancel scope in a different task" — the bug we hit and fixed.

## Why it matters
Consuming #1 over the protocol (not importing its code) gives reuse, isolation, and the same
security posture any client gets (deny-by-default, screening off unless enabled). It is also the
skill the project exists to learn: writing a real MCP client.

## See also
Grounding ([grounding-and-deterministic-assembly](grounding-and-deterministic-assembly.md)) maps a
tool result to a cited field; the loop ([langgraph-and-the-agent-loop](langgraph-and-the-agent-loop.md))
decides which tool to call.
