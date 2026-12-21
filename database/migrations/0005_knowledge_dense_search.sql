CREATE INDEX IF NOT EXISTS ix_knowledge_chunk_embedding_hnsw
  ON knowledge.document_chunk USING hnsw (embedding vector_cosine_ops)
  WHERE embedding IS NOT NULL;

COMMENT ON COLUMN knowledge.document_chunk.embedding IS
  '1536-dimensional semantic embedding of the knowledge chunk';
