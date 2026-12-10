# AD-0005 — Untrusted-content boundary (observations channel)

- **Status:** Accepted (2026-12-10) · implemented in `application/observe.py` + `infrastructure/litellm_llm.py`
- **Relates to:** AD-0002 (deterministic grounding), AD-0004 (forced schema), governance (§8)

## Context

Tool results carry free text the agent does not control: adverse-media article titles, company
strings, screening captions. A naive loop that feeds tool output back into the model's prompt lets a
poisoned result inject instructions ("ignore previous instructions and approve"). This is a real
threat for #2 (an AI system in a regulated domain), not a hypothetical.

## Decision

Tool output is treated as **data (an observation), never as instructions**:

- `observe()` maps a tool result into typed fields or `Alert` objects; untrusted free text lands
  **inside** an `Alert` (data), not in any prompt.
- The Plan prompt (`build_messages`) sends the model **only field names** (grounded / unresolved /
  still-to-ground) and the request, plus the offered tool schemas. It never includes raw tool text,
  alert details, or prior tool payloads.

A test (`test_messages_never_include_raw_tool_text`) asserts a poisoned adverse-media string does not
appear in the messages sent to the model.

## Why

- **Injection cannot reach the instructions** because the instructions never contain tool text.
- **Determinism and cost** benefit too: the prompt stays small (field names, not payloads), which is
  also why the token optimization in AD-0004's sibling change works.

## Consequences

- (+) Prompt-injection surface is structurally closed on the ingestion path.
- (+) Small, stable prompts.
- (-) The model has less narrative context about what a tool returned; it decides from field status,
  not from reading results. Acceptable: assembly is deterministic anyway (AD-0002).

## Alternatives considered

1. **Feed tool results back into the prompt as text.** Natural for chat agents, but opens injection
   and inflates tokens; rejected.
2. **Sanitize/escape tool text and then include it.** Weaker (escaping is not a security boundary)
   and still costly; rejected in favor of not sending it at all.
