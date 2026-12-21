from __future__ import annotations
import hashlib
import json
import re
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

class KnowledgeService:
    def __init__(self,session: AsyncSession):
        self.session=session

    @staticmethod
    def chunk_text(content: str,size: int=1200,overlap: int=150) -> list[str]:
        clean=re.sub(r"\s+"," ",content).strip()
        if not clean:
            return []
        chunks=[]
        start=0
        while start<len(clean):
            end=min(start+size,len(clean))
            chunks.append(clean[start:end])
            if end==len(clean):
                break
            start=max(end-overlap,start+1)
        return chunks

    async def ingest_text(self,tenant_id: str,domain: str,title: str,content: str,
                          metadata: dict|None=None,source_name: str|None=None) -> dict:
        digest=hashlib.sha256(content.encode("utf-8")).hexdigest()
        existing=await self.session.execute(text("""
          SELECT document_id::text FROM knowledge.document
          WHERE tenant_id=CAST(:tenant AS uuid) AND content_hash=:hash
        """),{"tenant":tenant_id,"hash":digest})
        found=existing.first()
        if found:
            return {"document_id":found[0],"status":"ALREADY_EXISTS","chunks":0}
        document_id=uuid4()
        await self.session.execute(text("""
          INSERT INTO knowledge.document(document_id,tenant_id,domain,title,source_name,content_hash,metadata)
          VALUES(:id,CAST(:tenant AS uuid),:domain,:title,:source,:hash,CAST(:metadata AS jsonb))
        """),{"id":document_id,"tenant":tenant_id,"domain":domain,"title":title,
             "source":source_name,"hash":digest,"metadata":json.dumps(metadata or {})})
        chunks=self.chunk_text(content)
        for index,chunk in enumerate(chunks):
            await self.session.execute(text("""
              INSERT INTO knowledge.document_chunk(chunk_id,document_id,tenant_id,domain,
                chunk_index,content,metadata)
              VALUES(:id,:doc,CAST(:tenant AS uuid),:domain,:index,:content,CAST(:metadata AS jsonb))
            """),{"id":uuid4(),"doc":document_id,"tenant":tenant_id,"domain":domain,
                 "index":index,"content":chunk,"metadata":json.dumps(metadata or {})})
        await self.session.commit()
        return {"document_id":str(document_id),"status":"INGESTED","chunks":len(chunks)}

    async def search(self,tenant_id: str,query: str,domain: str|None=None,limit: int=8) -> list[dict]:
        result=await self.session.execute(text("""
          SELECT c.chunk_id::text,c.document_id::text,d.title,c.domain,c.chunk_index,c.content,
                 ts_rank(to_tsvector('simple',c.content),plainto_tsquery('simple',:query)) AS score
          FROM knowledge.document_chunk c
          JOIN knowledge.document d ON d.document_id=c.document_id
          WHERE c.tenant_id=CAST(:tenant AS uuid) AND d.status='ACTIVE'
            AND (:domain IS NULL OR c.domain=:domain)
            AND (to_tsvector('simple',c.content) @@ plainto_tsquery('simple',:query)
                 OR c.content ILIKE '%' || :query || '%')
          ORDER BY score DESC,c.document_id,c.chunk_index LIMIT :limit
        """),{"tenant":tenant_id,"query":query,"domain":domain,"limit":max(1,min(limit,30))})
        return [dict(row) for row in result.mappings().all()]
