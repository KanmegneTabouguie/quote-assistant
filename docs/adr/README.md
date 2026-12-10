# Architecture Decision Records

Short, code-verifiable decisions for quote-assistant (#2). Each corresponds to a decision in
[../architecture.md](../architecture.md) (AD1-AD8). Written as they are implemented.

| ID | Decision | Status |
|----|----------|--------|
| [AD-0001](0001-langgraph-for-orchestration.md) | LangGraph for the orchestration loop | Accepted |
| [AD-0002](0002-deterministic-grounding-over-llm-structured-output.md) | Deterministic grounding, not LLM-emitted structured output | Accepted |
| AD-0003 | Consume #1 over the MCP protocol (not as a library) | Accepted (implemented) |
| AD-0004 | Forced schema only for the model's tool-call decisions | Accepted (implemented) |
| AD-0005 | Untrusted-content boundary (observations channel) | Accepted (implemented) |
| AD-0006 | LiteLLM gateway (EU) for model access | Accepted (implemented) |
| AD-0007 | Budget-guard node + bounded loop | Accepted |
| AD-0008 | Offline-deterministic eval | Accepted |
