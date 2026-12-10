# Concept — LiteLLM gateway & FinOps

**Where in the code:** `infrastructure/litellm_llm.py`, `application/assemble.py` (budget guard) · ADR-0006, AD-0007, AD-0010.

## The gateway
The agent never calls a provider directly. It calls the shared **LiteLLM gateway** (OpenAI-compatible)
with a tier **alias**: `tier-standard` = azure/gpt-4o-mini, `tier-premium` = anthropic/sonnet. No
provider keys live in the repo; the gateway holds them and a **per-key budget**. Routing by alias
means switching models is a config change (`LITELLM_MODEL_TIER`), not a code change.

## FinOps controls (two independent guards)
1. **Per-request token cap** in the loop (`BudgetGuard`, AD-0007): the agent stops and returns a
   partial, cited result rather than overrun.
2. **Per-key budget** at the gateway.

## Measuring, not guessing
`bench/measure_tokens.py` tokenises the tool-schema payload (full vs trimmed: -38%) and a full run.
The online eval reports **cost per successful task** (~6.5k tokens on Sonnet). The optimization that
mattered: offer only the tools for still-missing fields + trim verbose schemas → the agent finished
all fields under budget (was capped at 2/5 before).

## Choosing the model (the honest part)
The default is `tier-premium` (Sonnet) for an **operational reason** (available Anthropic credit),
**validated on our domain benchmark** (value-correctness/required/honesty/consistency all 100%) —
not a leaderboard. `tier-standard` also passes, cheaper/faster, kept as the fallback. The point:
**justify the model on *your* benchmark**, and make the trade-off explicit.

## The lesson
Cost and model choice are engineering decisions with evidence (measure, cap, route), not
afterthoughts.
