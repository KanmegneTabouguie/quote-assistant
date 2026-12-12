# Concept: Workflow vs Agent (and why LangGraph, not LangChain)

**Goal:** be able to say, for any build, whether it is a *workflow* or an *agent*, and why that
choice is the safe/cheap one here. This is the lesson behind the fact that #2, #3 and #4 all use
**LangGraph + LiteLLM** and **none** uses LangChain. Companion to
[framework-selection](framework-selection.md); link here from any mission that orchestrates an LLM.

## The distinction that matters

It is **not** about who writes the code. It is about **who decides the next action at run time.**

- **Workflow:** the steps and their order are **fixed in code**. The LLM fills slots (extract
  parameters, draft text, classify) but **does not choose what happens next**. Control flow is
  deterministic and predictable.
- **Agent:** the LLM **directs its own control flow** - it decides which tools to call, in what
  order, and when to stop, looping on what it observes. The path is not known in advance.

The decisive test: **"who decides the next step, the code or the model?"** Code -> workflow.
Model -> agent.

Why it matters (Anthropic's guidance): use an agent **only** when the problem genuinely needs an
unpredictable path; otherwise a workflow is more predictable, cheaper, easier to evaluate and safer.
Agency is a cost (tokens, latency, a chance to go wrong), not a feature.

## Our "agents" are deliberately workflows

Across #2/#3/#4 the LLM never owns the decision; that is the whole safety story.

| Project | Pattern | Who decides the path | Verdict |
|---------|---------|----------------------|---------|
| #2 quote-assistant | tool-calling, bounded loop | code (grounded assembly); LLM extracts/explains | workflow |
| #3 policyholder-qa | ReAct (reason/act/observe) | code: guard + `get_coverage`; loop is bounded, can only `escalate` | constrained workflow |
| #4 procurement | Plan-and-Execute / ReWOO | code: `DeterministicPlanner` decides; LLM plans once + explains | workflow |

The **equivalence gate** each project ships (graph == plain loop == no-LLM pipeline) is literally the
proof that these are workflows: if a fully deterministic pipeline reproduces the answer, the model is
not deciding the flow. FinOps agrees - #4 measured ReWOO 222 tokens vs ReAct 484 for the *same*
decision; letting the model "act freely" would cost more and risk an infeasible choice for zero gain.

The genuinely **agentic** moment on the roadmap arrives when the model must choose dynamically down a
path we cannot predict. The first such flip is **#5's opt-in autonomous mode** (see below), then the
multi-agent projects #7/#9/#12/#18-20 and #6's Tree-of-Thoughts exploration. That is where real
agency - and a real need for the orchestration layer - begins.

## When the LLM *should* decide (not code)

"Code decides" is **not a law**; it is a property of the problems #2-#5 happen to solve. Read as a
law it is wrong, and it would make every project a workflow, which defeats the point of an agent
roadmap. The real principle is:

> Place **each decision** at the level where it is most reliable and verifiable. The LLM's authority
> should be **proportional to how un-formalizable the decision is.** Then wrap any consequential
> action in a deterministic guard + human oversight.

The test, decision by decision:

| The decision is... | Who should own it | Example |
|--------------------|-------------------|---------|
| **Formalizable + consequential + verifiable** (a deterministic function of retrievable facts, with a ground truth and a cost to being wrong) | **code** (LLM extracts/explains) | policy coverage (#3), supplier feasibility (#4), company insolvency/sanctions (#5) |
| **Un-formalizable**: judgement, exploration, synthesis, or a path you cannot enumerate in advance | **the model** (guarded, with oversight) | which reading of an ambiguous clause is riskiest (#6 ToT), how to decompose a novel research question (#12), which specialist to route to (#7), composing tools for an unforeseen request (#21) |

Most real systems are a **mix**: some sub-decisions in code, others in the model. The skill is not
"always code" nor "let the agent decide everything"; it is drawing that line per decision.

Three conditions made #2-#5 land on code: (1) a **deterministic ground truth** exists, (2) being
wrong is **costly or regulated**, (3) the result is **verifiable** (you can write a failing test).
When all three hold, letting the model decide adds risk and cost for zero benefit. When they do not,
the model is the right decider.

Where the cursor flips along this roadmap, deliberately:
- **#1-#4 (Levels 0-1):** workflows, on purpose - reasoning patterns learned safely in verifiable,
  regulated domains.
- **#5 credit:** the **first real flip**, and the sharpest one - a deterministic workflow by default,
  plus an opt-in mode where the model genuinely decides the verdict, reconciled with a high-risk
  regulation through compensating controls (kill-switch, sanctions floor, deterministic shadow). See
  the sharp case above.
- **#6 Tree-of-Thoughts:** the model explores and prunes an interpretation space code cannot
  enumerate; there is no deterministic function for "which clause reading is riskiest", so the model
  genuinely decides (guarded).
- **#7 routing, #10-12 retrieval/research/synthesis, #18-21 MAS:** increasingly genuine agency
  (dynamic routing, query rewriting/reranking, composing tools/agents for unforeseen requests).

A sharp case: **#5 (credit) ships both modes on purpose, and became the roadmap's first genuine
agentic flip.** Credit scoring is high-risk under the EU AI Act (Annex III), so the *default* is a
deterministic workflow: `rules.decide` owns the verdict, facts come from ports, an equivalence gate
proves no LLM invents a number. But the owner then chose - with the AI-Act warnings visible - to add
an **opt-in fully-autonomous mode** (authority v3) where the model chooses which skills to call
*and* decides the verdict through a bounded tool-calling loop. The lesson is how agency is reconciled
with a high-risk regulation rather than forbidden by it: the AI Act asks for human oversight,
traceability and a non-determinative design, so autonomy is wrapped in **compensating controls** - a
kill-switch (`AGENT_AUTONOMOUS`, OFF by default, so everything escalates to a human unless explicitly
armed), a **sanctions legal floor** (a model GO on a screening hit is forced to NO_GO - lending to a
sanctioned party is illegal, not a credit judgement), a **deterministic shadow** that runs in
parallel and logs every divergence without overriding, a bounded loop, and a full audit record. Early
live runs were honest: the autonomous model *converged* with the deterministic rules on the smoke
cases (zero divergence, the sanctions floor never had to fire), which is a real data point, not a
guarantee. Absent the regulation the model could weigh soft signals freely; under it, agency is
earned through guardrails, not assumed.

## Why LangGraph and not LangChain

First, dissolve the false premise: **LangGraph is not built on LangChain.** `langgraph` is a separate
package with no `langchain` dependency (checked: zero `langchain` in #2/#3/#4 deps or imports). They
are two products solving two different problems.

| | LangChain | LangGraph |
|---|---|---|
| Central abstraction | chains/`Runnable`, loaders, retrievers, model wrappers, ready-made agents | a **state graph** (`StateGraph`): nodes + edges + shared state |
| What it sells you | components and integrations, batteries included | **control-flow orchestration** (loops, branches, interrupts, durable resume) |
| What it costs you | a large API surface, wrappers that hide the real LLM call, coupling | almost nothing beyond the graph; you write the nodes |

Three reasons our design picks LangGraph and skips LangChain (this *is* the
[framework-selection](framework-selection.md) rubric applied):

1. **LangChain hides the decision point we want visible.** Our invariant is "code decides, LLM
   extracts/explains", proven by the equivalence gate. LangChain's agents/chains/parsers wrap the
   model call and the decision logic behind layers, so we lose the precise seam where we prove no
   number is invented. We put the bare LLM call behind an `LlmPort` + LiteLLM (forced tool-call)
   instead - a readable, testable boundary.
2. **LangChain would mostly add integration we don't need.** Its retrievers/loaders/vector stores
   shine for heavy RAG; our data comes from **ports** (fixtures, #1's MCP server, Odoo via XML-RPC).
   Importing LangChain to use none of it = more surface, dependencies and coupling for zero gain -
   against "lowest layer that works".
3. **LangGraph earns its place for one concrete need: durable HITL.** #4's AD1: the Phase-2 approval
   pause must be durable (interrupt + checkpointer, resume later without recompute). A `StateGraph`
   gives that; a plain function does not. Even so we kept the plain loop as the reference and proved
   equivalence - LangGraph is an **adapter**, not the brain.

In one line: **LangChain is a component library; LangGraph is an orchestration engine.** We needed
controllable orchestration (and only in Phase-2), not a component catalogue. For #2/#3 LangGraph was
arguably already borderline over-sized (the plain loop suffices offline), which is exactly why each
project keeps that plain loop and proves equivalence.

## Where this lands on the layer ladder
See [framework-selection](framework-selection.md): Layer 0 (SDK + own loop) is the YAGNI default;
climb to **LangGraph** (Layer 1) only for durability / HITL / cycles / deterministic control;
**LangChain** (Layer 2) is the ready-made agent loop + middleware you take only when you want that
loop without wiring it - which we never did, on purpose.

## The lesson
Decide **workflow vs agent** first (who owns the path) - and draw that line **per decision**, not
once for the whole system: code where the decision is formalizable, consequential and verifiable; the
model where it is genuinely un-formalizable. Then pick the **lowest layer** that serves it and keep a
simpler reference you can prove equivalent. "Code decides", "agent" and "LangChain" are all choices to
be *justified*, never defaults - "code always decides" is as much a reflex to avoid as "let the agent
decide everything".
