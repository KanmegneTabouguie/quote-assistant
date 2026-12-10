# Stories — Quote Assistant (#2)

- **BMAD role:** Scrum Master (sharded backlog)
- **Project:** #2 · single-agent · consumes #1
- **Date:** 2026-12-10 · **Status:** draft
- **Inputs:** [prd.md](prd.md) · [architecture.md](architecture.md) · **French version:** [stories.fr.md](stories.fr.md)

Stories are grouped by epic (E0-E8 from the architecture). Each has acceptance criteria (AC) and a
**Traces** link to the PRD requirement or architecture decision it satisfies. `★` marks the **MVP**
subset (the PRD §4.1 happy path). In the implementation repo each story becomes its own file (as in
#1's `docs/stories/`).

## Epic overview

| Epic | Theme | Stories |
|------|-------|---------|
| E0 | Foundations and CI | S0.1-S0.3 |
| E1 | MCP client and tool discovery | S1.1-S1.3 |
| E2 | LangGraph loop and grounding | S2.1-S2.4 |
| E3 | Structured output and citations | S3.1-S3.3 |
| E4 | Budget guard and LiteLLM routing | S4.1-S4.3 |
| E5 | Screening alerts and human acknowledgement | S5.1-S5.3 |
| E6 | Langfuse tracing | S6.1-S6.2 |
| E7 | Offline eval harness | S7.1-S7.4 |
| E8 | Streamlit demo | S8.1-S8.2 |

**MVP cut (happy path):** S0.1, S0.2, S1.1, S1.2, S2.1, S2.2, S2.3, S2.4, S3.1, S3.2, S3.3, S4.1,
S4.2, S6.1, S8.1. Edge cases, screening acknowledgement UX, the full eval harness, and the
zero/few-shot experiment follow.

---

## E0 — Foundations and CI

### ★ S0.1 — Project scaffold (hexagonal)
*As an engineer, I want a uv project with a hexagonal layout so the core stays framework-free and testable.*
- **AC:** `uv sync` works; packages `domain/`, `application/`, `infrastructure/` exist; `uv run ruff check .` and `uv run mypy src` pass on the skeleton.
- **Traces:** NFR7 · architecture §3.

### ★ S0.2 — CI gate
*As an engineer, I want CI to run lint, type-check and tests on every push so quality is enforced.*
- **AC:** GitHub Actions runs ruff + mypy --strict + pytest; gate is red on any failure; mirrors #1's workflow set (plus security/supply-chain).
- **Traces:** NFR7.

### S0.3 — Env-driven configuration
*As an operator, I want all settings from the environment so no secrets live in the repo.*
- **AC:** settings load LiteLLM endpoint, model tiers, token cap, optional Langfuse keys, and the #1 launch command from env; `.env.example` present; LLM/trace are a clear no-op or explicit error when unset.
- **Traces:** NFR5 · §7, §10.

## E1 — MCP client and tool discovery

### ★ S1.1 — MCP stdio client adapter (ToolPort)
*As the agent, I want to connect to #1 over stdio and discover its tools so I can call them.*
- **AC:** the adapter spawns `uv run underwriting-tools`, initializes, and lists the 8 tools; unit-tested against a stub server; implements `ToolPort`.
- **Traces:** FR2 · AD3.

### ★ S1.2 — Tool invocation with graceful failure
*As the agent, I want to call a tool with structured args and handle failures so one bad tool never crashes the loop.*
- **AC:** a valid call returns a typed result; a failing/absent tool yields a handled error routed to `unresolved[]`; no unhandled exception.
- **Traces:** FR3, NFR4.

### S1.3 — Tool catalog exposed to the graph
*As the planner, I want the discovered tools and their arg schemas available so the model can choose among them.*
- **AC:** the graph can enumerate callable actions with their JSON arg schemas.
- **Traces:** FR3.

## E2 — LangGraph loop and grounding

### ★ S2.1 — Domain contracts and grounding rule
*As an engineer, I want typed QuoteRequest/QuoteContext/Citation/Alert and a grounding rule so no field exists without a tool result.*
- **AC:** pure domain models (Pydantic v2); grounding rule rejects an uncited field; ungrounded fields land in `unresolved[]`; unit-tested without a model.
- **Traces:** FR4, §5 · AD2.

### ★ S2.2 — Deterministic assembly (Observe)
*As the agent, I want tool results mapped to QuoteContext fields with citations by code so assembly is deterministic.*
- **AC:** given recorded tool results, assembly yields the expected cited fields with no LLM; same input → same output.
- **Traces:** FR4, FR6 · AD2, AD4.

### ★ S2.3 — LangGraph graph skeleton
*As the agent, I want the Plan→CallTool→Observe→BudgetGuard→Finalize graph with bounded termination.*
- **AC:** a scripted (fake `LlmPort`) run terminates via each exit path (done / nothing to ground / budget) and returns a validated QuoteContext.
- **Traces:** FR3, §4 · AD1.

### ★ S2.4 — Plan node with untrusted-content boundary
*As the agent, I want the model to propose the next tool+args without treating tool text as instructions.*
- **AC:** Plan returns a valid action or completion; a poisoned tool output (injection) does not alter the agent's instructions (tested).
- **Traces:** FR3, FR11, NFR5 · AD5.

## E3 — Structured output and citations

### ★ S3.1 — Action schema (forced function calling)
*As the agent, I want the model to emit a validated action schema so there is no free-text parsing.*
- **AC:** malformed model output is rejected and retried; a valid action (tool + args) validates against the Pydantic schema.
- **Traces:** FR5 · AD4.

### ★ S3.2 — Per-field citations
*As a reviewer, I want every populated field to cite its tool, source and fetched_at.*
- **AC:** no populated field lacks a citation; the grounding-rate metric is computable from the output.
- **Traces:** FR6, §12.

### ★ S3.3 — Deterministic advisory summary
*As an underwriter, I want a readable summary rendered from the QuoteContext with no LLM.*
- **AC:** summary rendered by template; contains nothing absent from the QuoteContext; labeled AI-generated / advisory.
- **Traces:** FR5, FR12 · AD4.

## E4 — Budget guard and LiteLLM routing

### ★ S4.1 — LiteLLM chat adapter (LlmPort)
*As the agent, I want model access via LiteLLM (EU), cheap tier by default, returning token usage.*
- **AC:** adapter returns content + token usage; `tier-standard` default; no provider keys in repo.
- **Traces:** NFR3, FR9 · AD6.

### ★ S4.2 — BudgetGuard node
*As an operator, I want a hard per-request token cap so a runaway loop cannot drain the budget.*
- **AC:** with a low cap, the loop stops and returns a partial, cited result flagged budget-capped.
- **Traces:** FR8, NFR1 · AD7.

### S4.3 — Model escalation policy
*As an operator, I want escalation to tier-premium only on a measured need.*
- **AC:** escalation triggers per a configurable rule; default stays on the cheap tier.
- **Traces:** NFR3.

## E5 — Screening alerts and human acknowledgement

### S5.1 — Screening results as alerts
*As a compliance reviewer, I want sanctions/PEP and adverse-media hits as alerts, never a decision.*
- **AC:** hits map to `Alert` objects; there is no auto-decision field; alerts carry their citation.
- **Traces:** FR7, §8.

### S5.2 — Human acknowledgement in the demo
*As a compliance reviewer, I want to acknowledge alerts before the context is marked complete.*
- **AC:** an unacknowledged alert blocks the "complete" state in the UI.
- **Traces:** FR7 · §9 governance.

### S5.3 — Screening opt-in respected
*As an operator, I want screening OFF by default (inherited from #1) and the skip made explicit.*
- **AC:** with screening disabled, the QuoteContext notes screening not performed (in `unresolved[]`); no crash.
- **Traces:** FR7 · AD3.

## E6 — Langfuse tracing

### ★ S6.1 — TracePort + Langfuse adapter
*As an operator, I want one Langfuse trace per request for AI-Act traceability.*
- **AC:** each request produces exactly one trace; a no-op when Langfuse is unset.
- **Traces:** FR10, NFR6 · §8, §10.

### S6.2 — Spans per node and tool call
*As an operator, I want per-node and per-tool spans with tokens, latency, model tier and tool source.*
- **AC:** spans present with the expected attributes; feed the FinOps measurement.
- **Traces:** FR10, NFR6 · §10.

## E7 — Offline eval harness

### S7.1 — Recorded tool-result fixtures (~12 cases)
*As an engineer, I want recorded tool results covering the PRD cases so eval is deterministic.*
- **AC:** fixtures cover the §9 cases (clean, foreign currency, not found, missing address, sanctions hit, true negative, adverse-media hit/none, LEI/parent, high peril, budget exceeded, injection).
- **Traces:** §9, NFR8.

### S7.2 — Scripted fake LlmPort
*As an engineer, I want deterministic scripted tool choices so eval needs no live model.*
- **AC:** eval runs with no live model or network.
- **Traces:** NFR8 · AD2.

### S7.3 — Metrics computation and gate
*As an engineer, I want the eval metrics asserted in CI.*
- **AC:** grounding rate, tool-selection accuracy, structured-output validity, unresolved honesty, injection resistance are computed and asserted against targets.
- **Traces:** §9, §12.

### S7.4 — Zero-shot vs few-shot experiment
*As an engineer, I want to compare zero-shot and few-shot tool selection and pick the cheaper passing variant.*
- **AC:** a comparison report (tokens + metrics) is produced; the decision rule selects the cheaper variant meeting the targets.
- **Traces:** §9 (experiment).

## E8 — Streamlit demo

### ★ S8.1 — Minimal local UI
*As an underwriter, I want to submit a request and see a cited QuoteContext with a trace link.*
- **AC:** a request renders the QuoteContext with per-field citations, a Langfuse trace link, and advisory labeling; local-only.
- **Traces:** FR12, §4.

### S8.2 — Alert acknowledgement UX
*As a compliance reviewer, I want the UI to surface screening alerts requiring acknowledgement.*
- **AC:** the UI enforces acknowledgement (ties S5.2) before marking complete.
- **Traces:** FR7, FR12.

---

## Suggested sequence

1. **Foundations:** S0.1 → S0.2 → S0.3.
2. **Reach the model + tools:** S1.1 → S1.2 → S4.1.
3. **Core loop (MVP):** S2.1 → S2.2 → S2.3 → S2.4 → S3.1 → S3.2 → S3.3 → S4.2 → S6.1 → S8.1. **MVP done.**
4. **Compliance + ops:** S5.1 → S5.2 → S5.3 → S6.2 → S1.3 → S4.3.
5. **Eval:** S7.1 → S7.2 → S7.3 → S7.4.
6. **Polish:** S8.2.

## Next (BMAD)

Dev + QA per story, in a dedicated repo `quote-assistant`, each story shipped behind the CI gate
(S0.2) with its acceptance criteria as tests. ADRs (AD1-AD8) written as `docs/adr/` files as they
are implemented, following #1's convention.
