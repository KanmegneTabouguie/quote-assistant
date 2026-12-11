# Concept: Agent evaluation design

**Where in the code:** `evals/` (scenarios.yaml, thresholds.yaml, scorers.py, harness.py, online_eval.py), `tests/test_eval.py`.
**References:** Stanford CS329Z Lecture 12 (benchmark design) · IBM "AI agent evaluation".

## The central idea
Don't build an agent then ask if it works. **Define how you will prove it works, and let that
evaluation guide development.** Evaluate the **whole system** (tools + loop + assembly), not the LLM.

## The four components (Stanford)
1. **Request**: the task (a QuoteRequest).
2. **Environment**: tools/data/state (canned tool results offline; live #1 online).
3. **Stopping criteria**: token budget, max steps, finish.
4. **Scorer**: **independent** verification of the actual outcome.

## Benchmark vs protocol (keep them separate)
- **Benchmark** (`scenarios.yaml`) = *what* we test: request, environment, expected outcome **and
  ground-truth values**, constraints.
- **Protocol** (`thresholds.yaml`) = *how* we run it: reps, token cap, model, targets.

## Verify the outcome, not the agent's claim (the key principle)
The scorer checks grounded **values against ground truth** (real SIREN/LEI/INSEE), not merely that a
citation exists. A run that grounds the *wrong* company fails even though it looks "grounded + cited".
This is the difference between a weak eval (trust the agent) and a strong one (verify what happened).

## Hard gates, not averages (safety)
Grounding, value-correctness, honesty, injection-resistance and budget are asserted **100% per
scenario** in CI; safety/correctness are deployment gates, not metrics you can offset with accuracy.

## Metrics beyond accuracy
Coverage (±std), **honesty/abstention** (don't invent a company not asked for), consistency across
reps, tool-call success + **function-call valid-name/argument** rates (IBM), **cost per successful
task**, escalation rate, latency. The aggregate hides weaknesses; read per scenario.

## Offline vs online
- **Offline** (CI gate): deterministic; recorded tool results + a scripted model. Fast, stable.
- **Online** (local/nightly): real model (model-quality, trajectory, upstream drift). Never gates CI.

## LLM-as-judge?
Deliberately **not used**: outcomes here are programmatically checkable, so deterministic
verification is better (reserve an LLM judge for genuinely subjective aspects).

## Evaluation methods coverage (what applies, what we skipped, what is deferred)

The wider catalogue of evaluation methods, mapped to this project. What decides which ones matter:
this agent is **deterministically grounded** (the QuoteContext is assembled by code, the model only
picks tools) and has **no retrieval**. So outcome verification (grounded values vs ground truth) and
honesty carry the risk, while faithfulness or judge-based scoring are either not applicable or
deliberately avoided.

| Method | Status here | Where / why |
|--------|-------------|-------------|
| Deterministic evals | **Applied** | `tests/test_eval.py` (scripted model + recorded tool results) |
| Golden datasets | **Applied** | `evals/scenarios.yaml` with ground-truth values (SIREN/LEI/INSEE) |
| Benchmarking | **Applied** | declarative benchmark + `evals/online_eval.py` (value-correctness, tool-call success, cost/task, escalation, consistency, latency) |
| Regression testing | **Applied** | offline hard gate in CI on every change |
| Continuous evaluation | **Partial** | offline per commit + nightly online. Scoring live production traffic is future |
| Human eval | **Partial (HITL)** | screening is **alert-not-decision**: a human acknowledges every alert at runtime; no formal human rating study of outputs yet |
| LLM-as-judge | **Skipped (by choice)** | outcomes are programmatically checkable, so deterministic verification is stronger and non-circular |
| Model-based evals | **Skipped** | same family as LLM-as-judge; not used for gates |
| RAGAS / faithfulness | **Not applicable** | measures a RAG pipeline's context fidelity; there is no retrieval here. Belongs to the RAG project (#10) |
| DeepEval | **Not adopted** | we use a lightweight in-repo harness; Promptfoo is the roadmap's stack option |

### Deferred (honest, could add later)
- **LLM-as-judge, non-blocking**, for *subjective* quality only (tone / clarity of a human-facing
  summary), alongside the deterministic gate, never replacing it.
- **Continuous production eval**: score a sample of real traffic via Langfuse.
- **RAGAS / faithfulness**: at project #10, once retrieval exists.
- **DeepEval or Promptfoo**: if we want to standardize the harness.

## The lesson I learned the hard way
A first eval said "all 100%", but it was too easy and tiny. A **harder dataset + repetitions + more
metrics** surfaced real bugs (honesty 75%, inconsistency). Rigor in evaluation *is* the skill: it
both guides fixes and proves them.
