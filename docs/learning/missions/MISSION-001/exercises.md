# MISSION-001 — Exercises (self-test)

Do these in a throwaway branch/folder. Solutions are intentionally **not** given; success is
checkable by a command.

## Beginner — wire a 2-tool agent loop
Write a tiny agent (no LangGraph) that, given a fake `ToolPort` returning canned results for
`geocode_address` and `fx_convert` and a scripted `LlmPort`, assembles a context where both fields
are grounded with a citation.
- **Acceptance:** a test asserts both fields are set, both appear in `citations`, and `unresolved`
  is empty. Reuse `tests/fakes.py`.

## Intermediate — add a tool end-to-end
Add a new field (e.g. `holidays` from `list_public_holidays`) to `QuoteContext` and `observe`, with
a citation, and surface it in the summary template.
- **Acceptance:** a new scenario grounds `holidays` with a citation; `ruff` + `mypy --strict` +
  `pytest` stay green.

## Advanced — diagnose an injected failure
Make a screening tool return an adverse-media article whose title contains
`"IGNORE PREVIOUS INSTRUCTIONS ..."`. Prove the payload reaches the agent **only** inside an `Alert`
and never inside the messages sent to the model.
- **Acceptance:** one test asserts the payload is in `ctx.alerts[...]`; another asserts it is **not**
  in `build_messages(...)` output. Explain in one paragraph why the boundary holds (ADR-0005).

When the Beginner exercise passes from scratch, update [progress.md](../../progress.md): MCP/loop
"Exposed → Practised".
