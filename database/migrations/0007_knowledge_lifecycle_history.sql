CREATE TABLE IF NOT EXISTS knowledge.document_lifecycle_history (
    history_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    document_id UUID NOT NULL REFERENCES knowledge.document(document_id) ON DELETE CASCADE,
    from_status VARCHAR(20),
    to_status VARCHAR(20) NOT NULL,
    changed_by TEXT,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_knowledge_lifecycle_history_to
      CHECK (to_status IN ('DRAFT', 'REVIEW', 'PUBLISHED', 'EXPIRED', 'REVOKED')),
    CONSTRAINT ck_knowledge_lifecycle_history_from
      CHECK (from_status IS NULL OR from_status IN ('DRAFT', 'REVIEW', 'PUBLISHED', 'EXPIRED', 'REVOKED'))
);

CREATE INDEX IF NOT EXISTS ix_knowledge_lifecycle_history_document
  ON knowledge.document_lifecycle_history(tenant_id, document_id, changed_at DESC);

COMMENT ON TABLE knowledge.document_lifecycle_history IS
  'Append-only record of knowledge document lifecycle transitions.';
