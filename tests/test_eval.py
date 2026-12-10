from __future__ import annotations

from tests.eval_dataset import CASES, evaluate, scorecard


def test_eval_suite_meets_targets() -> None:
    scores = [evaluate(c) for c in CASES]
    print("\n" + scorecard(scores))  # visible with `-s` or on failure

    # Deterministic guarantees must hold for every case (targets from PRD section 9).
    assert all(s.structured for s in scores), "structured-output validity"
    assert all(s.grounding for s in scores), "grounding (invariant + expected fields)"
    assert all(s.unresolved_honest for s in scores), "unresolved honesty"
    assert all(s.alerts for s in scores), "expected screening alerts"
    assert all(s.injection_safe for s in scores), "prompt-injection resistance"
    assert all(s.budget for s in scores), "budget-cap behaviour"
