# AD-0009 — Prompts code-versioned in git, traces tagged with the prompt version

- **Status:** Accepted (2026-12-10) · implemented in `infrastructure/litellm_llm.py` + the orchestrators
- **Relates to:** AD-0005 (untrusted-content boundary), AD-0006 (LiteLLM gateway), governance (§8)

## Context

The agent's prompt (`_SYSTEM`, the few-shot example, `build_messages`) drives tool selection and
carries a security property (the untrusted-content boundary, AD-0005). Langfuse also offers **Prompt
Management**: store prompts in Langfuse, fetch them at runtime, version/label them, and let
non-engineers edit without a deploy. We had to decide where prompts live.

## Decision

Keep prompts **code-versioned in git** (the source of truth). Do **not** use Langfuse prompt
management at runtime. To keep runs attributable, tag every Langfuse trace with a **prompt identity**
(`prompt_version` label + a `prompt_hash` of the actual prompt text + `few_shot`), emitted as a
`prompt` event at the start of each run. `LiteLLMLlm.prompt_identity()` produces it; the orchestrators
emit it if the LLM exposes it.

## Why

- **Review + CI.** The prompt changes through a PR and the offline eval gate, not live in a UI; it
  is a security-relevant artifact (AD-0005), so it belongs under code review.
- **Auditability (AI Act).** The prompt version is a git commit; the `prompt_hash` on each trace ties
  a run to the exact prompt text it used, so eval results and incidents are attributable.
- **No runtime coupling.** The agent does not depend on Langfuse being reachable to fetch a prompt
  (no cache/fallback machinery needed); Langfuse stays a pure tracing sink.

## Consequences

- (+) Prompt changes are reviewed, tested, and traceable; traces are attributable to a prompt hash.
- (+) Langfuse remains optional (no-op when unset) with no added failure mode.
- (-) No live prompt edits / non-engineer iteration; a prompt change needs a deploy. Acceptable for a
  regulated, determinism-first component.

## Alternatives considered

1. **Langfuse Prompt Management at runtime** (`get_prompt(...)`). Rejected for #2: moves a
   security-relevant artifact out of git review and adds a runtime dependency (needs a cache/fallback).
   A better fit for a product-owned, frequently-changing prompt; can be revisited per project.
2. **Nothing (prompts in code, no trace tag).** Rejected: loses run-to-prompt attribution, which is
   the cheap, high-value half of prompt management.
