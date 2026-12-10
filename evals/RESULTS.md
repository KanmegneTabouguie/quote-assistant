# Online eval results (preliminary)

> **Preliminary.** Dated snapshot, not a universal verdict. Single model (`tier-standard`, temperature 0.0), 3 online scenarios x 3 reps, live upstreams (variance).

Run: 2026-12-10 15:17 UTC

| Metric | Value |
|--------|------:|
| Required-fields rate | 100% |
| **Value-correctness** (vs ground truth) | 100% (on 6 runs with known truth) |
| Honesty rate | 100% |
| Coverage | 87% +/- 19% |
| Tool-call success rate | 100% |
| Consistency | 100% |
| Escalation rate (runs with alerts) | 0% |
| Cost per successful task | 6330 tokens |
| Avg latency | 8.8s |

## Per scenario
| Scenario | grounded sets across reps | value | tokens |
|----------|---------------------------|:-----:|-------:|
| clean_large | company, legal_entity, location, peril_exposure, sum_insured_normalized | ok | 7348 |
| foreign_currency | company, legal_entity, location, peril_exposure, sum_insured_normalized | ok | 7377 |
| no_company | location, peril_exposure, sum_insured_normalized | n/a | 4264 |
