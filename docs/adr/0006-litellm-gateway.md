# AD-0006 — LiteLLM gateway (EU) for model access

- **Status:** Accepted (2026-12-10) · implemented in `infrastructure/litellm_llm.py`
- **Relates to:** AD-0004 (forced schema), FinOps (PRD §9), governance (§8)

## Context

#2 needs an LLM. It can call a provider SDK directly (OpenAI/Anthropic/Azure) or go through the
shared `LiteLLM` gateway that fronts those providers.

## Decision

Reach the model **through the shared LiteLLM gateway**. `LiteLLMLlm` calls the gateway as an
OpenAI-compatible endpoint (`model="openai/<tier>"`, `api_base`, bearer key). No provider keys live
in this repo; the gateway holds them and the per-key budget.

**Default tier = `tier-premium` (anthropic/sonnet).** This is an **operational** choice (available
Anthropic credit), **validated on the domain benchmark** (`evals/`): Sonnet meets every hard metric
(value-correctness, required-fields, honesty, consistency, tool-call success all 100%). It is *not*
a leaderboard claim. `tier-standard` (azure/gpt-4o-mini) also passes the benchmark at a lower cost
(~6.3k vs ~6.5k tokens/quote, faster) and is the **cheaper fallback** if cost becomes the constraint
(switch via `LITELLM_MODEL_TIER`). Both decisions are reproducible with `python -m evals.online_eval`.

## Why

- **Routing + aliases.** `tier-standard` / `tier-premium` map to concrete models at the gateway;
  #2 escalates by alias, not by hard-coding a provider model.
- **FinOps.** The gateway enforces a **per-key budget**, complementing #2's in-loop token cap
  (AD-0007). Two independent guards against runaway cost.
- **EU + governance.** Traffic goes through an EU gateway; data-minimization still applies in the
  prompt (AD-0005). No secrets in the repo.
- **Multi-model without code change.** Any provider the gateway supports is reachable by alias.

## Consequences

- (+) One integration point for routing, budget, keys and observability; cheap-first by default.
- (+) Provider-agnostic; swapping the backing model is a gateway config change.
- (-) A dependency on the gateway being reachable (a network endpoint, hence it *does* need a key,
  unlike the stdio MCP server in AD-0003).

## Alternatives considered

1. **Direct provider SDK.** Puts provider keys in the app, hard-codes a provider, and loses the
   shared budget/routing; rejected.
2. **A local model.** Out of scope for #2; the gateway can add one later without touching #2.
