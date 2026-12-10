# Online eval results (preliminary)

> **Preliminary.** Dated snapshot, not a universal verdict. Single model (`tier-standard`), 4 cases x 3 reps, live upstreams (variance). A firmer decision needs a larger/harder dataset and more reps. Metrics are descriptive, not statistically significant.

Run: 2026-12-10 14:40 UTC · 4 cases x 3 reps.
Coverage = grounded core fields / 5 (mean +/- std). Efficiency = grounded / model tool calls (lower = over-calling). Consistency = cases whose reps all agree.

| Variant | Required | Honesty | Coverage | Efficiency | Consistency | Avg tokens | Avg latency |
|---------|:--------:|:-------:|:--------:|:----------:|:-----------:|-----------:|------------:|
| zero_shot | 100% | 75% | 88% +/- 10% | 0.88 | 75% | 7228 | 10.3s |
| few_shot | 100% | 75% | 88% +/- 10% | 0.88 | 75% | 7507 | 9.0s |

**Decision:** quality is statistically equal across variants ((1.0, 0.75, 0.88, 0.75)); keep **zero_shot** on cost (7228 avg tokens).

### zero_shot (per case)
| Case | grounded sets across reps | tool calls | tokens |
|------|---------------------------|:----------:|-------:|
| clean_large | company, legal_entity, location, peril_exposure, sum_insured_normalized | 5.0 | 7418 |
| typo_company | company, location, peril_exposure, sum_insured_normalized | 5.0 | 7266 |
| no_company | company, location, peril_exposure, sum_insured_normalized | 5.0 | 6968 |
| foreign_company | company, legal_entity, location, peril_exposure, sum_insured_normalized / company, legal_entity, location, sum_insured_normalized | 5.0 | 7258 |

### few_shot (per case)
| Case | grounded sets across reps | tool calls | tokens |
|------|---------------------------|:----------:|-------:|
| clean_large | company, legal_entity, location, peril_exposure, sum_insured_normalized | 5.0 | 7644 |
| typo_company | company, location, peril_exposure, sum_insured_normalized | 5.0 | 7514 |
| no_company | company, location, peril_exposure, sum_insured_normalized | 5.0 | 7308 |
| foreign_company | company, legal_entity, location, peril_exposure, sum_insured_normalized / company, legal_entity, location, sum_insured_normalized | 5.0 | 7563 |

