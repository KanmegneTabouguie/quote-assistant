# AD-0003 — Consume #1 over the MCP protocol, not as a library

- **Status:** Accepted (2026-12-10) · implemented in `infrastructure/mcp_tools.py`
- **Relates to:** AD-0001 (orchestration), AD-0005 (untrusted-content boundary)

## Context

#2 needs #1's 8 tools. Two ways to get them: import #1 as a Python package, or connect to it as an
MCP client over its stdio transport.

## Decision

Connect as an **MCP client over stdio**. `McpToolPort` (the `ToolPort` adapter) spawns #1 as a
subprocess (`uv run underwriting-tools`), discovers its tools once, and calls them over the
protocol. The `mcp` SDK client is async and task-affine (anyio cancel scopes must open and close in
the same task), so the adapter runs the whole session in a single long-lived task on a private event
loop in a background thread, bridging to the synchronous `ToolPort`.

## Why

- **Protocol boundary = reuse + isolation.** #2 depends on #1's *contract*, not its code. #1 can
  evolve, be versioned, or be replaced by any MCP server with the same tools.
- **Same security posture as any client.** #2 gets exactly what the protocol exposes: deny-by-default
  authorization, screening off unless enabled, read-only. No privileged in-process access.
- **No shared dependency tree.** #1's libraries do not leak into #2's environment.
- **No key needed for stdio.** #1 is a local subprocess over stdin/stdout, not a network endpoint;
  identity is the local uid (`stdio:uid:...` in #1's audit), and #1's upstreams are free/no-auth. So
  there is no secret to manage on this edge (a security property, not a gap).

## Consequences

- (+) Clean seam; #2 is a real MCP client (the skill this project exists to learn).
- (+) #1 and #2 stay independently buildable and deployable.
- (-) An async-to-sync bridge is needed (one session task + a command queue); more care than a direct
  import, but isolated in one adapter.
- (-) Process spawn cost per run (acceptable; one spawn, many calls).

## Alternatives considered

1. **Import #1 as a library.** Simpler calls, but couples the two codebases and dependency trees,
   bypasses the authorization seam, and defeats the point of building an MCP client.
2. **HTTP/SSE MCP transport.** Would add a network endpoint (and then an API key). Unnecessary for a
   local tool server; stdio is simpler and keyless.
