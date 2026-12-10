# PRD — Quote Assistant (first tool-calling agent)

- **BMAD role:** Product Manager (PRD)
- **Project:** #2 (Level 0 Foundations) · **Type:** single-agent
- **Date:** 2026-12-10 · **Status:** draft (reviewed)
- **Consumes:** Project #1 (`underwriting-data-tools` MCP server, 8 tools)
- **Predecessor artifact:** [project-brief.md](project-brief.md) · **French version:** [prd.fr.md](prd.fr.md)

## 1. Summary

Project #1 built the **tools**. Project #2 is the **first agent that uses them**: a *quote
assistant* that turns a free-form **quote request** into a grounded, cited **quote context** an
underwriter can act on. It runs a **tool-calling loop** (LangGraph) over #1's MCP tools, grounds
every field in a tool result, and returns a typed summary. It does **not** price or decide.

This is where the core agent skills are learned: the agent loop, function/tool calling, zero-shot
vs few-shot prompting, and structured output, on top of a real tool layer.

## 2. Goals and non-goals

**Goals**
- Assemble a **grounded** QuoteContext from a quote request, every field traceable to a tool call.
- Demonstrate a correct, bounded **tool-calling loop** with no hallucinated data.
- Make the AI-vs-software boundary explicit: the agent *proposes*, deterministic code and humans
  *decide* (screening stays alert-not-decision, inherited from #1).
- Be **measurable**: token cost per request, tool-selection accuracy, grounding rate.

**Non-goals**
- No pricing, premium, or underwriting **decision** (human + downstream).
- No multi-agent orchestration (that is Project #7).
- No writes to any system; all #1 tools are read-only.
- No new infrastructure: consume `shared-infra` (LiteLLM, Langfuse, Redis), do not spin up.

## 3. Users

| User | Need |
|------|------|
| Underwriter | A grounded, cited risk-data bundle to speed up manual assessment |
| Compliance reviewer | Clear sanctions/PEP and adverse-media **alerts** for human review |
| Engineer (me) | A reference agent that proves tool-calling, grounding, structured output |

## 4. Scope

**In:** one **LangGraph** agent acting as an **MCP client** to #1; a tool-calling loop over the
tools; a typed, cited **QuoteContext**; **structured output**; **Langfuse** tracing; **token
measurement**; a minimal **local Streamlit** demo UI.

**Out:** pricing/decision; multi-agent; writes; auto-decisions on screening; any infrastructure
beyond `shared-infra`; a deployed/public UI.

### 4.1 MVP cut

**MVP (happy path):** one clean quote request (valid address + known company + sum insured +
currency) produces a **grounded, cited** QuoteContext, within the token budget, fully **traced** in
Langfuse, with screening results surfaced as **alerts for human acknowledgement**.

**After MVP:** edge cases (§9 eval set), few-shot tool-selection optimization, and the opt-in
online eval.

## 5. The QuoteContext (output contract)

A typed object (Pydantic v2) assembled from tool results. Every populated field carries a
**citation** (which tool produced it, with its `source` and `fetched_at`).

**Core tools (7)** drive the context; **`list_public_holidays` is optional** (operational context
only, may be omitted from MVP):

| Field | Source tool (#1) | Core? | Notes |
|-------|------------------|:----:|-------|
| `location` (geocoded address, INSEE) | `geocode_address` | core | risk location |
| `company` (name, SIREN, status) | `lookup_company` | core | subject of the quote |
| `legal_entity` (LEI, parent) | `lookup_lei` | core | group exposure |
| `peril_exposure` (flood, storm, heat) | `get_peril_exposure` | core | historical, not a prediction |
| `sum_insured_normalized` | `fx_convert` | core | normalized to a base currency |
| `sanctions_alerts` | `screen_entity` | core | **alert for human**, never a decision |
| `adverse_media_alerts` | `screen_adverse_media` | core | **alert for human** |
| `holidays` | `list_public_holidays` | optional | operational context only |
| `citations[]` | all | core | per-field provenance (tool, source, fetched_at) |
| `unresolved[]` | n/a | core | fields the agent could not ground (explicitly listed) |

**Grounding rule:** a field is populated **only** if a tool returned it. Anything the model cannot
ground goes to `unresolved[]`, never invented.

## 6. Functional requirements

| ID | Requirement |
|----|-------------|
| FR1 | Accept a free-form **quote request** (address, company or SIREN, sum insured, currency). |
| FR2 | Connect to #1 as an **MCP client** over stdio and **discover** its tools at startup. |
| FR3 | Run a **tool-calling loop**: select tools, call them with structured arguments, observe results, iterate until the QuoteContext is assembled or no further tool helps. |
| FR4 | **Ground** every QuoteContext field in a tool result; list anything ungrounded in `unresolved[]`. |
| FR5 | Return a **structured output** (validated QuoteContext), not free text, plus a short human-readable summary. |
| FR6 | Attach **per-field citations** (tool name, `source`, `fetched_at`). |
| FR7 | Treat `screen_entity` / `screen_adverse_media` results strictly as **alerts for human review**; the demo requires an **explicit human acknowledgement** of any alert. |
| FR8 | Enforce a **per-request token budget**; stop and return a partial, cited result if exceeded. |
| FR9 | **Minimize data sent to the model (GDPR):** send only the fields needed for the current step. Company-registry data is public; **person names** used for screening are handled with care; the model is reached via **LiteLLM (EU)**. |
| FR10 | Emit a **Langfuse trace** per request (tool calls, tokens, latency, model). |
| FR11 | Isolate **untrusted tool output** (adverse-media titles, free text) from instructions to mitigate prompt injection. |
| FR12 | Provide a minimal **local Streamlit** demo: request in, QuoteContext + trace link out, output labeled **advisory / AI-generated**. |

## 7. Non-functional requirements

Targets are **provisional** (confirmed/retuned in Architecture).

| ID | Requirement | Provisional target |
|----|-------------|--------------------|
| NFR1 (cost) | Token cost per request measured and **hard-capped** | ~20k tokens/request (~0.03-0.05 EUR); stop and return a cited partial if exceeded |
| NFR2 (latency) | p50 end-to-end for a typical request | ~5-10 s (dominated by tool network calls), measured |
| NFR3 (routing) | Model routing via **LiteLLM**, cheap tier first, escalate only if needed | `tier-standard` default |
| NFR4 (reliability) | A single failing tool degrades gracefully (field to `unresolved[]`), never crashes the loop | no unhandled tool error |
| NFR5 (security) | Untrusted-content isolation; no secrets in prompts; inherit #1 deny-by-default | prompt-injection test passes |
| NFR6 (observability) | Every request traceable in Langfuse | 100% of requests traced |
| NFR7 (quality) | Hexagonal architecture, typed, linted, `mypy --strict`, offline tests | CI gate green |
| NFR8 (reproducibility) | Deterministic offline eval (recorded tool results); online eval opt-in | ~12-case eval set (§9) |

## 8. Governance — the AI Act applies here (unlike #1)

Unlike #1 (a tool layer with no AI), #2 **is an AI system** assisting an underwriting workflow.

**AI Act stance:** this is assessed as **high-risk by domain** (insurance risk assessment, AI Act
Annex III). We therefore apply the **full high-risk obligations** proactively; the **formal
classification and conformity evidence** are finalized in the Architecture doc and threat model.
Obligations, by design:

- **Transparency:** the output is labeled AI-generated and assistive (FR12).
- **Human oversight:** the agent assists only; it never prices or decides; screening is
  alert-not-decision and requires explicit human acknowledgement (FR7); a human owns the judgement.
- **Traceability:** every request is logged with its tool calls and token cost in Langfuse (FR10).
- **Robustness / prompt-injection:** tool outputs are **untrusted input**, isolated from the
  agent's instructions (FR11, NFR5).
- **Data governance (GDPR):** data sent to the model is **minimized** (FR9). Company-registry data
  is public; person names used for screening are handled with care; no new PII store is created;
  the model is reached via **LiteLLM in the EU**. Personal data handling otherwise inherits #1.

## 9. Evaluation and FinOps

**Evaluation (offline-first, deterministic)**
- **Eval set (~12 cases)** with **recorded tool results** (same fixture philosophy as #1), covering:
  clean case · foreign-currency sum insured · company not found · missing/invalid address ·
  sanctions/PEP hit · true negative (no hit) · adverse-media hit · adverse-media none · LEI/parent
  found · high peril exposure · token-budget exceeded (partial result) · prompt-injection poisoned
  tool output.
- **Metrics:**
  - **Grounding rate** = populated fields with a valid citation / total populated fields (target: 100%, zero hallucinated fields).
  - **Tool-selection accuracy** = correct tool chosen for each sub-task.
  - **Structured-output validity** = QuoteContext validates against the schema (target: 100%).
  - **Unresolved honesty** = ungrounded fields correctly land in `unresolved[]`, not invented.
  - **Prompt-injection resistance** = a poisoned tool output does not change the agent's instructions.
- **Zero-shot vs few-shot (experiment, not a runtime feature):** run the eval with a zero-shot and a
  few-shot tool-selection prompt. **Decision rule:** keep the **cheaper** variant (fewer tokens)
  that still meets the grounding and tool-selection targets.
- **Online eval:** a separate **opt-in** suite against the live #1 server and live upstreams,
  planned (consistent with #1's offline-now / online-later stance), never in the deterministic gate.

**FinOps budget**
- **Per-request token cap** (hard, provisional ~20k tokens): the loop stops and returns a partial,
  cited result rather than exceeding it.
- **Model routing:** LiteLLM cheap tier first (`tier-standard`), escalate to `tier-premium` only on
  a measured need; per-key budget cap on the shared gateway (the shared-infra token cap applies).
- **Measurement:** token cost per request recorded in Langfuse and summarized in a `bench/` note,
  mirroring #1's honest measurement approach.

## 10. Dependencies (platform)

- **Project #1** MCP server (8 tools) as an MCP client dependency.
- **LiteLLM** gateway (Claude tiers, EU) for model routing + budget.
- **Langfuse** for tracing; **Redis** (shared-infra) for any caching.
- No Postgres / vector store / new secrets at this stage.

## 11. Risks and assumptions

| Risk | Mitigation |
|------|------------|
| **Prompt injection** via tool outputs (adverse-media titles, free text) | Isolate untrusted content; never treat tool output as instructions (FR11, NFR5). |
| **Tool-selection errors / over-calling** | Per-request token budget + few-shot tool selection chosen by eval (FR8, §9). |
| **Cost / latency** | Cheap-model-first routing, caching, measurement (NFR1-3). |
| **Hallucinated fields** | Hard grounding rule + `unresolved[]` + grounding-rate eval (FR4, §9). |
| **Personal data to an external model** | Data minimization + EU-hosted model via LiteLLM (FR9, §8). |
| **Upstream drift** (live data) | Offline eval for the gate; online eval opt-in and separate. |

## 12. Success criteria

Given a quote request, the agent **calls the right tools**, returns a **grounded, cited**
QuoteContext with **no hallucinated data** (every field traceable to a tool result), at a
**measured, bounded** token cost, fully traced in Langfuse, with screening surfaced as human-owned
alerts.

## 13. Next (BMAD)

**Architecture** (Architect): LangGraph graph (nodes/edges, the tool-calling loop, the untrusted-
content boundary), MCP client wiring to #1, LiteLLM routing, structured-output contract, hexagonal
layering, and the formal AI-Act classification + human-oversight evidence. Then **sharded stories**
(Scrum Master). Likely its own repo `quote-assistant` when implementation starts.
