# Progress tracker

Levels change **only** when evidence justifies it (a passed exercise/assessment in a throwaway
environment), not by reading a solution. "Exposed" = seen it built here; "Practised" = reproduced
alone; "Owns" = passed an independent assessment on a different target.

| Skill | Level | Evidence |
|-------|-------|----------|
| MCP client (stdio, tool discovery, async-to-sync) | Exposed | Built in MISSION-001, live-verified; **not yet** self-reproduced |
| Tool-calling agent loop (plan/call/observe) | Exposed | Built + runs live; **not yet** written from scratch alone |
| LangGraph orchestration | Exposed | Adapter built + equivalence-tested; **not yet** authored a graph unaided |
| Grounding / deterministic assembly (no hallucination) | Exposed | Core of MISSION-001; understood the code-vs-LLM trade-off (AD-0002) |
| Prompt-injection boundary | Exposed | Observations channel built + tested; **not yet** designed one unaided |
| LiteLLM gateway + token budget (FinOps) | Exposed | Wired + measured; **not yet** configured a gateway alias alone |
| **Agent evaluation design** | Practised | Designed benchmark + protocol + independent verification + hard gates (MISSION-002); re-decided model/prompt on the benchmark |
| Model/prompt decisions on a domain benchmark | Exposed | Sonnet chosen + validated; zero/few-shot compared; **not yet** run unaided |

**Next proof points:**
- Reproduce the [MISSION-001](missions/MISSION-001/exercises.md) Beginner exercise (wire a 2-tool agent) in a throwaway folder → MCP/loop "Exposed → Practised".
- Add a new scenario to [MISSION-002](missions/MISSION-002/exercises.md) with its own ground-truth check → evaluation "Practised → Owns".
