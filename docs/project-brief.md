# Project Brief — 🛡️ Quote Assistant (first tool-calling agent)

- **BMAD role:** Analyst
- **Project:** #2 (Level 0 — Foundations) · **Type:** 🔵 single-agent
- **Date:** 2026-12-10 · **Status:** draft
- **Consumes:** Project #1 (`underwriting-data-tools` MCP server)

## Problem / why this exists
#1 built the **tools**. #2 is the **first agent that uses them**: a *quote assistant* that
turns a quote request into a grounded **quote context** — by calling the MCP tools, grounding
every field in a tool result, and returning a typed summary an underwriter can act on.

It's where we learn the core agent skills: **the agent loop, function/tool calling,
zero-shot vs few-shot, structured output** — on top of the tool layer.

## Bounded context
**Underwriting** (consumes the **Risk Data** context from #1). It *assembles and summarizes*
risk data; it does **not** price or decide.

## Ubiquitous language
| Term | Meaning |
|------|---------|
| **Quote request** | address + company + sum insured + currency to assess |
| **Quote context** | the grounded bundle of risk-data the agent assembles |
| **Risk assessment** | human/next-step judgement over the context (not done here) |
| **Sum insured** | amount at risk (normalized via FX) |
| **Premium** | the price — **not** computed here |

## Capability → event
`assemble_quote_context` → informs `QuoteContextAssembled` (consumed downstream).

## Scope
**In:** one **LangGraph** agent that connects to #1's MCP server as an **MCP client**, runs a
**tool-calling loop** over the 8 tools, and returns a typed **QuoteContext** (grounded, cited);
**zero-shot vs few-shot** comparison; **structured output**; **Langfuse** tracing; **token
measurement** (ties to the agent-ready plan P1/P6).

**Out:** no pricing / underwriting decision (human + downstream); no multi-agent orchestration
(that is #7); no writes; screening results are **alerts for human review** only; UI = a minimal
Streamlit demo.

## Consumes (platform)
#1 MCP server (8 tools) · **LiteLLM** gateway (Claude `tier-standard`/`tier-premium`) ·
shared-infra (**Langfuse** traces, Redis).

## Success criteria
Given a quote request, the agent **calls the right tools**, returns a **grounded, cited**
QuoteContext with **no hallucinated data** (every field traceable to a tool result), at a
**measured** token cost.

## Governance — the AI Act applies *here* (unlike #1)
This *is* an AI system assisting underwriting (an AI-Act high-risk domain), so obligations
attach **now**: **transparency** (disclose it's AI), **human oversight** (it assists, never
prices/decides), **traceability** (Langfuse), and **prompt-injection handling** — tool outputs
are untrusted content the agent ingests (real threat now, not just a seed). Screening stays
**alert-not-decision**.

## Risks & assumptions
- **Prompt injection** via tool outputs (adverse-media titles, free text) — real now → isolate untrusted content.
- **Tool-selection errors** / over-calling → few-shot tool selection + token budget.
- **Cost/latency** → model routing via LiteLLM (cheap model first), caching, token measurement.

## Next (BMAD)
PRD (FRs, NFRs, AI-Act tier, eval criteria, FinOps budget) → Architecture (LangGraph graph +
MCP client + LiteLLM + structured output; hexagonal) → sharded stories. Likely its own repo
`quote-assistant` when ready.
