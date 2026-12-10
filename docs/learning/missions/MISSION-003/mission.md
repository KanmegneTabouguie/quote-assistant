# MISSION-003 — Model & prompt decisions (benchmark-justified)

- **Mode:** Guidé (decisions) · **Concept:** [LiteLLM & FinOps](../../concepts/litellm-gateway-and-finops.md), [agent-evaluation-design](../../concepts/agent-evaluation-design.md)

## Objective
Make the model and prompt choices **evidence-based and reproducible**, not defaults or vibes.

## What was decided (and how)
- **Model = `tier-premium` (anthropic/sonnet).** Operational reason (available Anthropic credit),
  **validated on the domain benchmark** (value-correctness/required/honesty/consistency all 100%).
  `tier-standard` (gpt-4o-mini) also passes, cheaper/faster → documented fallback. ADR-0006.
- **temperature = 0** so tool selection is reproducible. Measured effect: consistency 75% → 100%.
  ADR-0010.
- **Prompts code-versioned in git** (not Langfuse prompt management); each trace tagged with a
  prompt version + content hash so a run is attributable. ADR-0009.
- **Zero-shot vs few-shot** compared on the benchmark: statistically equal quality → kept zero-shot
  on cost. Recorded in `evals/RESULTS.md`.

## The honest engineering lesson
"It gives a good result" is not, alone, a reason to choose something — the plain loop and LangGraph
both work. Decisions are made on **criteria** (guarantee, cost, reproducibility, project goal) with
**evidence**, and **YAGNI is the default** with labelled, justified exceptions. The one deliberate
over-investment (LangGraph) is labelled as learning/roadmap, with the simpler alternative kept as
proof.

## Status
Complete. All four decisions are reproducible: re-run `python -m evals.online_eval` to reproduce the
model/prompt comparison; ADRs 0006/0009/0010 record the rationale.
