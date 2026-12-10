# AD-0010 — Deterministic tool selection (temperature = 0)

- **Status:** Accepted (2026-12-10) · implemented in `infrastructure/litellm_llm.py`
- **Relates to:** AD-0004 (forced schema for tool decisions), AD-0008 (offline eval), the online eval

## Context

Tool selection is the only model-driven, non-deterministic part of the agent (AD-0002). Calls were
made at the provider default temperature (1.0), i.e. sampled. The strengthened online eval
(4 cases x 3 reps) measured **consistency = 75%**: on edge cases the same request produced different
grounded sets across repetitions. An underwriting assistant should be **reproducible**, not creative.

## Decision

Pass **`temperature = 0.0`** to the model by default (`LiteLLMLlm.temperature`, forwarded to
`litellm.completion`). The field is overridable, but the default is deterministic selection.

## Why

- **Reproducibility.** The same request should pick the same tools and produce the same context, so
  traces, eval and audits are repeatable. Re-measured: **consistency 75% -> 100%**, no loss on
  required/honesty/coverage, and slightly fewer tokens.
- **Nothing needs sampling.** The agent only *decides which tool to call*; it does not generate
  prose (the summary is a deterministic template, AD-0002). Temperature diversity has no upside here.
- **Regulated-domain fit.** Determinism-first is the right default for an AI-Act-relevant workflow.

## Consequences

- (+) Consistent tool selection; repeatable eval and traces; marginally cheaper.
- (-) No exploration/diversity (not wanted here).
- Honest caveat: `temperature = 0` is *near*-deterministic, not a hard guarantee (provider-level
  non-determinism remains), but it removes the sampling variance that caused the inconsistency.

## Alternatives considered

1. **Default temperature (1.0).** Sampled selection; the measured source of the 75% consistency.
   Rejected.
2. **A small temperature (e.g. 0.2).** Still samples; no benefit for a tool-selection-only agent.
   Rejected in favour of 0.0, which stays overridable if ever needed.
