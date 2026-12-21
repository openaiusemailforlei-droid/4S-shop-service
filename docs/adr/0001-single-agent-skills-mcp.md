# ADR 0001: Single Agent with Skills and MCP Tools

- Status: Accepted
- Decision: Use one orchestrated Agent Runtime with dynamically retrieved Skills and MCP tools.
- Skills express business capability, operating instructions, constraints, and tool dependencies.
- MCP tools perform bounded system operations and expose explicit input/output schemas.
- Workflows own durable multi-step business state, idempotency, compensation, and human approval.
- Capability discovery and schema loading are progressive; do not send the full registry to the LLM on every turn.
- Authorization and policy checks are enforced outside the LLM before every tool execution.
