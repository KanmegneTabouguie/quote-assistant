# Online eval results (preliminary)

> **Preliminary.** Dated snapshot, not a universal verdict. Single model (`tier-standard`), 4 cases x 3 reps, live upstreams (variance). A firmer decision needs a larger/harder dataset and more reps. Metrics are descriptive, not statistically significant.

Run: 2026-12-10 14:50 UTC · 4 cases x 3 reps.
Coverage = grounded core fields / 5 (mean +/- std). Efficiency = grounded / model tool calls (lower = over-calling). Consistency = cases whose reps all agree.

| Variant | Required | Honesty | Coverage | Efficiency | Consistency | Avg tokens | Avg latency |
|---------|:--------:|:-------:|:--------:|:----------:|:-----------:|-----------:|------------:|
| zero_shot | 100% | 100% | 85% +/- 17% | 0.95 | 100% | 6585 | 9.2s |
| few_shot | 100% | 100% | 85% +/- 17% | 0.95 | 100% | 6778 | 8.1s |

**Decision:** quality is statistically equal across variants ((1.0, 1.0, 0.85, 1.0)); keep **zero_shot** on cost (6585 avg tokens).

### zero_shot (per case)
| Case | grounded sets across reps | tool calls | tokens |
|------|---------------------------|:----------:|-------:|
| clean_large | company, legal_entity, location, peril_exposure, sum_insured_normalized | 5.0 | 7360 |
| typo_company | company, location, peril_exposure, sum_insured_normalized | 5.0 | 7337 |
| no_company | location, peril_exposure, sum_insured_normalized | 3.0 | 4264 |
| foreign_company | company, legal_entity, location, peril_exposure, sum_insured_normalized | 5.0 | 7380 |

### few_shot (per case)
| Case | grounded sets across reps | tool calls | tokens |
|------|---------------------------|:----------:|-------:|
| clean_large | company, legal_entity, location, peril_exposure, sum_insured_normalized | 5.0 | 7550 |
| typo_company | company, location, peril_exposure, sum_insured_normalized | 5.0 | 7529 |
| no_company | location, peril_exposure, sum_insured_normalized | 3.0 | 4533 |
| foreign_company | company, legal_entity, location, peril_exposure, sum_insured_normalized | 5.0 | 7501 |

