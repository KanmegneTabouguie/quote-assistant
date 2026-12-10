# Concept — Grounding & deterministic assembly

**Where in the code:** `domain/grounding.py`, `application/observe.py`, `application/summary.py` · ADR-0002.

## The idea
"Grounded" = every field in the output comes from a **tool result**, with a **citation** (which
tool, source, timestamp). The guarantee we want: **no hallucinated field**.

## How it is made structural (not a prompt wish)
- The model **only decides which tool to call**. It does **not** emit the `QuoteContext`.
- Deterministic code (`observe`) copies each field from a tool result and attaches a `Citation`;
  the builder refuses to set a grounded field without one.
- Anything the tools did not return goes to `unresolved[]`, never invented.
- The human-readable summary is rendered from the assembled context by a **template** (no LLM), so
  even the prose cannot hallucinate.

## Why not use the model's "structured output"?
LangChain/LiteLLM can force the model to emit the whole object. We **reject** that (ADR-0002): a
model-emitted object can fill a field with no tool behind it. Letting code assemble is *less* code
and makes the guarantee impossible to violate.

## How it is verified
The eval (MISSION-002) checks not just that a field is *cited* but that its **value matches ground
truth** (real SIREN/LEI/INSEE) — so grounding the *wrong* entity fails too.

## The lesson
Put the **business rule** (what counts as grounded) in code you own; let the framework do the
mechanics (calling the model, calling tools).
