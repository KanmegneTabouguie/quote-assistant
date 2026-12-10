# AD-0004 — Forced schema only for the model's tool-call decisions

- **Status:** Accepted (2026-12-10) · implemented in `infrastructure/litellm_llm.py`
- **Relates to:** AD-0002 (deterministic grounding), AD-0005 (untrusted-content boundary)

## Context

The model has to make exactly one kind of choice per step: which tool to call next (and with what
arguments), or stop. We need that choice to be machine-readable with no brittle text parsing, while
keeping the model away from producing the result itself (AD-0002).

## Decision

Use **forced function/tool calling** for the model's **action decision only**. Each step sends the
relevant tools (plus a `finish` tool) as function schemas with `tool_choice="required"`, so the model
must emit a structured tool call. `parse_response` turns that into a `PlannedAction` (a `ToolCall`
or done). The model never emits the `QuoteContext`; the deterministic code assembles it (AD-0002).

## Why

- **No free-text parsing.** The action is a validated function call, not prose to regex.
- **Bounded choices.** `tool_choice="required"` means every step is a concrete action or `finish`;
  there is no "chatty" non-action turn.
- **Clear separation.** Forced schema for *deciding*, deterministic code for *assembling* — the two
  halves of AD-0002 stay distinct and each is testable.

## Consequences

- (+) Robust, parse-free action handling; validation at the boundary.
- (+) Works with any function-calling-capable model via the gateway (AD-0006).
- (-) Requires a function-calling model (fine for the tiers we route to).

## Alternatives considered

1. **Free-text + parsing.** Fragile, needs retries and heuristics; rejected.
2. **Let the model emit the whole QuoteContext (structured output).** Rejected in AD-0002: it
   reintroduces hallucination. Forced schema is scoped to *actions*, not the result.
