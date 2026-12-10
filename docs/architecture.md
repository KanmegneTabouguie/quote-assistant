# Architecture — Quote Assistant (#2)

- **BMAD role:** Architect (HLD + key decisions)
- **Project:** #2 (Level 0 Foundations) · single-agent · consumes #1
- **Date:** 2026-12-10 · **Status:** draft
- **Inputs:** [prd.md](prd.md) · [project-brief.md](project-brief.md) · **French version:** [architecture.fr.md](architecture.fr.md)

## 1. Context (what talks to what)

The agent sits between a human (a minimal local Streamlit UI) and three shared-infra services: the
**#1 MCP server** (tools), the **LiteLLM** gateway (models), and **Langfuse** (traces). It calls
tools and a model; it writes nothing.

```mermaid
flowchart LR
  U["Underwriter<br/>local Streamlit UI"] -->|quote request| A(("Quote Assistant<br/>LangGraph agent"))
  A -->|"MCP stdio: list/call tools"| M["#1 underwriting-data-tools<br/>MCP server, 8 tools"]
  A -->|"chat + action schema"| L["LiteLLM gateway<br/>Claude tiers, EU"]
  A -->|spans, tokens| T["Langfuse"]
  A -->|"grounded, cited QuoteContext"| U
  M -->|read-only| X[("Public upstreams<br/>BAN, INSEE, GLEIF, yente, GDELT")]
```

## 2. Architectural drivers (from the PRD)

| Driver | Source | Consequence on the design |
|--------|--------|---------------------------|
| No hallucinated data (grounding) | FR4, §12 | Assembly logic is deterministic; a field exists only from a tool result |
| Bounded cost | NFR1, FinOps | A **budget-guard** node; cheap-model-first routing |
| Prompt-injection safe | FR11, NFR5 | Tool output enters a separate **observations** channel, never instructions |
| Human oversight (AI Act) | §8 | Alert-not-decision; explicit acknowledgement; advisory labeling |
| Observable | FR10, NFR6 | One Langfuse trace per request, one span per node/tool call |
| Testable + deterministic eval | NFR7-8 | LLM and MCP behind **ports**; offline eval on recorded tool results |

## 3. Style: hexagonal (ports and adapters)

The **core** (domain + application) knows nothing about LangGraph, LiteLLM, MCP or Streamlit. Those
are **adapters** behind ports. This keeps the grounding/assembly logic pure and unit-testable
without a live model or network.

```mermaid
flowchart TB
  subgraph Adapters ["Infrastructure / adapters"]
    UI["Streamlit UI"]
    GRAPH["LangGraph orchestrator"]
    MCP["MCP stdio client to #1"]
    LLM["LiteLLM chat adapter"]
    TRACE["Langfuse tracer"]
    CLK["System clock"]
  end
  subgraph App ["Application"]
    UC["AssembleQuoteContext use-case"]
    P1{{LlmPort}}
    P2{{ToolPort}}
    P3{{TracePort}}
    P4{{ClockPort}}
  end
  subgraph Domain ["Domain (pure)"]
    D1["QuoteRequest / QuoteContext"]
    D2["Citation / Alert"]
    D3["Grounding rules"]
  end
  UI --> GRAPH
  GRAPH --> UC
  UC --> P1
  UC --> P2
  UC --> P3
  UC --> P4
  UC --> D1
  UC --> D2
  UC --> D3
  P1 -. impl .- LLM
  P2 -. impl .- MCP
  P3 -. impl .- TRACE
  P4 -. impl .- CLK
```

**Layer responsibilities**

