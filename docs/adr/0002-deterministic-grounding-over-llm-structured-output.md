# AD-0002 — Deterministic grounding, not LLM-emitted structured output

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0001 (LangGraph orchestration), AD-0004 (forced schema for tool-call
  decisions), AD-0005 (untrusted-content boundary), AD-0008 (offline eval)

## Context

The agent assembles a `QuoteContext` from the #1 tools for underwriting assistance, a domain the
AI Act treats as high-risk. The hard requirement is a **grounded, cited** result: every populated
field must come from a tool result, nothing hallucinated, and the whole thing must be auditable and
testable deterministically (offline, no token cost).

The LLM ecosystem offers a tempting shortcut: LangChain / LiteLLM **structured output**
(`with_structured_output`, output parsers) lets the model emit a Pydantic object directly. One call,
a few lines, and you "have" a `QuoteContext`.

## Decision

The model does **not** emit the `QuoteContext`. Instead:

1. The model only decides **which tool to call next** (an action schema, AD-0004).
2. Deterministic domain code (`application/observe.py`) copies each field **from a tool result** and
   attaches a `Citation` (tool, source, fetched_at). The builder (`domain/grounding.py`) enforces the
   invariant: a grounded field cannot be set without a citation.
3. Anything the tools did not return goes to `unresolved[]`, never invented.
4. The human-readable summary is rendered from the assembled context by a **template**, no LLM.

In short: the framework orchestrates and talks to the model; **our code owns the business rule**.

## Why

- **No-hallucination becomes structural, not a prompt wish.** If the model emitted the context, it
  could fill a field with no tool behind it. With code-assembly, that path does not exist.
- **Auditability.** Every field carries its provenance; a reviewer (or the AI Act file) can trace it.
- **Deterministic offline eval (AD-0008).** The same assembly runs on recorded tool results with a
  scripted fake model: 13 tests in well under a second, zero tokens, stable CI.
- **Framework independence.** The grounding rule lives behind ports; swapping the orchestrator does
  not touch it.
- **Less code, not more.** The mapping is ~60 lines. Delegating it to the model would add prompt
  engineering, retries, and an eval suite just to trust the output.

## Consequences

- (+) The guarantee that defines the product (grounded, cited, auditable) is enforced by code.
- (+) Cheap, fast, deterministic tests; no provider dependency for the core.
- (-) The model cannot freely "interpret" or merge fields. Where selection among several tool
  records is needed, the model may propose the choice, but code still enforces the citation.
- (-) Each tool needs an explicit mapping in `observe.py` (a small, deliberate cost).

## Alternatives considered

1. **LangChain `with_structured_output` (model emits the QuoteContext).** Rejected: reintroduces
   hallucination, weak auditability, needs its own eval to be trusted. It optimizes for demo speed,
   not for a regulated, grounded result.
2. **High-level LangChain agent (`AgentExecutor`).** Rejected: hides the loop, weakening control over
   the untrusted-content boundary (AD-0005), per-node tracing, and the budget guard (AD-0007). We use
   LangGraph (AD-0001) at a lower level for exactly that control.
