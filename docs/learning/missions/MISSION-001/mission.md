# MISSION-001 — Build the tool-calling agent MVP

- **Mode:** Autonome · **Deliverables:** [tutorial](tutorial.md) · [exercises](exercises.md) · decisions → [ADRs](../../../adr/)
- **Concepts:** [MCP client](../../concepts/mcp-client-and-tool-calling.md) · [agent loop](../../concepts/langgraph-and-the-agent-loop.md) · [grounding](../../concepts/grounding-and-deterministic-assembly.md) · [injection boundary](../../concepts/prompt-injection-and-untrusted-content.md) · [LiteLLM/FinOps](../../concepts/litellm-gateway-and-finops.md)

## Objective
Build the first tool-calling agent: given a quote request, call #1's MCP tools, assemble a
**grounded, cited** QuoteContext, and summarize it. No pricing, no decision, read-only.

## Acceptance criteria — all met
- [x] Hexagonal layout (domain/application/infrastructure); `ruff` + `mypy --strict` + `pytest` green.
- [x] MCP stdio client (`ToolPort`) spawns #1, discovers the 8 tools, calls them (async-to-sync bridge).
- [x] Tool-calling loop (plain `AssembleQuoteContext` + a LangGraph adapter proven equivalent).
- [x] Deterministic grounding: every field cited; ungrounded → `unresolved[]`; summary via template.
- [x] LiteLLM adapter (forced tool-call, EU gateway) + per-request **token budget guard**.
- [x] Screening as **alerts for a human** (deterministic stage), never a decision.
- [x] Untrusted-content boundary (tool text never enters instructions) + test.
- [x] Langfuse tracing (one trace/request) + minimal Streamlit demo.
- [x] **Live-verified end-to-end**: grounded Carrefour SIREN/LEI + geocoded address + FX, via the real gateway.

## Scope decisions (see ADRs)
AD-0001 LangGraph (+ plain loop kept) · AD-0002 code-assembled grounding · AD-0003 MCP over the
protocol · AD-0004 forced schema for tool decisions only · AD-0005 untrusted-content boundary ·
AD-0006 LiteLLM gateway · AD-0007 budget guard.

## Evidence of knowledge transfer
Concepts above; reproduction in [tutorial.md](tutorial.md); self-test in [exercises.md](exercises.md).

## Status
Technically complete (tests green, CI green, live run grounds real data). Learning complete when the
Beginner exercise is reproduced from scratch → update [progress](../../progress.md).
