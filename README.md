# quote-assistant

**Project #2** · the first tool-calling **agent** that uses Project #1's
[`underwriting-data-tools`](https://github.com/KanmegneTabouguie/underwriting-data-tools) MCP
server. It turns a quote request into a **grounded, cited** QuoteContext an underwriter can act on.
It assembles and summarizes risk data; it does **not** price or decide.

Status: **MVP** (deterministic assembly loop + grounding, LangGraph orchestrator, LiteLLM + MCP +
Langfuse adapters, Streamlit demo). Live end-to-end integration (a running model + #1) is validated
by the planned opt-in online suite; the CI gate stays offline and deterministic.

## System design

![quote-assistant system design](docs/architecture.png)

**Hexagonal**: the domain and the `AssembleQuoteContext` use-case are pure and depend only on
**ports** (`LlmPort`, `ToolPort`, `TracePort`, `ClockPort`); LangGraph, LiteLLM, the MCP client and
Langfuse are **adapters**. Full view: [docs/architecture.md](docs/architecture.md). Regenerate the
diagram: `uv run --with diagrams python docs/architecture_diagram.py` (needs graphviz `dot`).

## Proof (real runs)

A live quote, assembled from real public sources, every field **cited** with its source and
timestamp (BAN, recherche-entreprises, Open-Meteo, Frankfurter):

![Streamlit: a grounded, cited QuoteContext from live sources](blog/public/proof/streamlit.png)

Measured token cost (`tiktoken o200k_base`): the optimization more than halved cost and let the
agent finish 5/5 fields within budget instead of stalling at 2/5:

![Token cost before/after, and per-tool minimization](blog/public/proof/tokens-card.png)

The deterministic core, tested without the framework:

![Offline test suite passing](blog/public/proof/eval-terminal.png)

## Quick start (clone, verify)

**Prerequisites:** Python 3.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/).
The core needs no API keys and no network.

```bash
git clone <this-repo> quote-assistant
cd quote-assistant
uv sync                      # create .venv + install deps
uv run pytest -q             # deterministic offline tests
uv run ruff check .          # lint
uv run mypy                  # type-check (strict)
```

## How it works (grounding first)

The agent runs a bounded **tool-calling loop** (Plan to CallTool to Observe to BudgetGuard to
Finalize). The key guarantee: the **QuoteContext is assembled by deterministic code** from tool
results, each field carrying a **citation**; the model only decides which tool to call next, so it
**cannot introduce a field that no tool returned**. Anything ungrounded is listed in `unresolved`.

## Layout (hexagonal)

```
src/quote_assistant/
  domain/         pure models + grounding rule (QuoteRequest, QuoteContext, Citation, Alert)
  application/    ports (LlmPort, ToolPort, TracePort, ClockPort) + the AssembleQuoteContext loop
  infrastructure/ adapters: LiteLLM (LlmPort), MCP stdio client (ToolPort), Langfuse (TracePort),
                  LangGraph orchestrator, system clock
  app.py          composition root (wires the adapters)
streamlit_app.py  local demo UI (optional `ui` extra)
```

## Run the demo (needs #1 reachable + a LiteLLM gateway)

```bash
cp .env.example .env     # point UNDERWRITING_MCP_CMD at #1 and set LITELLM_BASE_URL
uv run --extra ui streamlit run streamlit_app.py
```

## Docs (BMAD)

- [project-brief](docs/project-brief.md) · [prd](docs/prd.md) ([fr](docs/prd.fr.md)) ·
  [architecture](docs/architecture.md) ([fr](docs/architecture.fr.md)) ·
  [stories](docs/stories.md) ([fr](docs/stories.fr.md)) · [adr](docs/adr/)
- **Learning**: [docs/learning](docs/learning/index.md): concepts (MCP client, agent loop,
  grounding, injection boundary, FinOps, evaluation design) + mission records + exercises.

- **Evaluation**: a declarative benchmark ([evals/scenarios.yaml](evals/scenarios.yaml)) separated
  from the protocol ([evals/thresholds.yaml](evals/thresholds.yaml)). The scorer verifies the
  **actual outcome** (grounded values vs ground-truth SIREN/LEI/INSEE), not just that a citation
  exists. Offline it is a CI hard gate (`tests/test_eval.py`: grounding, value-correctness, honesty,
  injection, budget, tool-budget); `uv run pytest tests/test_eval.py -s` prints the scorecard.
  Online (real model) measures value-correctness + operational metrics (tool-call success, cost per
  successful task, escalation, consistency): see the dated [evals/RESULTS.md](evals/RESULTS.md)
  (`uv run python -m evals.online_eval`, local/opt-in).
- **FinOps**: measured token cost per quote: [bench/TOKENS.md](bench/TOKENS.md)
  (`uv run python bench/measure_tokens.py`).

Tests are **offline and deterministic** by design (recorded tool results, a scripted fake model), so
CI stays stable. Live/online testing is a planned opt-in suite.
