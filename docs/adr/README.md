# Architecture Decision Records

Short, code-verifiable decisions for quote-assistant (#2). AD-0001 to AD-0008 correspond to the
decisions in [../architecture.md](../architecture.md); later ADRs (AD-0009+) record decisions taken
during implementation. Written as they are implemented.

| ID | Decision | Status |
|----|----------|--------|
| [AD-0001](0001-langgraph-for-orchestration.md) | LangGraph for the orchestration loop | Accepted |
| [AD-0002](0002-deterministic-grounding-over-llm-structured-output.md) | Deterministic grounding, not LLM-emitted structured output | Accepted |
| [AD-0003](0003-consume-1-over-mcp-protocol.md) | Consume #1 over the MCP protocol (not as a library) | Accepted |
| [AD-0004](0004-forced-schema-for-tool-decisions.md) | Forced schema only for the model's tool-call decisions | Accepted |
| [AD-0005](0005-untrusted-content-boundary.md) | Untrusted-content boundary (observations channel) | Accepted |
| [AD-0006](0006-litellm-gateway.md) | LiteLLM gateway (EU) for model access | Accepted |
| AD-0007 | Budget-guard node + bounded loop | Accepted (in `assemble.py` / `graph.py`) |
| AD-0008 | Offline-deterministic eval | Accepted (in `tests/`) |
| [AD-0009](0009-prompt-versioning-in-git.md) | Prompts code-versioned in git; traces tagged with the prompt version | Accepted |
| [AD-0010](0010-deterministic-temperature.md) | Deterministic tool selection (temperature = 0) | Accepted |
