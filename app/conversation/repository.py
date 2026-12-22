from __future__ import annotations

import hashlib
import json
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import Principal
from app.conversation.context import estimate_tokens


class ConversationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, principal: Principal, title: str | None = None) -> str:
        session_id = uuid4()
        await self.session.execute(text("""
          INSERT INTO agent.agent_session(session_id,tenant_id,dealership_id,user_id,status,title)
          VALUES(:id,CAST(:tenant AS uuid),CAST(:dealer AS uuid),CAST(:user AS uuid),'ACTIVE',:title)
        """), {"id": session_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id, "title": title})
        await self.session.commit()
        return str(session_id)

    async def get_owned(self, principal: Principal, session_id: str) -> dict | None:
        result = await self.session.execute(text("""
          SELECT session_id::text,title,status,created_at,updated_at,last_message_at
          FROM agent.agent_session
          WHERE session_id=CAST(:id AS uuid) AND tenant_id=CAST(:tenant AS uuid)
            AND dealership_id=CAST(:dealer AS uuid) AND user_id=CAST(:user AS uuid)
        """), {"id": session_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id})
        row = result.mappings().first()
        return dict(row) if row else None

    async def append_message(self, principal: Principal, session_id: str, role: str,
                             content: str, *, turn_id: str | None = None,
                             metadata: dict | None = None) -> str:
        if role not in {"user", "assistant", "tool", "system"}:
            raise ValueError("Unsupported conversation role")
        if await self.get_owned(principal, session_id) is None:
            raise LookupError("Conversation not found")
        await self.session.execute(text("""
          SELECT session_id FROM agent.agent_session
          WHERE session_id=CAST(:id AS uuid) FOR UPDATE
        """), {"id": session_id})
        sequence = await self.session.execute(text("""
          SELECT COALESCE(MAX(sequence_no),0)+1
          FROM agent.conversation_message WHERE session_id=CAST(:id AS uuid)
        """), {"id": session_id})
        message_id = uuid4()
        await self.session.execute(text("""
          INSERT INTO agent.conversation_message(
            message_id,session_id,tenant_id,dealership_id,user_id,turn_id,role,content,
            token_estimate,sequence_no,metadata)
          VALUES(:message,CAST(:session AS uuid),CAST(:tenant AS uuid),CAST(:dealer AS uuid),
            CAST(:user AS uuid),CAST(:turn AS uuid),:role,:content,:tokens,:sequence,
            CAST(:metadata AS jsonb))
        """), {"message": message_id, "session": session_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id, "turn": turn_id,
               "role": role, "content": content, "tokens": estimate_tokens(content),
               "sequence": sequence.scalar_one(), "metadata": json.dumps(metadata or {}, ensure_ascii=False)})
        await self.session.execute(text("""
          UPDATE agent.agent_session SET updated_at=now(),last_message_at=now()
          WHERE session_id=CAST(:id AS uuid)
        """), {"id": session_id})
        await self.session.commit()
        return str(message_id)

    async def recent_messages(self, principal: Principal, session_id: str,
                              limit: int = 30) -> list[dict]:
        result = await self.session.execute(text("""
          SELECT m.role,m.content,m.sequence_no
          FROM agent.conversation_message m
          JOIN agent.agent_session s ON s.session_id=m.session_id
          WHERE m.session_id=CAST(:id AS uuid) AND s.tenant_id=CAST(:tenant AS uuid)
            AND s.dealership_id=CAST(:dealer AS uuid) AND s.user_id=CAST(:user AS uuid)
          ORDER BY m.sequence_no DESC LIMIT :limit
        """), {"id": session_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id,
               "limit": max(1, min(limit, 100))})
        return [dict(row) for row in reversed(result.mappings().all())]

    async def get_summary(self, principal: Principal, session_id: str) -> str | None:
        result = await self.session.execute(text("""
          SELECT cs.summary_text FROM agent.conversation_summary cs
          JOIN agent.agent_session s ON s.session_id=cs.session_id
          WHERE cs.session_id=CAST(:id AS uuid) AND s.tenant_id=CAST(:tenant AS uuid)
            AND s.dealership_id=CAST(:dealer AS uuid) AND s.user_id=CAST(:user AS uuid)
          ORDER BY cs.summary_version DESC LIMIT 1
        """), {"id": session_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id})
        return result.scalar_one_or_none()

    async def save_summary(self, principal: Principal, session_id: str,
                           summary: str, covered_through_sequence: int) -> None:
        if await self.get_owned(principal, session_id) is None:
            raise LookupError("Conversation not found")
        await self.session.execute(text("""
          SELECT session_id FROM agent.agent_session
          WHERE session_id=CAST(:session AS uuid) FOR UPDATE
        """), {"session": session_id})
        await self.session.execute(text("""
          INSERT INTO agent.conversation_summary(
            summary_id,session_id,tenant_id,dealership_id,user_id,summary_version,
            covered_through_sequence,summary_text,token_estimate)
          VALUES(:id,CAST(:session AS uuid),CAST(:tenant AS uuid),CAST(:dealer AS uuid),
            CAST(:user AS uuid),
            (SELECT COALESCE(MAX(summary_version),0)+1 FROM agent.conversation_summary
             WHERE session_id=CAST(:session AS uuid)),:covered,:summary,:tokens)
        """), {"id": uuid4(), "session": session_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id,
               "covered": covered_through_sequence, "summary": summary,
               "tokens": estimate_tokens(summary)})
        await self.session.commit()

    async def save_context_snapshot(self, principal: Principal, session_id: str,
                                    context_data: dict, estimated_tokens: int) -> None:
        await self.session.execute(text("""
          INSERT INTO agent.context_snapshot(
            snapshot_id,session_id,tenant_id,user_id,context_data,estimated_tokens)
          SELECT :id,CAST(:session AS uuid),CAST(:tenant AS uuid),CAST(:user AS uuid),
            CAST(:data AS jsonb),:tokens
          WHERE EXISTS (
            SELECT 1 FROM agent.agent_session
            WHERE session_id=CAST(:session AS uuid) AND tenant_id=CAST(:tenant AS uuid)
              AND dealership_id=CAST(:dealer AS uuid) AND user_id=CAST(:user AS uuid)
          )
        """), {"id": uuid4(), "session": session_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id,
               "data": json.dumps(context_data, ensure_ascii=False),
               "tokens": estimated_tokens})
        await self.session.commit()

    async def create_text_artifact(self, principal: Principal, title: str,
                                   content: str, artifact_type: str = "text",
                                   session_id: str | None = None,
                                   task_id: str | None = None) -> str:
        artifact_id = uuid4()
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        await self.session.execute(text("""
          INSERT INTO agent.artifact(
            artifact_id,session_id,task_id,tenant_id,dealership_id,user_id,artifact_type,title,
            storage_kind,content_text,content_hash,content_bytes,token_estimate)
          VALUES(:id,CAST(:session AS uuid),CAST(:task AS uuid),CAST(:tenant AS uuid),
            CAST(:dealer AS uuid),CAST(:user AS uuid),:type,:title,'DATABASE',:content,:hash,
            :bytes,:tokens)
        """), {"id": artifact_id, "session": session_id, "task": task_id,
               "tenant": principal.tenant_id, "dealer": principal.dealership_id,
               "user": principal.user_id, "type": artifact_type, "title": title,
               "content": content, "hash": digest, "bytes": len(content.encode("utf-8")),
               "tokens": estimate_tokens(content)})
        await self.session.commit()
        return str(artifact_id)

    async def read_text_artifact(self, principal: Principal, artifact_id: str) -> dict | None:
        result = await self.session.execute(text("""
          SELECT artifact_id::text,title,artifact_type,content_text,content_hash,
                 content_bytes,token_estimate,created_at
          FROM agent.artifact
          WHERE artifact_id=CAST(:id AS uuid) AND tenant_id=CAST(:tenant AS uuid)
            AND dealership_id=CAST(:dealer AS uuid) AND user_id=CAST(:user AS uuid)
            AND status='AVAILABLE' AND storage_kind='DATABASE'
        """), {"id": artifact_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id})
        row = result.mappings().first()
        return dict(row) if row else None
