# Concept — Agent evaluation design

**Where in the code:** `evals/` (scenarios.yaml, thresholds.yaml, scorers.py, harness.py, online_eval.py), `tests/test_eval.py`.
**References:** Stanford CS329Z Lecture 12 (benchmark design) · IBM "AI agent evaluation".

## The central idea
Don't build an agent then ask if it works. **Define how you will prove it works, and let that
evaluation guide development.** Evaluate the **whole system** (tools + loop + assembly), not the LLM.

## The four components (Stanford)
1. **Request** — the task (a QuoteRequest).
2. **Environment** — tools/data/state (canned tool results offline; live #1 online).
3. **Stopping criteria** — token budget, max steps, finish.
4. **Scorer** — **independent** verification of the actual outcome.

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
scenario** in CI — safety/correctness are deployment gates, not metrics you can offset with accuracy.

## Metrics beyond accuracy
Coverage (±std), **honesty/abstention** (don't invent a company not asked for), consistency across
reps, tool-call success + **function-call valid-name/argument** rates (IBM), **cost per successful
task**, escalation rate, latency. The aggregate hides weaknesses — read per scenario.

## Offline vs online
- **Offline** (CI gate): deterministic — recorded tool results + a scripted model. Fast, stable.
- **Online** (local/nightly): real model (model-quality, trajectory, upstream drift). Never gates CI.

## LLM-as-judge?
Deliberately **not used**: outcomes here are programmatically checkable, so deterministic
verification is better (reserve an LLM judge for genuinely subjective aspects).

## The lesson I learned the hard way
A first eval said "all 100%" — but it was too easy and tiny. A **harder dataset + repetitions + more
metrics** surfaced real bugs (honesty 75%, inconsistency). Rigor in evaluation *is* the skill: it
both guides fixes and proves them.
