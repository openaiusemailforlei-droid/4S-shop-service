# 4S Shop Enterprise Agent Platform

## Architecture boundaries
- One Agent Runtime owns the conversation and tool-use loop. It is not a collection of autonomous agents.
- Skills are versioned business procedures, dependencies and tool-use instructions.
- MCP Tools are atomic capabilities exposed by independently governed business-system servers.
- Workflow is durable business state, approvals, retries and compensation; it is not a prompt.
- RAG provides grounded policy, vehicle and technical knowledge. DMS/CRM/ERP remain systems of record.

## Request path
Authenticated principal -> permission-filtered Skill retrieval -> dependency-aware Skill loading -> tenant/domain RAG
-> LLM function selection -> server-side JSON Schema and policy validation -> MCP Streamable HTTP call
-> result validation -> LLM synthesis. Tool calls are bounded and persisted with task/audit metadata.

## Security boundaries
Actor identity is injected by trusted authentication middleware. Development identity headers are disabled
by default. Tenant/dealership/user scope is carried as server-generated MCP metadata. MCP servers must
validate that metadata against their own trust boundary. Registry endpoints require a separate admin token.
All side-effecting Tools are currently blocked until durable idempotency, approvals and confirmation execution
are integrated. Never trust model-generated identity, permissions, price, stock, warranty or financial facts.

## Retrieval
Skill and knowledge retrieval currently use PostgreSQL FTS and substring matching with domain and permission
filters. Knowledge chunks are tenant scoped. pgvector embedding storage is provisioned, but embedding
generation, dense retrieval, RRF and reranking are not enabled. Do not represent this as complete Hybrid Search.

## External systems
MCP endpoints are registered by administrators. The current client supports Streamable HTTP JSON-RPC.
DMS/CRM/ERP contracts, OAuth/secret injection, network egress allowlists and business rules must be supplied
by each deployment. No mock transaction is treated as real.

## Database
Apply schema.sql, then 0002_skill_registry.sql, then 0003_runtime_platform.sql. Existing persistent volumes
must be migrated explicitly; do not delete volumes to force initialization scripts to rerun.
