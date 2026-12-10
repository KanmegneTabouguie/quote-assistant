# MISSION-002 — Build the evaluation system

- **Mode:** Autonome · **Deliverables:** [tutorial](tutorial.md) · [exercises](exercises.md)
- **Concept:** [agent-evaluation-design](../../concepts/agent-evaluation-design.md) · **Refs:** Stanford CS329Z L12, IBM AI-agent-evaluation.

## Objective
Prove the agent works, by evidence not demonstration: a **domain benchmark** that verifies the
**actual outcome** (values vs ground truth), runs as a **CI hard gate** offline, and measures
model-quality + operational metrics online.

## Acceptance criteria — all met
- [x] **Benchmark** (`evals/scenarios.yaml`, 10 scenarios) separated from the **protocol** (`evals/thresholds.yaml`).
- [x] **Independent outcome verification**: scorer checks grounded values vs ground-truth SIREN/LEI/INSEE, not just that a citation exists.
- [x] **Hard gates in CI** (`tests/test_eval.py`): grounding, value-correctness, honesty, injection, budget, tool-budget — 10/10.
- [x] **Online eval** (`python -m evals.online_eval`): value-correctness + tool-call success + **function-call valid-name/argument** + cost/successful-task + escalation + consistency + latency; writes a dated, caveated `evals/RESULTS.md`.
- [x] **Nightly CI** (`online.yml`) runs the live-upstream suite to catch drift; never on push/PR.
- [x] Rigor loop demonstrated: a weak eval (all 100%) → a **harder** dataset + reps surfaced real bugs (honesty 75%, inconsistency) → fixes → re-measure to 100%.

## Scope decisions (see ADRs)
AD-0008 offline-deterministic eval · AD-0010 temperature 0 (consistency) · fixes: honesty filter
(no company lookup without a hint), function-calling breakdown (IBM).

## Evidence of knowledge transfer
Concept above; reproduction in [tutorial.md](tutorial.md); self-test in [exercises.md](exercises.md);
dated results in [../../../../evals/RESULTS.md](../../../../evals/RESULTS.md).

## Status
Complete: offline gate green in CI; online validated on Sonnet (value-correctness 100%).
This is #2's differentiator — the evaluation system, not just the agent.
