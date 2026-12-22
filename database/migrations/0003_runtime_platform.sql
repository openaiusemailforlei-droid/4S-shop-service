CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE registry.mcp_server
  ADD COLUMN IF NOT EXISTS auth_reference TEXT,
  ADD COLUMN IF NOT EXISTS config JSONB NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE registry.tool_definition
  ADD COLUMN IF NOT EXISTS required_permissions TEXT[] NOT NULL DEFAULT '{}',
  ADD COLUMN IF NOT EXISTS timeout_seconds INTEGER NOT NULL DEFAULT 30,
  ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 1;

CREATE INDEX IF NOT EXISTS ix_skill_search_fts ON registry.skill_definition
  USING GIN (to_tsvector('simple'::regconfig, coalesce(name,'') || ' ' || coalesce(description,'')));
CREATE INDEX IF NOT EXISTS ix_skill_keywords_gin
  ON registry.skill_definition USING GIN (keywords);
CREATE INDEX IF NOT EXISTS ix_tool_status_key ON registry.tool_definition(status, tool_key);

CREATE TABLE IF NOT EXISTS agent.agent_task (
  task_id UUID PRIMARY KEY, session_id UUID REFERENCES agent.agent_session(session_id),
  tenant_id UUID NOT NULL, dealership_id UUID NOT NULL, user_id UUID NOT NULL,
  user_message TEXT NOT NULL, status VARCHAR(32) NOT NULL,
  task_state JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS agent.task_step (
  step_id UUID PRIMARY KEY, task_id UUID NOT NULL REFERENCES agent.agent_task(task_id) ON DELETE CASCADE,
  sequence_no INTEGER NOT NULL, skill_key VARCHAR(160), description TEXT NOT NULL,
  status VARCHAR(32) NOT NULL, input_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  result_data JSONB, error_data JSONB, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(task_id, sequence_no)
);
CREATE TABLE IF NOT EXISTS agent.tool_execution (
  execution_id UUID PRIMARY KEY, task_id UUID REFERENCES agent.agent_task(task_id),
  tool_key VARCHAR(160) NOT NULL, tenant_id UUID NOT NULL, dealership_id UUID NOT NULL,
  user_id UUID NOT NULL, idempotency_key VARCHAR(200), status VARCHAR(32) NOT NULL,
  request_data JSONB NOT NULL, response_data JSONB,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(), finished_at TIMESTAMPTZ,
  UNIQUE(tenant_id, idempotency_key)
);
CREATE TABLE IF NOT EXISTS workflow.business_workflow (
  workflow_id UUID PRIMARY KEY, workflow_type VARCHAR(100) NOT NULL, tenant_id UUID NOT NULL,
  dealership_id UUID NOT NULL, user_id UUID NOT NULL, status VARCHAR(32) NOT NULL,
  current_step VARCHAR(120), state_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  version INTEGER NOT NULL DEFAULT 1, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS workflow.pending_confirmation (
  confirmation_id UUID PRIMARY KEY, tenant_id UUID NOT NULL, dealership_id UUID NOT NULL,
  user_id UUID NOT NULL, operation VARCHAR(160) NOT NULL, payload_hash CHAR(64) NOT NULL,
  token_hash CHAR(64) NOT NULL, expires_at TIMESTAMPTZ NOT NULL, consumed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS audit.agent_event (
  event_id BIGSERIAL PRIMARY KEY, tenant_id UUID, dealership_id UUID, user_id UUID,
  task_id UUID, event_type VARCHAR(100) NOT NULL,
  event_data JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS knowledge.document (
  document_id UUID PRIMARY KEY, tenant_id UUID NOT NULL, domain VARCHAR(80) NOT NULL,
  title VARCHAR(500) NOT NULL, source_name TEXT, content_hash CHAR(64) NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb, status VARCHAR(24) NOT NULL DEFAULT 'ACTIVE',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE(tenant_id, content_hash)
);
CREATE TABLE IF NOT EXISTS knowledge.document_chunk (
  chunk_id UUID PRIMARY KEY, document_id UUID NOT NULL REFERENCES knowledge.document(document_id) ON DELETE CASCADE,
  tenant_id UUID NOT NULL, domain VARCHAR(80) NOT NULL, chunk_index INTEGER NOT NULL,
  content TEXT NOT NULL, embedding vector(1536), metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE(document_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS ix_knowledge_chunk_fts ON knowledge.document_chunk
  USING GIN (to_tsvector('simple'::regconfig, content));
CREATE INDEX IF NOT EXISTS ix_knowledge_tenant_domain ON knowledge.document_chunk(tenant_id, domain);
CREATE INDEX IF NOT EXISTS ix_agent_task_actor ON agent.agent_task(tenant_id, dealership_id, user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_workflow_actor_status ON workflow.business_workflow(tenant_id, dealership_id, user_id, status);
CREATE INDEX IF NOT EXISTS ix_audit_task_time ON audit.agent_event(task_id, created_at);
