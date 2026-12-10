# Online eval results (preliminary)

> **Preliminary.** Dated snapshot, not a universal verdict. Single model (`tier-premium`, temperature 0.0), 3 online scenarios x 3 reps, live upstreams (variance).

Run: 2026-12-10 15:44 UTC

| Metric | Value |
|--------|------:|
| Required-fields rate | 100% |
| **Value-correctness** (vs ground truth) | 100% (on 6 runs with known truth) |
| Honesty rate | 100% |
| Coverage | 87% +/- 19% |
| Tool-call success rate | 100% |
| Function-call valid-name rate | 100% (schema-constrained) |
| Function-call valid-argument rate | 100% (0 rejected of 39) |
| Consistency | 100% |
| Escalation rate (runs with alerts) | 0% |
| Cost per successful task | 6480 tokens |
| Avg latency | 10.3s |

## Per scenario
| Scenario | grounded sets across reps | value | tokens |
|----------|---------------------------|:-----:|-------:|
| clean_large | company, legal_entity, location, peril_exposure, sum_insured_normalized | ok | 7432 |
| foreign_currency | company, legal_entity, location, peril_exposure, sum_insured_normalized | ok | 7421 |
| no_company | location, peril_exposure, sum_insured_normalized | n/a | 4586 |
