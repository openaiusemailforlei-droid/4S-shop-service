ALTER TABLE registry.skill_definition
  ADD COLUMN IF NOT EXISTS embedding vector(1536);

CREATE INDEX IF NOT EXISTS ix_skill_embedding_hnsw
  ON registry.skill_definition USING hnsw (embedding vector_cosine_ops)
  WHERE status = 'PUBLISHED' AND embedding IS NOT NULL;

COMMENT ON COLUMN registry.skill_definition.embedding IS
  '1536-dimensional semantic embedding of the published Skill catalog metadata';
