# AD-0001 — LangGraph for the orchestration loop

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0002 (deterministic grounding), AD-0005 (untrusted-content boundary),
  AD-0007 (budget-guard node)

## Context

The agent runs a bounded tool-calling loop (Plan, CallTool, Observe, BudgetGuard, Finalize). We need
an orchestration mechanism that keeps the loop **explicit and traceable** without owning the business
rule (which stays in the domain, AD-0002).

## Decision

Use **LangGraph** as an infrastructure adapter (`infrastructure/graph.py`): a `StateGraph` whose
nodes call the same application step functions. The core (grounding, assembly) stays framework-free
behind ports; LangGraph is runtime orchestration only. A test asserts the graph produces the same
result as the plain application loop.

## Why

- Explicit nodes/edges make the loop, the untrusted-content boundary (AD-0005) and the budget guard
  (AD-0007) visible and controllable, unlike a high-level `AgentExecutor` that hides the loop.
- Same ecosystem as LangChain but at the right (lower) level of control.
- Per-node spans map cleanly to Langfuse traces (AI-Act traceability).

## Consequences

- (+) Traceable, testable orchestration; clear place for the injection boundary and cost guard.
- (+) The deterministic core remains runnable without LangGraph (offline eval).
- (-) An extra dependency and a small amount of wiring versus a plain Python loop (we keep the plain
  loop too, as the reference implementation).

## Alternatives considered

1. **Plain Python loop only.** Simple, but loses the explicit graph, standard tracing hooks, and the
   path to more complex graphs later. We keep it as the reference, with LangGraph as the runtime.
2. **LangChain `AgentExecutor` / high-level agents.** Rejected: hides the loop and weakens control
   over tracing, the untrusted-content boundary, and the budget guard.
