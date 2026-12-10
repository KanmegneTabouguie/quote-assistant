# Concept — Choosing the right framework (justified, not by default)

**Goal:** pick the right layer for a solution and be able to **defend the choice** — the opposite of
"I used LangGraph because everyone does". Source: LangChain products page + the roadmap's own
"use the right layer" guidance.

## The ecosystem is layered (each layer is built on the one below)

| Layer | Tool | Problem it solves | Trigger to use it |
|------:|------|-------------------|-------------------|
| 0 | **Provider SDK** (Anthropic/OpenAI) + your own loop | call a model + tool-calling | simple, bounded loop; few tools |
| 1 | **LangGraph** (low-level runtime) | explicit graph, **durability, state persistence, human-in-the-loop, streaming**, cyclic/branching control | you need one of those (determinism, cycles, HITL, long-running) |
| 2 | **LangChain** (framework on LangGraph) | the **standard agent loop + middleware**, ready-made | you want the loop fast without wiring it |
| 3 | **Deep Agents SDK** (on LangGraph) | **planning, subagents, filesystem, long-horizon** multi-step | the agent plans/decomposes/delegates over a long task |
| 4 | **LangSmith Managed / Agent Server** | deployment/hosting | you want hosting without infra |
| x | **LangSmith** (cross-cutting) | tracing + eval | observability/eval (we use Langfuse + our own evals instead) |

**Non-LangChain to always weigh:** **CrewAI** (role-based collaborative crews, fast), LlamaIndex
(RAG-heavy), OpenAI Agents SDK, **Promptfoo/RAGAS** (eval), **n8n** (low-code automation/HITL),
**Dagster/Prefect** (data pipelines), **NATS** (events) — and **no framework at all**.

## The rubric (the actual skill)

**Pick the LOWEST layer that solves the problem. Climb one layer only when a concrete need forces
it — and write down which need. Always weigh the non-LangChain option and "no framework".**

Decision questions, in order:
1. Bounded simple loop? → **Layer 0** (SDK / plain loop).
2. Durability / HITL / streaming / cycles / deterministic control? → **LangGraph**.
3. Want the standard loop + middleware now? → **LangChain**.
4. Planning + subagents + long horizon + context/files? → **Deep Agents**.
5. **Multi-agent collaboration**? → LangGraph sub-graphs (control) **or CrewAI** (crews, fast) — the
   roadmap says *build both and compare* at #7; agents interoperate via **A2A**.
6. **RAG-heavy**? → LangChain retrieval **or LlamaIndex**; eval with **RAGAS**.
7. **Cross-system automation / human approval / schedules**? → **n8n** (not an agent framework).
8. **Data pipelines (ETL/embeddings/datasets, lineage, backfills)**? → **Dagster/Prefect** (not n8n).
9. **Observability/eval**? → Langfuse / Promptfoo / RAGAS / own harness — justify (lock-in, determinism).

## Mapping to the roadmap (justified pre-selection)

| Projects | Justified layer / framework | Trigger |
|----------|-----------------------------|---------|
| #1 (tools) | **No agent framework** — MCP server, modular monolith + hexagonal | it's a tool server, not an agent |
| #2 (single agent) | Layer 0 **suffices**; **LangGraph chosen** = labelled learning/roadmap-to-#7, plain loop kept as proof | no hard LangGraph need; explicit deliberate choice |
| #3 (ReAct/CoT/self-consistency) | **LangGraph** | reasoning **cycles** + memory + retries justify a graph |
| #4, #8 (Plan-and-Execute, sequential) | **LangGraph** | multi-step plan/execute, **deterministic** control flow |
| #5, #6 (Reflexion, Tree-of-Thoughts) | **LangGraph** | cyclic critique/branch-prune control |
| #7, #9, #12 (MAS) | **LangGraph + CrewAI (compare)**, **A2A** between agents | genuine **multi-agent orchestration** |
| #10, #11 (RAG) | **LangChain/LlamaIndex retrieval** + **RAGAS** eval; agent part minimal | retrieval, not orchestration |
| #13 (routing) | **LiteLLM** config (not a build) | alias + fallback chain |
| #14, #22 (eval/ops) | **Promptfoo/RAGAS + Langfuse** (+ MLflow) | evaluation/observability, not an agent |
| #15–#17 (fine-tuning) | **MLOps** (MLflow/DVC) + LoRA/QLoRA tooling | training, not agents |
| #18–#20 (full MAS) | **LangGraph/CrewAI + NATS (events) + n8n (HITL)** | MAS + event-driven + human approval |
| #21 (marketplace) | **A2A registry + MCP registry + FastAPI/Next.js** | cross-framework interop + multi-tenant |
| #23, #24 (guardrails, deploy) | guardrail starter / Presidio · Docker Compose + Traefik + Terraform | safety / deployment, not agents |

## How to justify (ADR template)

For any framework decision, fill:
- **Need / trigger** (which of 1–9 above)
- **Lowest layer that suffices** (the YAGNI default)
- **Climb? which concrete need forces it** (else don't climb)
- **Alternatives weighed** (non-LangChain + "no framework")
- **Cost accepted** (dependency, lock-in, complexity) vs **benefit**
- **Proof of mastery** (simpler alternative kept + equivalence test, as #2 did)

## The lesson
Mastery = **YAGNI by default + justified, labelled exceptions**. The layer you pick should be the
output of the rubric above, documented as an ADR — never a reflex.
