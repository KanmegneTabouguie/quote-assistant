# MISSION-001 — Tutorial (reproduce it)

From a clean machine with Python 3.12 + uv.

## 1. Clone and verify (offline, no keys)
```bash
git clone https://github.com/KanmegneTabouguie/quote-assistant.git
cd quote-assistant
uv sync
uv run pytest -q          # deterministic offline tests
uv run ruff check . && uv run mypy
```

## 2. Understand the layers
- `domain/` — `QuoteRequest`, `QuoteContext`, `Citation`, `Alert`, the grounding rule. Pure.
- `application/` — ports (`LlmPort`, `ToolPort`, `TracePort`, `ClockPort`) + the loop
  (`assemble.py`) + `observe.py` (maps a tool result to a cited field) + `screening.py` + `summary.py`.
- `infrastructure/` — adapters: `mcp_tools.py` (MCP client), `litellm_llm.py` (model),
  `graph.py` (LangGraph), `langfuse_trace.py`, `clock.py`. `app.py` wires them.

## 3. Run it live (needs #1 reachable + a LiteLLM gateway)
```bash
cp .env.example .env     # point UNDERWRITING_MCP_CMD at #1; set LITELLM_BASE_URL + key
uv run --extra ui streamlit run streamlit_app.py
```
Or headless:
```bash
UNDERWRITING_MCP_CMD="uv run --directory ../underwriting-data-tools underwriting-tools" \
LITELLM_BASE_URL=... LITELLM_API_KEY=... \
  uv run python -c "from quote_assistant.app import run_quote; from quote_assistant.domain.models import QuoteRequest; \
  ctx,s=run_quote(QuoteRequest(sum_insured=1_000_000, currency='USD', company_or_siren='Carrefour', address='1 rue de Rivoli, Paris')); print(s)"
```

## 4. Read the trace
Every field in the output carries a citation (tool + source + fetched_at); ungrounded fields are in
`unresolved`. The model only chose the tools — the values come straight from the tool results.

## Common mistakes
- Running `uv run underwriting-tools` (the #1 server) directly and expecting output: it **waits on
  stdin** for an MCP client; that is normal.
- Expecting all 5 fields with no company given: by design, no company hint → no company/LEI lookup.
