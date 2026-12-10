# FinOps — token cost of a quote

Measured with `tiktoken` `o200k_base` (a GPT-4o/4.1 proxy; Claude differs by a few percent).
Reproduce: `uv run python bench/measure_tokens.py` (schema payload needs #1; the end-to-end run also
needs `LITELLM_BASE_URL` + `LITELLM_API_KEY`). End-to-end figures vary slightly per run because tool
selection is model-driven.

## 1. The per-turn tool payload (what we optimized)

The function-calling `tools=` payload is re-sent on **every** turn. That was the main cost driver.
Two levers (ADR AD-0004 sibling change): **trim** #1's verbose schemas, and **offer only the tools
for still-missing fields** so the payload shrinks as the context fills.

| Payload (5 core tools) | Tokens |
|------------------------|-------:|
| Full (raw #1 schemas) | 778 |
| Trimmed schemas | 486 |

**Trim-only: −38%** (same tools; descriptions, patterns, min/max and `$defs` dropped, names/types/
required kept so the model still produces valid args).

Shrink as fields get grounded (trimmed + relevant-only):

| Grounded fields | Tools offered | Payload tokens |
|----------------:|--------------:|---------------:|
| 0 | 5 | 486 |
| 1 | 4 | 386 |
| 2 | 3 | 320 |
| 3 | 2 | 256 |
| 4 | 1 | 162 |
| 5 | 0 | 43 |

So the schema cost per turn falls from 486 to 43 over a run, instead of a flat 778.

## 2. End-to-end cost of one quote

A full quote (address + company + LEI + peril + FX, all grounded and cited):

| Metric | Value |
|--------|------:|
| LLM calls (steps) | 6 |
| Tool calls | 5 |
| **Total tokens** | **7 518** |
| Fields grounded | 5/5 |
| Budget capped | no |

On `tier-standard` (a gpt-4o-mini-class model behind the gateway) that is roughly **0.1-0.2 cent per
quote** (order of magnitude; exact pricing is gateway config). The per-request **token cap**
(AD-0007) plus the gateway's **per-key budget** (AD-0006) bound the worst case.

## 3. Before vs after the optimization (honest)

Same request, same 16k per-request cap, observed live:

| | Tokens used | Fields grounded | Capped? |
|---|------------:|----------------:|---------|
| Before (full schemas, all tools every turn) | 16 000 (hit the cap) | 2/5 | yes |
| After (trimmed + relevant-only) | 7 518 | 5/5 | no |

The optimization did two things at once: it **more than halved** the cost *and* let the agent finish
all fields **within** the budget instead of stalling at 2/5. The guarantee did not change: every
field is still assembled by deterministic code with a citation (AD-0002).
