# Phase 1 — Foundation

## Scope
This phase establishes the executable HTTP service, environment-based configuration, PostgreSQL connectivity, initial registry schema boundaries, and a minimal automated test.

## Runtime boundaries
- FastAPI is the HTTP composition root.
- Pydantic Settings loads configuration from environment variables and an optional local .env file.
- SQLAlchemy async engine owns database connectivity.
- The health endpoint exposes liveness independently from database readiness.
- Registry schemas are separated from IAM, agent state, knowledge, workflow, and audit schemas.

## Next increments
1. Add structured logging, correlation IDs, and a stable error response contract.
2. Add migrations and repository/service boundaries for Skill Registry.
3. Add Tool Registry and MCP client lifecycle.
4. Add single-agent planning and execution state machine.
5. Add hybrid skill retrieval (PostgreSQL FTS + pgvector + RRF + reranker).

## Security baseline
Never trust tenant, dealership, user, role, or permission values supplied in natural-language prompts. Populate them from authenticated server-side identity context. Do not store secrets in source control.
