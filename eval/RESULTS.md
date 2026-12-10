# Online eval results

Run: 2026-12-10 14:08 UTC · model tier: `tier-standard` (gateway) · 2 requests.
Grounding coverage = grounded core fields / (requests x 5). Tokens = total per request (gateway usage).

| Variant | Coverage | Required fields | Avg tokens |
|---------|---------:|:---------------:|-----------:|
| zero_shot | 100% | all | 7382 |
| few_shot | 100% | all | 7626 |

**Decision:** keep **zero_shot** (meets required fields at 7382 avg tokens, coverage 100%).

### zero_shot
| Request | Grounded | Tokens | Steps |
|---------|---------|-------:|------:|
| Carrefour | company, legal_entity, location, peril_exposure, sum_insured_normalized | 7387 | 6 |
| Danone | company, legal_entity, location, peril_exposure, sum_insured_normalized | 7377 | 6 |

### few_shot
| Request | Grounded | Tokens | Steps |
|---------|---------|-------:|------:|
| Carrefour | company, legal_entity, location, peril_exposure, sum_insured_normalized | 7596 | 6 |
| Danone | company, legal_entity, location, peril_exposure, sum_insured_normalized | 7657 | 6 |

