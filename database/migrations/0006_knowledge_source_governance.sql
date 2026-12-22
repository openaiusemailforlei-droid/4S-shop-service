ALTER TABLE knowledge.document
  ADD COLUMN IF NOT EXISTS source_type VARCHAR(40) NOT NULL DEFAULT 'LEGACY',
  ADD COLUMN IF NOT EXISTS authority VARCHAR(120),
  ADD COLUMN IF NOT EXISTS owner VARCHAR(160),
  ADD COLUMN IF NOT EXISTS source_uri TEXT,
  ADD COLUMN IF NOT EXISTS trust_level VARCHAR(20) NOT NULL DEFAULT 'UNVERIFIED',
  ADD COLUMN IF NOT EXISTS verified_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS valid_from TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS valid_to TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS version_no INTEGER NOT NULL DEFAULT 1,
  ADD COLUMN IF NOT EXISTS lifecycle_status VARCHAR(20) NOT NULL DEFAULT 'PUBLISHED',
  ADD COLUMN IF NOT EXISTS supersedes_document_id UUID REFERENCES knowledge.document(document_id);

ALTER TABLE knowledge.document
  ADD CONSTRAINT ck_knowledge_document_trust_level
    CHECK (trust_level IN ('AUTHORITATIVE', 'VERIFIED', 'UNVERIFIED', 'UNTRUSTED')),
  ADD CONSTRAINT ck_knowledge_document_lifecycle
    CHECK (lifecycle_status IN ('DRAFT', 'REVIEW', 'PUBLISHED', 'EXPIRED', 'REVOKED')),
  ADD CONSTRAINT ck_knowledge_document_validity
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to > valid_from),
  ADD CONSTRAINT ck_knowledge_document_version
    CHECK (version_no > 0);

CREATE INDEX IF NOT EXISTS ix_knowledge_document_lifecycle
  ON knowledge.document(tenant_id, domain, lifecycle_status, valid_from, valid_to);

CREATE INDEX IF NOT EXISTS ix_knowledge_document_source_version
  ON knowledge.document(tenant_id, source_uri, version_no DESC)
  WHERE source_uri IS NOT NULL;

COMMENT ON COLUMN knowledge.document.lifecycle_status IS
  'Only PUBLISHED documents within their validity window are eligible for normal RAG retrieval.';
COMMENT ON COLUMN knowledge.document.trust_level IS
  'Provenance classification; it is exposed to callers and is not used as a relevance score multiplier.';
