ALTER TABLE agent.agent_session
  ADD COLUMN IF NOT EXISTS title VARCHAR(300),
  ADD COLUMN IF NOT EXISTS last_message_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS agent.conversation_message (
  message_id UUID PRIMARY KEY,
  session_id UUID NOT NULL REFERENCES agent.agent_session(session_id) ON DELETE CASCADE,
  tenant_id UUID NOT NULL,
  dealership_id UUID NOT NULL,
  user_id UUID NOT NULL,
  turn_id UUID,
  role VARCHAR(24) NOT NULL CHECK (role IN ('user','assistant','tool','system')),
  content TEXT NOT NULL DEFAULT '',
  content_type VARCHAR(40) NOT NULL DEFAULT 'text',
  artifact_id UUID,
  token_estimate INTEGER NOT NULL DEFAULT 0 CHECK (token_estimate >= 0),
  sequence_no BIGINT NOT NULL,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(session_id, sequence_no)
);
CREATE INDEX IF NOT EXISTS ix_conversation_message_recent
  ON agent.conversation_message(session_id, sequence_no DESC);
CREATE INDEX IF NOT EXISTS ix_conversation_message_tenant_actor
  ON agent.conversation_message(tenant_id, dealership_id, user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS agent.conversation_summary (
  summary_id UUID PRIMARY KEY,
  session_id UUID NOT NULL REFERENCES agent.agent_session(session_id) ON DELETE CASCADE,
  tenant_id UUID NOT NULL,
  dealership_id UUID NOT NULL,
  user_id UUID NOT NULL,
  summary_version INTEGER NOT NULL DEFAULT 1,
  covered_through_sequence BIGINT NOT NULL DEFAULT 0,
  summary_text TEXT NOT NULL,
  token_estimate INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(session_id, summary_version)
);

CREATE TABLE IF NOT EXISTS agent.artifact (
  artifact_id UUID PRIMARY KEY,
  session_id UUID REFERENCES agent.agent_session(session_id) ON DELETE SET NULL,
  task_id UUID REFERENCES agent.agent_task(task_id) ON DELETE SET NULL,
  tenant_id UUID NOT NULL,
  dealership_id UUID NOT NULL,
  user_id UUID NOT NULL,
  artifact_type VARCHAR(60) NOT NULL,
  title VARCHAR(500) NOT NULL,
  storage_kind VARCHAR(24) NOT NULL CHECK (storage_kind IN ('DATABASE','OBJECT_STORAGE','EXTERNAL_URI')),
  storage_uri TEXT,
  content_text TEXT,
  content_hash CHAR(64) NOT NULL,
  content_bytes BIGINT NOT NULL DEFAULT 0,
  token_estimate BIGINT NOT NULL DEFAULT 0,
  status VARCHAR(24) NOT NULL DEFAULT 'AVAILABLE'
    CHECK (status IN ('AVAILABLE','ARCHIVED','DELETED')),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK ((storage_kind = 'DATABASE' AND content_text IS NOT NULL) OR
         (storage_kind <> 'DATABASE' AND storage_uri IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS ix_artifact_session_created
  ON agent.artifact(session_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_artifact_task ON agent.artifact(task_id);

CREATE TABLE IF NOT EXISTS agent.artifact_chunk (
  chunk_id UUID PRIMARY KEY,
  artifact_id UUID NOT NULL REFERENCES agent.artifact(artifact_id) ON DELETE CASCADE,
  tenant_id UUID NOT NULL,
  chunk_index INTEGER NOT NULL,
  content TEXT NOT NULL,
  token_estimate INTEGER NOT NULL DEFAULT 0,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(artifact_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS ix_artifact_chunk_tenant_artifact
  ON agent.artifact_chunk(tenant_id, artifact_id, chunk_index);

CREATE TABLE IF NOT EXISTS agent.long_term_memory (
  memory_id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  dealership_id UUID NOT NULL,
  user_id UUID,
  memory_type VARCHAR(40) NOT NULL,
  memory_key VARCHAR(200) NOT NULL,
  memory_content TEXT NOT NULL,
  source_session_id UUID REFERENCES agent.agent_session(session_id) ON DELETE SET NULL,
  source_message_id UUID REFERENCES agent.conversation_message(message_id) ON DELETE SET NULL,
  confidence NUMERIC(5,4) NOT NULL DEFAULT 1.0 CHECK (confidence BETWEEN 0 AND 1),
  importance SMALLINT NOT NULL DEFAULT 3 CHECK (importance BETWEEN 1 AND 5),
  status VARCHAR(24) NOT NULL DEFAULT 'ACTIVE'
    CHECK (status IN ('ACTIVE','EXPIRED','REVOKED')),
  valid_from TIMESTAMPTZ NOT NULL DEFAULT now(),
  valid_to TIMESTAMPTZ,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_long_term_memory_actor
  ON agent.long_term_memory(tenant_id, dealership_id, user_id, status, importance DESC);

CREATE TABLE IF NOT EXISTS agent.context_snapshot (
  snapshot_id UUID PRIMARY KEY,
  session_id UUID NOT NULL REFERENCES agent.agent_session(session_id) ON DELETE CASCADE,
  task_id UUID REFERENCES agent.agent_task(task_id) ON DELETE SET NULL,
  tenant_id UUID NOT NULL,
  user_id UUID NOT NULL,
  context_data JSONB NOT NULL,
  estimated_tokens INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_context_snapshot_session
  ON agent.context_snapshot(session_id, created_at DESC);

ALTER TABLE agent.conversation_message
  ADD CONSTRAINT fk_conversation_message_artifact
  FOREIGN KEY (artifact_id) REFERENCES agent.artifact(artifact_id) ON DELETE SET NULL;
