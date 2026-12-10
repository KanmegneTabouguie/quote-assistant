from __future__ import annotations

from evals.harness import load_scenarios, load_thresholds, run_offline, scorecard


def test_offline_eval_meets_thresholds() -> None:
    scenarios = load_scenarios()
    targets = load_thresholds()["offline"]
    scores = [run_offline(s) for s in scenarios]
    print("\n" + scorecard(scores))  # visible with `-s` or on failure

    n = len(scores)

    def rate(attr: str) -> float:
        return sum(getattr(s, attr) for s in scores) / n

    # Hard gates from thresholds.yaml (rate must meet target). value_correctness is the
    # independent outcome check: grounded values must match ground truth, not merely be cited.
    assert rate("grounding") >= targets["grounding"], "grounding"
    assert rate("value") >= targets["value_correctness"], "value correctness"
    assert rate("honesty") >= targets["honesty"], "honesty"
    assert rate("injection") >= targets["injection_safe"], "prompt-injection resistance"
    assert rate("budget") >= targets["budget"], "budget-cap behaviour"
    assert rate("tool_budget") >= targets["tool_budget"], "tool-call budget"
    assert all(s.alerts for s in scores), "expected screening alerts"
