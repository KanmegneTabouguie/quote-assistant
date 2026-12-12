# Learning: quote-assistant (Project #2)

Execution-as-teaching knowledge base. Each mission builds something real **and** leaves docs so you
can reproduce, explain and extend it without an agent. #2 is the first **tool-calling agent** of the
roadmap; #1 (`underwriting-data-tools`) built the tools it consumes.

## Missions
| ID | Title | Status |
|----|-------|--------|
| [MISSION-001](missions/MISSION-001/mission.md) | Build the tool-calling agent MVP (MCP client + loop + grounding) | done (live-verified) |
| [MISSION-002](missions/MISSION-002/mission.md) | Build the evaluation system (benchmark + independent verification) | done (CI gate + online) |
| [MISSION-003](missions/MISSION-003/mission.md) | Model & prompt decisions (Sonnet, temperature, versioning) | done (benchmark-justified) |

## Concepts (write-once, reused across missions)
- [MCP client & tool calling](concepts/mcp-client-and-tool-calling.md): stdio, discovery, async-to-sync bridge
- [LangGraph & the agent loop](concepts/langgraph-and-the-agent-loop.md): StateGraph vs plain loop, YAGNI
- [Grounding & deterministic assembly](concepts/grounding-and-deterministic-assembly.md): no-hallucination by construction
- [Prompt injection & untrusted content](concepts/prompt-injection-and-untrusted-content.md): the observations boundary
- [LiteLLM gateway & FinOps](concepts/litellm-gateway-and-finops.md): aliases, token budget, model choice
- [Agent evaluation design](concepts/agent-evaluation-design.md): benchmark vs protocol, outcome verification
- [Framework selection](concepts/framework-selection.md): the layered rubric + roadmap mapping (justified, not default)
- [Workflow vs Agent (and why LangGraph, not LangChain)](concepts/workflow-vs-agent.md): who owns the path at run time; the canonical cross-project lesson reused by #3 and #4

**Transversal concepts reused from Project #1** (not duplicated):
[uv & pyproject](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/learning/concepts/uv-and-pyproject.md) ·
[src-layout & strict tooling](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/learning/concepts/src-layout-and-strict-tooling.md) ·
[CI with GitHub Actions](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/learning/concepts/ci-github-actions.md).

## Progress
See [progress.md](progress.md).

## Decisions
Architecture decisions are recorded as ADRs in [../adr/](../adr/) (AD-0001..AD-0010); the mission
`decisions` sections link to them rather than duplicating.
