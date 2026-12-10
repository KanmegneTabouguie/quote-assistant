# Concept — LangGraph & the agent loop

**Where in the code:** `application/assemble.py` (plain loop) · `infrastructure/graph.py` (LangGraph) · ADR-0001.

## The agent loop
A tool-calling agent repeats: **Plan** (the model picks the next tool + args) → **CallTool** →
**Observe** (map the result) → **BudgetGuard** (stop if over the token cap) → back to Plan, until
the model says done or nothing can be grounded. It always has a bounded exit.

## Two implementations, one behaviour
- `AssembleQuoteContext` = the loop as **plain Python** (`while`). No framework.
- `LangGraphOrchestrator` = the same steps wired as a LangGraph **StateGraph** (nodes/edges, typed
  state). A test asserts the two produce the **same** result.

## The honest YAGNI point (important)
For a **single** agent with this simple loop, LangGraph is **not necessary** — the plain loop
suffices, and it is what the offline eval runs on. LangGraph is kept as a **deliberate, labelled
choice**: this is a learning project in a roadmap toward **multi-agent (#7)**, where its features
(sub-graphs, checkpointing, interrupts, streaming) earn their place. Keeping the plain loop as the
reference, with an equivalence test, is the proof that *you control the decision, not the framework*.

`temperature = 0` (ADR-0010) is set so tool selection — the only model-driven, non-deterministic
step — is reproducible.

## The engineering lesson
Mastery is not "always minimal" nor "always a framework". It is **YAGNI by default**, with any
deviation **justified, labelled, and the simpler alternative kept as proof**.
