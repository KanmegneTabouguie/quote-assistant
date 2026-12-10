# MISSION-002 — Exercises (self-test)

## Beginner — add a ground-truth scenario
Add a scenario to `evals/scenarios.yaml` for a known French company (real SIREN/LEI), with an
`environment` returning those values and `expected.values` asserting them.
- **Acceptance:** `uv run pytest tests/test_eval.py -s` shows your scenario with `value: ok`;
  deliberately put a **wrong** SIREN in `expected.values` and confirm it turns `FAIL` (proves the
  check is real), then fix it.

## Intermediate — add a new scorer/metric
Add an "abstention" scenario (no company) and confirm `honesty` is enforced; then add a metric to
the online eval (e.g. average tool calls per run) and surface it in `RESULTS.md`.
- **Acceptance:** offline gate stays green; the online report prints your new metric.

## Advanced — reproduce the rigor loop
Temporarily revert the honesty fix (offer `lookup_company` even with no company hint). Run the
online eval and observe honesty drop. Then re-apply the fix and show honesty return to 100%,
explaining in one paragraph why the harder dataset caught what the easy one hid.
- **Acceptance:** a before/after `RESULTS.md` diff on honesty + a written explanation.

When the Beginner exercise passes (incl. the deliberate-wrong-value FAIL), update
[progress.md](../../progress.md): evaluation "Practised → Owns".