- **domain/** pure value objects and rules: `QuoteRequest`, `QuoteContext`, `Citation`, `Alert`,
  and the **grounding rule** (a field is valid only with a citation; otherwise `unresolved[]`). No
  I/O, no LLM, no framework.
- **application/** the `AssembleQuoteContext` use-case and the **ports**: `LlmPort` (propose the next
  action: tool + args), `ToolPort` (list/call #1 tools), `TracePort`, `ClockPort` (deterministic
  `fetched_at` in tests).
- **infrastructure/** adapters: the **LangGraph** graph that drives the loop, the **MCP stdio
  client** to #1, the **LiteLLM** chat adapter, the **Langfuse** tracer, the **Streamlit** UI.

Why LangGraph is an adapter, not the core: the loop *orchestration* is a framework choice; the
*decision of what is grounded* is domain logic. Keeping them separate is what lets the offline eval
replay recorded tool results through the same assembly logic with no LLM.

## 4. The agent loop (LangGraph graph)

One request = one traced run of this graph. Tool outputs are **observations**; they are never
concatenated into the system prompt or treated as instructions (the injection boundary).

```mermaid
stateDiagram-v2
  [*] --> Plan
  Plan --> CallTool: model picks a tool + args
  Plan --> Finalize: model says "done" / nothing left to ground
  CallTool --> Observe: tool result (untrusted observation)
  Observe --> BudgetGuard
  BudgetGuard --> Plan: budget OK
  BudgetGuard --> Finalize: budget exceeded (return partial)
  Finalize --> [*]: validated QuoteContext + summary
```

| Node | Responsibility | Port used |
|------|----------------|-----------|
| **Plan** | Ask the model (bounded) for the next tool + structured args, or "done". Only the request + the structured context-so-far are in scope, not raw tool text as instructions. | `LlmPort` |
| **CallTool** | Invoke the chosen #1 tool with validated args. | `ToolPort` |
| **Observe** | Map the tool result to a QuoteContext field **with a citation**, or to `unresolved[]`. Pure domain. | - |
| **BudgetGuard** | Sum token usage so far; if over the cap, route to Finalize with a partial, cited result. | token usage from `LlmPort` |
| **Finalize** | Validate the QuoteContext against the schema; render the short advisory summary from a **deterministic template** (no LLM); mark screening hits as alerts needing acknowledgement. | none (pure domain) |

**Loop termination:** the model signals completion, or no tool can ground a remaining field, or the
token budget is hit. There is always a bounded exit.

**Determinism note:** only **Plan** (tool selection) is model-driven and therefore non-deterministic;
grounding, assembly, and the summary are deterministic. That split is what lets the offline eval
replay recorded tool results through the same code with a scripted (fake) `LlmPort`. Independent
tools (geocode, company, FX) are called **sequentially** in #2 for clarity; parallel fan-out of
independent tools is a noted future latency optimization.

## 5. Data contracts

- **QuoteRequest** (input): `address?`, `company_or_siren?`, `sum_insured`, `currency`.
- **QuoteContext** (output): the §5 PRD fields, each populated value wrapped with a **Citation**
  (`tool`, `source`, `fetched_at`), plus `alerts[]` (screening, human-owned) and `unresolved[]`.
- The final **QuoteContext is assembled by deterministic domain code** from tool observations (each
  field copied from a tool result with its citation), **not emitted by the model**, so the model
  cannot introduce an ungrounded field. The model's structured output (function/tool calling with a
  Pydantic model) is used **only for its action decisions** (the next tool and its arguments). The
  human-readable summary is rendered from the QuoteContext by a **deterministic template** (no LLM).

## 6. MCP client wiring to #1

The `ToolPort` is implemented by an **MCP stdio client** (the official `mcp` SDK `Client`) that
spawns #1 as a subprocess (`uv run underwriting-tools`), discovers its 8 tools once, and exposes
them to the graph as callable tools. We talk to #1 **over the protocol**, not by importing its code:
the protocol boundary gives reuse, isolation, and the same security posture any other client gets
(deny-by-default, screening off unless enabled).

## 7. Model routing (LiteLLM)

`LlmPort` is implemented by a **LiteLLM** chat adapter: `tier-standard` (cheap) by default, escalate
to `tier-premium` only on a measured need. Budget is enforced two ways: a **per-request token cap**
inside the graph (BudgetGuard) and the **per-key budget** on the shared gateway. The model is
reached **in the EU**; no provider keys live in this repo.

## 8. Security and threat model (injection-focused, STRIDE-lite)

| Threat | Vector | Mitigation |
|--------|--------|------------|
| **Prompt injection** | Adverse-media titles / company free-text in a tool result | Tool output is an **observation**, isolated from instructions; the model never executes it (FR11). |
| **Tampering with decisions** | Model "deciding" a sanctions outcome | Screening is **alert-not-decision**; deterministic code surfaces hits; a human acknowledges (FR7). |
| **Information disclosure** | Personal data sent to the model | **Data minimization** (FR9): only needed fields; person names handled with care; EU model. |
| **Denial of wallet** | Runaway tool/model loop | **Budget guard** + bounded loop + per-key cap (FR8, NFR1). |
| **Elevation via #1** | Agent invoking tools it should not | Inherit #1 deny-by-default + allowed-tools; screening off unless explicitly enabled. |

A full threat model (data-flow diagram + trust boundaries) is a follow-up doc; this table is the
working set the design already addresses.

## 9. AI Act classification and oversight evidence

**Classification:** assessed **high-risk by domain** (insurance risk assessment, AI Act Annex III).
We apply the high-risk obligations proactively. Mapping obligation to design evidence:

| Obligation | How it is met | Artifact |
|------------|---------------|----------|
| Transparency | Output labeled AI-generated / advisory | FR12 / Streamlit UI |
| Human oversight | Assist-only; no pricing/decision; explicit alert acknowledgement | FR7, §4 Finalize |
| Traceability | One Langfuse trace per request (tools, tokens, model) | FR10, §10 |
| Robustness | Untrusted-content isolation; injection test | FR11, §8 |
| Data governance | Minimization; EU model; no new PII store | FR9, §8 |
| Record-keeping | Eval results + token/cost notes versioned | §11, `bench/` |

The formal conformity note (and a data-flow diagram) are finalized before implementation closes.

## 10. Observability

One **Langfuse trace per request**; one **span per graph node and per tool call**, carrying token
counts, latency, model tier, and the tool `source`. This is both the AI-Act traceability evidence
and the FinOps measurement feed.

## 11. Testability and evaluation

- **Unit:** domain grounding rules and the Observe mapping are pure, tested without a model.
- **Offline (deterministic gate):** the use-case runs against **recorded tool results** and a
  **fake LlmPort** (scripted tool choices), scoring the §9 PRD metrics. No live network, no model
  cost, so CI stays deterministic.
- **Online (opt-in, later):** the real graph against the live #1 server + live upstreams; never in
  the deterministic gate (consistent with #1).

## 12. Architecture decisions (ADR summary)

| # | Decision | Chosen | Main alternative | Why |
|---|----------|--------|------------------|-----|
| AD1 | Orchestration | **LangGraph** | hand-rolled loop; LangChain AgentExecutor | Explicit nodes/edges = traceable, testable, a clear injection boundary |
| AD2 | Where grounding lives | **Domain, LLM at the edge** | grounding inside the prompt | Enables deterministic offline eval and unit tests without a model |
| AD3 | How #1 is consumed | **MCP client over stdio** | import #1 as a library | Protocol boundary = reuse, isolation, same security posture as any client |
| AD4 | Output + assembly | **QuoteContext assembled by code; forced schema only for the model's tool-call decisions; template summary** | model emits the whole QuoteContext | Guarantees grounding: the model cannot introduce an ungrounded field |
| AD5 | Untrusted content | **Separate observations channel** | tool text in the system prompt | Core injection mitigation |
| AD6 | Model access | **LiteLLM gateway (EU)** | direct provider SDK | Routing, per-key budget, multi-model, EU, no keys in repo |
| AD7 | Cost control | **Budget-guard node + bounded loop** | trust the model to stop | Hard FinOps cap, denial-of-wallet protection |
| AD8 | Eval | **Offline-deterministic (recorded results)** | live-only eval | Stable gate; online eval stays opt-in |

Each of these becomes a short ADR file in the implementation repo (as in #1's `docs/adr/`).

## 13. Next (BMAD)

**Sharded stories** (Scrum Master) grouped by epic: (E1) MCP client + tool discovery · (E2) the
LangGraph loop + grounding · (E3) structured output + citations · (E4) budget guard + LiteLLM
routing · (E5) screening alerts + human acknowledgement · (E6) Langfuse tracing · (E7) offline eval
harness · (E8) Streamlit demo. Then implementation in a dedicated repo `quote-assistant`.
