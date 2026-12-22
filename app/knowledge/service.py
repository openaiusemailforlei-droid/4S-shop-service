from __future__ import annotations

import hashlib
import json
import re
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.skills.embeddings import EmbeddingProvider
from app.retrieval.reranker import RerankerProvider, rerank_candidates


class KnowledgeService:
    """Tenant-isolated knowledge ingestion and FTS/vector hybrid retrieval."""

    def __init__(
        self,
        session: AsyncSession,
        embedding_provider: EmbeddingProvider | None = None,
        embedding_batch_size: int = 64,
        reranker: RerankerProvider | None = None,
    ):
        self.session = session
        self.embedding_provider = embedding_provider
        self.embedding_batch_size = max(1, min(embedding_batch_size, 128))
        self.reranker = reranker

    @staticmethod
    def chunk_text(content: str, size: int = 1200, overlap: int = 150) -> list[str]:
        if size <= 0 or overlap < 0 or overlap >= size:
            raise ValueError("chunk size must be positive and overlap smaller than size")
        clean = re.sub(r"\s+", " ", content).strip()
        if not clean:
            return []
        chunks = []
        start = 0
        while start < len(clean):
            end = min(start + size, len(clean))
            chunks.append(clean[start:end])
            if end == len(clean):
                break
            start = end - overlap
        return chunks

    @staticmethod
    def _vector_literal(vector: list[float]) -> str:
        return "[" + ",".join(f"{value:.10f}" for value in vector) + "]"

    async def _embed_in_batches(self, contents: list[str]) -> list[list[float]]:
        if self.embedding_provider is None or not contents:
            return []
        vectors: list[list[float]] = []
        for start in range(0, len(contents), self.embedding_batch_size):
            batch = contents[start : start + self.embedding_batch_size]
            vectors.extend(await self.embedding_provider.embed(batch))
        if len(vectors) != len(contents):
            raise ValueError("Embedding response count does not match chunk count")
        return vectors

    async def ingest_text(
        self,
        tenant_id: str,
        domain: str,
        title: str,
        content: str,
        metadata: dict | None = None,
        source_name: str | None = None,
        source_type: str = "UNKNOWN",
        authority: str | None = None,
        owner: str | None = None,
        source_uri: str | None = None,
        trust_level: str = "UNVERIFIED",
        verified_at: str | None = None,
        valid_from: str | None = None,
        valid_to: str | None = None,
        version_no: int = 1,
        lifecycle_status: str = "REVIEW",
        supersedes_document_id: str | None = None,
    ) -> dict:
        if supersedes_document_id:
            predecessor_result = await self.session.execute(
                text("""
                    SELECT tenant_id::text, domain, source_uri, version_no
                    FROM knowledge.document
                    WHERE document_id=CAST(:document_id AS uuid)
                """),
                {"document_id": supersedes_document_id},
            )
            predecessor = predecessor_result.mappings().first()
            if (
                predecessor is None
                or predecessor["tenant_id"] != tenant_id
                or predecessor["domain"] != domain
                or not source_uri
                or predecessor["source_uri"] != source_uri
                or version_no <= predecessor["version_no"]
            ):
                raise ValueError(
                    "supersedes_document_id must reference an earlier version "
                    "of the same tenant, domain and source_uri"
                )

        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        existing = await self.session.execute(
            text("""
                SELECT document_id::text FROM knowledge.document
                WHERE tenant_id=CAST(:tenant AS uuid) AND content_hash=:hash
            """),
            {"tenant": tenant_id, "hash": digest},
        )
        found = existing.first()
        if found:
            return {"document_id": found[0], "status": "ALREADY_EXISTS", "chunks": 0}

        chunks = self.chunk_text(content)
        # Generate vectors before opening the write transaction, so provider failures
        # cannot leave a document with only a subset of its chunks.
        vectors = await self._embed_in_batches(chunks)
        document_id = uuid4()
        try:
            await self.session.execute(
                text("""
                    INSERT INTO knowledge.document(
                        document_id,tenant_id,domain,title,source_name,content_hash,metadata,
                        source_type,authority,owner,source_uri,trust_level,verified_at,
                        valid_from,valid_to,version_no,lifecycle_status,supersedes_document_id
                    )
                    VALUES(:id,CAST(:tenant AS uuid),:domain,:title,:source,:hash,
                           CAST(:metadata AS jsonb),:source_type,:authority,:owner,:source_uri,
                           :trust_level,CAST(:verified_at AS timestamptz),
                           CAST(:valid_from AS timestamptz),CAST(:valid_to AS timestamptz),
                           :version_no,:lifecycle_status,
                           CAST(:supersedes_document_id AS uuid))
                """),
                {
                    "id": document_id,
                    "tenant": tenant_id,
                    "domain": domain,
                    "title": title,
                    "source": source_name,
                    "hash": digest,
                    "metadata": json.dumps(metadata or {}),
                    "source_type": source_type,
                    "authority": authority,
                    "owner": owner,
                    "source_uri": source_uri,
                    "trust_level": trust_level,
                    "verified_at": verified_at,
                    "valid_from": valid_from,
                    "valid_to": valid_to,
                    "version_no": version_no,
                    "lifecycle_status": lifecycle_status,
                    "supersedes_document_id": supersedes_document_id,
                },
            )
            for index, chunk in enumerate(chunks):
                vector = vectors[index] if vectors else None
                await self.session.execute(
                    text("""
                        INSERT INTO knowledge.document_chunk(
                            chunk_id,document_id,tenant_id,domain,chunk_index,content,
                            embedding,metadata
                        )
                        VALUES(:id,:doc,CAST(:tenant AS uuid),:domain,:index,:content,
                               CAST(:embedding AS vector),CAST(:metadata AS jsonb))
                    """),
                    {
                        "id": uuid4(),
                        "doc": document_id,
                        "tenant": tenant_id,
                        "domain": domain,
                        "index": index,
                        "content": chunk,
                        "embedding": self._vector_literal(vector) if vector else None,
                        "metadata": json.dumps(metadata or {}),
                    },
                )
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise
        return {
            "document_id": str(document_id),
            "status": "INGESTED",
            "chunks": len(chunks),
            "embedded_chunks": len(vectors),
        }

    async def reindex_pending(self, batch_size: int = 64) -> dict[str, int]:
        if self.embedding_provider is None:
            raise RuntimeError("Embedding provider is not configured")
        bounded = max(1, min(batch_size, 128))
        result = await self.session.execute(
            text("""
                SELECT chunk_id::text, content
                FROM knowledge.document_chunk c
                JOIN knowledge.document d ON d.document_id=c.document_id
                WHERE c.embedding IS NULL AND d.status='ACTIVE'
                ORDER BY c.created_at, c.chunk_id
                LIMIT :limit
            """),
            {"limit": bounded},
        )
        rows = [dict(row) for row in result.mappings().all()]
        if not rows:
            remaining = await self.session.execute(
                text("""
                    SELECT count(*) FROM knowledge.document_chunk c
                    JOIN knowledge.document d ON d.document_id=c.document_id
                    WHERE c.embedding IS NULL AND d.status='ACTIVE'
                """)
            )
            return {"indexed": 0, "remaining": int(remaining.scalar_one())}

        vectors = await self._embed_in_batches([row["content"] for row in rows])
        try:
            for row, vector in zip(rows, vectors, strict=True):
                await self.session.execute(
                    text("""
                        UPDATE knowledge.document_chunk
                        SET embedding=CAST(:embedding AS vector)
                        WHERE chunk_id=CAST(:chunk_id AS uuid) AND embedding IS NULL
                    """),
                    {
                        "embedding": self._vector_literal(vector),
                        "chunk_id": row["chunk_id"],
                    },
                )
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        remaining = await self.session.execute(
            text("""
                SELECT count(*) FROM knowledge.document_chunk c
                JOIN knowledge.document d ON d.document_id=c.document_id
                WHERE c.embedding IS NULL AND d.status='ACTIVE'
            """)
        )
        return {"indexed": len(rows), "remaining": int(remaining.scalar_one())}

    async def publish_document(
        self,
        tenant_id: str,
        document_id: str,
        lifecycle_status: str,
        changed_by: str | None = None,
    ) -> bool:
        """Apply a tenant-scoped lifecycle transition and retain an audit trail.

        Publishing a version atomically expires any other published version with
        the same tenant, domain and non-null source URI.
        """
        if lifecycle_status not in {"PUBLISHED", "REVOKED", "EXPIRED"}:
            raise ValueError("lifecycle_status must be PUBLISHED, REVOKED or EXPIRED")
        try:
            current_result = await self.session.execute(
                text("""
                    SELECT document_id::text, domain, source_uri, lifecycle_status
                    FROM knowledge.document
                    WHERE tenant_id=CAST(:tenant AS uuid)
                      AND document_id=CAST(:document_id AS uuid)
                    FOR UPDATE
                """),
                {"tenant": tenant_id, "document_id": document_id},
            )
            current = current_result.mappings().first()
            if current is None or current["lifecycle_status"] not in {
                "DRAFT", "REVIEW", "PUBLISHED"
            }:
                await self.session.rollback()
                return False

            # Serialize publication for the same logical source to avoid two
            # concurrent versions remaining published.
            if lifecycle_status == "PUBLISHED" and current["source_uri"]:
                lock_key = f'{tenant_id}:{current["domain"]}:{current["source_uri"]}'
                await self.session.execute(
                    text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_key, 0))"),
                    {"lock_key": lock_key},
                )
                previous_result = await self.session.execute(
                    text("""
                        SELECT document_id::text, lifecycle_status
                        FROM knowledge.document
                        WHERE tenant_id=CAST(:tenant AS uuid)
                          AND domain=:domain
                          AND source_uri=:source_uri
                          AND document_id<>CAST(:document_id AS uuid)
                          AND lifecycle_status='PUBLISHED'
                        FOR UPDATE
                    """),
                    {
                        "tenant": tenant_id,
                        "domain": current["domain"],
                        "source_uri": current["source_uri"],
                        "document_id": document_id,
                    },
                )
                previous = previous_result.mappings().all()
                for item in previous:
                    await self.session.execute(
                        text("""
                            INSERT INTO knowledge.document_lifecycle_history(
                                tenant_id, document_id, from_status, to_status, changed_by
                            ) VALUES (
                                CAST(:tenant AS uuid), CAST(:document_id AS uuid),
                                :from_status, 'EXPIRED', :changed_by
                            )
                        """),
                        {
                            "tenant": tenant_id,
                            "document_id": item["document_id"],
                            "from_status": item["lifecycle_status"],
                            "changed_by": changed_by,
                        },
                    )
                if previous:
                    await self.session.execute(
                        text("""
                            UPDATE knowledge.document
                            SET lifecycle_status='EXPIRED'
                            WHERE tenant_id=CAST(:tenant AS uuid)
                              AND domain=:domain AND source_uri=:source_uri
                              AND document_id<>CAST(:document_id AS uuid)
                              AND lifecycle_status='PUBLISHED'
                        """),
                        {
                            "tenant": tenant_id,
                            "domain": current["domain"],
                            "source_uri": current["source_uri"],
                            "document_id": document_id,
                        },
                    )

            await self.session.execute(
                text("""
                    INSERT INTO knowledge.document_lifecycle_history(
                        tenant_id, document_id, from_status, to_status, changed_by
                    ) VALUES (
                        CAST(:tenant AS uuid), CAST(:document_id AS uuid),
                        :from_status, :to_status, :changed_by
                    )
                """),
                {
                    "tenant": tenant_id,
                    "document_id": document_id,
                    "from_status": current["lifecycle_status"],
                    "to_status": lifecycle_status,
                    "changed_by": changed_by,
                },
            )
            await self.session.execute(
                text("""
                    UPDATE knowledge.document
                    SET lifecycle_status=:status
                    WHERE tenant_id=CAST(:tenant AS uuid)
                      AND document_id=CAST(:document_id AS uuid)
                """),
                {"tenant": tenant_id, "document_id": document_id, "status": lifecycle_status},
            )
            await self.session.commit()
            return True
        except Exception:
            await self.session.rollback()
            raise

    async def search(
        self,
        tenant_id: str,
        query: str,
        domain: str | None = None,
        limit: int = 8,
    ) -> list[dict]:
        bounded_limit = max(1, min(limit, 30))
        candidate_limit = max(20, min(bounded_limit * 4, 120))
        embedding_literal = None
        if self.embedding_provider is not None:
            vectors = await self.embedding_provider.embed([query])
            if vectors:
                embedding_literal = self._vector_literal(vectors[0])

        result = await self.session.execute(
            text("""
                WITH eligible AS (
                    SELECT c.chunk_id, c.document_id, c.tenant_id, c.domain,
                           c.chunk_index, c.content, d.title, c.embedding
                    FROM knowledge.document_chunk c
                    JOIN knowledge.document d ON d.document_id=c.document_id
                    WHERE c.tenant_id=CAST(:tenant AS uuid)
                      AND d.tenant_id=CAST(:tenant AS uuid)
                      AND d.status='ACTIVE'
                      AND d.lifecycle_status='PUBLISHED'
                      AND (d.valid_from IS NULL OR d.valid_from <= now())
                      AND (d.valid_to IS NULL OR d.valid_to > now())
                      AND (CAST(:domain AS text) IS NULL OR c.domain=CAST(:domain AS text))
                ),
                lexical AS (
                    SELECT e.chunk_id,
                           ts_rank(
                               to_tsvector('simple', e.content),
                               plainto_tsquery('simple', :query)
                           ) AS lexical_score
                    FROM eligible e
                    WHERE to_tsvector('simple', e.content)
                              @@ plainto_tsquery('simple', :query)
                       OR e.content ILIKE '%' || :query || '%'
                    ORDER BY lexical_score DESC, e.chunk_id
                    LIMIT :candidate_limit
                ),
                dense AS (
                    SELECT e.chunk_id,
                           e.embedding <=> CAST(:embedding AS vector) AS distance
                    FROM eligible e
                    WHERE CAST(:embedding AS vector) IS NOT NULL AND e.embedding IS NOT NULL
                    ORDER BY e.embedding <=> CAST(:embedding AS vector), e.chunk_id
                    LIMIT :candidate_limit
                ),
                ranked AS (
                    SELECT chunk_id,
                           1.0 / (60 + row_number() OVER (
                               ORDER BY lexical_score DESC, chunk_id
                           )) AS rrf_score
                    FROM lexical
                    UNION ALL
                    SELECT chunk_id,
                           1.0 / (60 + row_number() OVER (
                               ORDER BY distance ASC, chunk_id
                           )) AS rrf_score
                    FROM dense
                ),
                fused AS (
                    SELECT chunk_id, sum(rrf_score) AS score
                    FROM ranked
                    GROUP BY chunk_id
                )
                SELECT e.chunk_id::text, e.document_id::text, e.title, e.domain,
                       e.chunk_index, e.content, fused.score,
                       d.source_name, d.source_type, d.authority, d.owner, d.source_uri,
                       d.trust_level, d.verified_at, d.version_no, d.lifecycle_status,
                       d.valid_from, d.valid_to, d.supersedes_document_id::text
                FROM fused
                JOIN eligible e ON e.chunk_id=fused.chunk_id
                JOIN knowledge.document d ON d.document_id=e.document_id
                ORDER BY fused.score DESC, e.document_id, e.chunk_index
                LIMIT :limit
            """),
            {
                "tenant": tenant_id,
                "query": query,
                "domain": domain,
                "embedding": embedding_literal,
                "candidate_limit": candidate_limit,
                "limit": candidate_limit,
            },
        )
        candidates = [dict(row) for row in result.mappings().all()]
        return await rerank_candidates(
            query,
            candidates,
            self.reranker,
            lambda item: (
                f"Title: {item.get('title', '')}\n"
                f"Domain: {item.get('domain', '')}\n"
                f"Content: {item.get('content', '')}"
            ),
            bounded_limit,
        )
