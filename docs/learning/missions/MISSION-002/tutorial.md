# MISSION-002 — Tutorial (reproduce it)

## 1. Read the benchmark and the protocol
- `evals/scenarios.yaml` — the *what*: each scenario has a `request`, an `environment` (canned tool
  results for offline), `expected` (grounded fields **and ground-truth `values`**), `constraints`.
- `evals/thresholds.yaml` — the *how*: offline hard-gate targets; online reps/token-cap/model.

## 2. Run the offline gate (deterministic, no keys)
```bash
uv run pytest tests/test_eval.py -s    # prints the scorecard: 10 scenarios x 7 checks
```
Each scenario is scored by `evals/scorers.py`: `grounding_ok`, **`value_ok`** (grounded value ==
ground truth), `honesty_ok`, `alerts_ok`, `injection_ok`, `budget_ok`. The harness
(`evals/harness.py`) builds a fake tool port from the scenario's `environment` and a deterministic
oracle, so it needs no model and no network.

## 3. Run the online eval (needs #1 + a LiteLLM gateway)
```bash
UNDERWRITING_MCP_CMD="uv run --directory ../underwriting-data-tools underwriting-tools" \
LITELLM_BASE_URL=... LITELLM_API_KEY=... \
  uv run python -m evals.online_eval
```
It runs the real agent on the `online: true` scenarios x N reps, computes value-correctness +
operational metrics, and writes `evals/RESULTS.md` (dated, marked preliminary).

## 4. The rigor loop (the real lesson)
1. Start with a weak eval → everything 100% (too easy).
2. Add **harder** scenarios (typo company, no company, foreign) + **repetitions** + more metrics.
3. The harder set exposes bugs (e.g. honesty 75%: a company grounded when none was asked).
4. Fix (deterministic: don't offer entity lookup without a company hint).
5. Re-measure → 100%. The eval guided *and* proved the fix.

## Common mistakes
- Checking only "is it cited?" — you must check the **value** against ground truth.
- One run, one easy case: no variance, no discrimination. Use reps + hard cases.
- Running the online eval in cloud CI: the gateway is local → it can't. Keep online local/nightly.
