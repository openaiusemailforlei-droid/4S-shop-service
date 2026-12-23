from __future__ import annotations

import json
from datetime import datetime
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import Principal
from app.workflow.state import WorkflowEngine


class DurableWorkflowRepository:
    """Durable step, checkpoint, human-task and Saga persistence primitives.

    Business Tool invocation is intentionally performed by a worker outside this repository.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def _owned_workflow(self, principal: Principal, workflow_id: str) -> dict | None:
        result = await self.session.execute(text("""
          SELECT workflow_id::text,status,version
          FROM workflow.business_workflow
          WHERE workflow_id=CAST(:id AS uuid)
            AND tenant_id=CAST(:tenant AS uuid)
            AND dealership_id=CAST(:dealer AS uuid)
            AND (user_id=CAST(:user AS uuid) OR :can_manage_all=TRUE)
          FOR UPDATE
        """), {"id": workflow_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id,
               "can_manage_all": "workflow.manage.all" in principal.permissions})
        row = result.mappings().first()
        return dict(row) if row else None

    async def _event(self, workflow_id: str, event_type: str,
                     actor: str | None, data: dict) -> None:
        await self.session.execute(text("""
          INSERT INTO workflow.workflow_event(
            workflow_id,event_type,actor_user_id,event_data)
          VALUES(CAST(:workflow AS uuid),:type,CAST(:actor AS uuid),CAST(:data AS jsonb))
        """), {"workflow": workflow_id, "type": event_type, "actor": actor,
               "data": json.dumps(data, ensure_ascii=False)})

    async def _outbox(self, workflow_id: str, event_type: str, payload: dict) -> None:
        await self.session.execute(text("""
          INSERT INTO workflow.outbox_event(event_id,aggregate_id,event_type,payload)
          VALUES(:id,CAST(:workflow AS uuid),:type,CAST(:payload AS jsonb))
        """), {"id": uuid4(), "workflow": workflow_id, "type": event_type,
               "payload": json.dumps(payload, ensure_ascii=False)})

    async def create_step(self, principal: Principal, workflow_id: str, *,
                          step_key: str, sequence_no: int, input_data: dict | None = None,
                          side_effect: bool = False, idempotency_key: str | None = None,
                          compensation_tool_key: str | None = None,
                          max_attempts: int = 3) -> dict:
        if "workflow.manage" not in principal.permissions:
            raise PermissionError("workflow.manage permission is required")
        if side_effect and not idempotency_key:
            raise ValueError("Side-effecting workflow steps require an idempotency key")
        if await self._owned_workflow(principal, workflow_id) is None:
            raise LookupError("Workflow not found")
        step_id = uuid4()
        await self.session.execute(text("""
          INSERT INTO workflow.workflow_step(
            step_id,workflow_id,step_key,sequence_no,input_data,side_effect,
            idempotency_key,compensation_tool_key,max_attempts)
          VALUES(:id,CAST(:workflow AS uuid),:key,:sequence,CAST(:input AS jsonb),
            :side_effect,:idempotency,:compensation,:attempts)
        """), {"id": step_id, "workflow": workflow_id, "key": step_key,
               "sequence": sequence_no,
               "input": json.dumps(input_data or {}, ensure_ascii=False),
               "side_effect": side_effect, "idempotency": idempotency_key,
               "compensation": compensation_tool_key,
               "attempts": max(1, min(max_attempts, 10))})
        await self._event(workflow_id, "STEP_CREATED", principal.user_id,
                          {"step_id": str(step_id), "step_key": step_key})
        await self.session.commit()
        return {"step_id": str(step_id), "step_key": step_key, "status": "PENDING"}

    async def claim_next_step(self, workflow_id: str, worker_id: str,
                              lease_seconds: int = 60) -> dict | None:
        result = await self.session.execute(text("""
          WITH candidate AS (
            SELECT s.step_id FROM workflow.workflow_step s
            JOIN workflow.business_workflow w ON w.workflow_id=s.workflow_id
            WHERE s.workflow_id=CAST(:workflow AS uuid)
              AND w.status IN ('RUNNING','RETRY_PENDING')
              AND s.status IN ('PENDING','READY','RETRY_PENDING','RUNNING')
              AND (s.next_attempt_at IS NULL OR s.next_attempt_at<=now())
              AND (s.lease_expires_at IS NULL OR s.lease_expires_at<now())
              AND NOT EXISTS (
                SELECT 1 FROM workflow.workflow_step p
                WHERE p.workflow_id=s.workflow_id AND p.sequence_no<s.sequence_no
                  AND p.status NOT IN ('SUCCEEDED','SKIPPED')
              )
            ORDER BY s.sequence_no
            LIMIT 1 FOR UPDATE OF s SKIP LOCKED
          )
          UPDATE workflow.workflow_step s
          SET status='RUNNING',attempt_count=s.attempt_count+1,
              lease_owner=:worker,
              lease_expires_at=now()+make_interval(secs=>:lease_seconds),
              started_at=COALESCE(s.started_at,now()),updated_at=now()
          FROM candidate c WHERE s.step_id=c.step_id
          RETURNING s.step_id::text,s.workflow_id::text,s.step_key,s.sequence_no,
                    s.input_data,s.idempotency_key,s.side_effect,s.compensation_tool_key,
                    s.attempt_count,s.max_attempts
        """), {"workflow": workflow_id, "worker": worker_id,
               "lease_seconds": max(10, min(lease_seconds, 900))})
        row = result.mappings().first()
        if row:
            await self.session.execute(text("""
              UPDATE workflow.business_workflow
              SET status='RUNNING',next_attempt_at=NULL,version=version+1,updated_at=now()
              WHERE workflow_id=CAST(:workflow AS uuid) AND status='RETRY_PENDING'
            """), {"workflow": workflow_id})
        await self.session.commit()
        return dict(row) if row else None

    async def complete_step(self, step_id: str, worker_id: str, output_data: dict) -> bool:
        result = await self.session.execute(text("""
          UPDATE workflow.workflow_step
          SET status='SUCCEEDED',output_data=CAST(:output AS jsonb),error_data=NULL,
              lease_owner=NULL,lease_expires_at=NULL,finished_at=now(),updated_at=now()
          WHERE step_id=CAST(:step AS uuid) AND status='RUNNING' AND lease_owner=:worker
          RETURNING workflow_id::text
        """), {"step": step_id, "worker": worker_id,
               "output": json.dumps(output_data, ensure_ascii=False)})
        row = result.first()
        if row is None:
            await self.session.rollback()
            return False
        await self._event(row[0], "STEP_SUCCEEDED", None, {"step_id": step_id})
        await self.session.commit()
        return True

    async def fail_step(self, step_id: str, worker_id: str, error: dict, *,
                        retryable: bool, retry_delay_seconds: int = 10) -> str:
        result = await self.session.execute(text("""
          SELECT workflow_id,attempt_count,max_attempts
          FROM workflow.workflow_step
          WHERE step_id=CAST(:step AS uuid) AND status='RUNNING'
            AND lease_owner=:worker FOR UPDATE
        """), {"step": step_id, "worker": worker_id})
        row = result.first()
        if row is None:
            await self.session.rollback()
            raise RuntimeError("Step lease is missing or expired")
        will_retry = retryable and row.attempt_count < row.max_attempts
        status = "RETRY_PENDING" if will_retry else "FAILED"
        delay = max(1, min(retry_delay_seconds, 3600))
        await self.session.execute(text("""
          UPDATE workflow.workflow_step
          SET status=:status,error_data=CAST(:error AS jsonb),
              next_attempt_at=CASE WHEN :retry THEN now()+make_interval(secs=>:delay)
                ELSE NULL END,lease_owner=NULL,lease_expires_at=NULL,
              finished_at=CASE WHEN :retry THEN NULL ELSE now() END,updated_at=now()
          WHERE step_id=CAST(:step AS uuid)
        """), {"step": step_id, "status": status,
               "error": json.dumps(error, ensure_ascii=False),
               "retry": will_retry, "delay": delay})
        workflow_status = status
        await self.session.execute(text("""
          UPDATE workflow.business_workflow
          SET status=:status,last_error=CAST(:error AS jsonb),
              next_attempt_at=CASE WHEN :retry THEN now()+make_interval(secs=>:delay)
                ELSE NULL END,version=version+1,updated_at=now()
          WHERE workflow_id=:workflow
        """), {"workflow": row.workflow_id, "status": status,
               "error": json.dumps(error, ensure_ascii=False),
               "retry": will_retry, "delay": delay})
        # A terminal forward-step failure automatically starts compensation for
        # successful side-effecting steps. Irreversible steps remain visible for humans.
        if not will_retry:
            side_effects = await self.session.execute(text("""
              SELECT COUNT(*) FROM workflow.workflow_step
              WHERE workflow_id=:workflow AND status='SUCCEEDED' AND side_effect=true
            """), {"workflow": row.workflow_id})
            if side_effects.scalar_one() > 0:
                saga_id = uuid4()
                await self.session.execute(text("""
                  INSERT INTO workflow.saga_instance(
                    saga_id,workflow_id,status,failure_reason)
                  VALUES(:saga,:workflow,'COMPENSATING',CAST(:reason AS jsonb))
                  ON CONFLICT(workflow_id) DO UPDATE SET status='COMPENSATING',
                    failure_reason=EXCLUDED.failure_reason,finished_at=NULL
                """), {"saga": saga_id, "workflow": row.workflow_id,
                       "reason": json.dumps(error, ensure_ascii=False)})
                saga_lookup = await self.session.execute(text("""
                  SELECT saga_id FROM workflow.saga_instance WHERE workflow_id=:workflow
                """), {"workflow": row.workflow_id})
                saga_id = saga_lookup.scalar_one()
                await self.session.execute(text("""
                  INSERT INTO workflow.saga_step(
                    saga_step_id,saga_id,workflow_step_id,sequence_no,forward_tool_key,
                    compensation_tool_key,forward_request,forward_response,status)
                  SELECT gen_random_uuid(),:saga,s.step_id,
                    ROW_NUMBER() OVER (ORDER BY s.sequence_no DESC),s.step_key,
                    s.compensation_tool_key,s.input_data,s.output_data,
                    CASE WHEN s.compensation_tool_key IS NULL THEN 'NOT_COMPENSATABLE'
                      ELSE 'COMPENSATION_PENDING' END
                  FROM workflow.workflow_step s
                  WHERE s.workflow_id=:workflow AND s.status='SUCCEEDED' AND s.side_effect=true
                  ON CONFLICT(saga_id,workflow_step_id) DO NOTHING
                """), {"saga": saga_id, "workflow": row.workflow_id})
                pending = await self.session.execute(text("""
                  SELECT COUNT(*) FROM workflow.saga_step
                  WHERE saga_id=:saga AND status='COMPENSATION_PENDING'
                """), {"saga": saga_id})
                workflow_status = "COMPENSATING" if pending.scalar_one() else "COMPENSATION_FAILED"
                await self.session.execute(text("""
                  UPDATE workflow.saga_instance SET status=:status
                  WHERE saga_id=:saga
                """), {"saga": saga_id, "status": workflow_status})
                await self.session.execute(text("""
                  UPDATE workflow.business_workflow SET status=:status,
                    version=version+1,updated_at=now() WHERE workflow_id=:workflow
                """), {"workflow": row.workflow_id, "status": workflow_status})
                if workflow_status == "COMPENSATING":
                    await self._outbox(str(row.workflow_id), "COMPENSATION_REQUESTED",
                                       {"saga_id": str(saga_id)})
        await self._event(row.workflow_id, "STEP_FAILED", None,
                          {"step_id": step_id, "step_status": status,
                           "workflow_status": workflow_status, "error": error})
        await self.session.commit()
        return workflow_status

    async def save_checkpoint(self, principal: Principal, workflow_id: str, *,
                              current_step_key: str | None, state_data: dict) -> dict:
        if "workflow.manage" not in principal.permissions:
            raise PermissionError("workflow.manage permission is required")
        current = await self._owned_workflow(principal, workflow_id)
        if current is None:
            raise LookupError("Workflow not found")
        number_result = await self.session.execute(text("""
          SELECT COALESCE(MAX(checkpoint_no),0)+1
          FROM workflow.workflow_checkpoint WHERE workflow_id=CAST(:id AS uuid)
        """), {"id": workflow_id})
        checkpoint_no = number_result.scalar_one()
        checkpoint_id = uuid4()
        await self.session.execute(text("""
          INSERT INTO workflow.workflow_checkpoint(
            checkpoint_id,workflow_id,checkpoint_no,workflow_version,current_step_key,state_data)
          VALUES(:id,CAST(:workflow AS uuid),:number,:version,:step,CAST(:state AS jsonb))
        """), {"id": checkpoint_id, "workflow": workflow_id, "number": checkpoint_no,
               "version": current["version"], "step": current_step_key,
               "state": json.dumps(state_data, ensure_ascii=False)})
        await self.session.commit()
        return {"checkpoint_id": str(checkpoint_id), "checkpoint_no": checkpoint_no}

    async def create_human_task(self, principal: Principal, workflow_id: str, *,
                                task_type: str, title: str, instructions: str | None = None,
                                assigned_role: str | None = None,
                                assigned_user_id: str | None = None,
                                request_data: dict | None = None,
                                due_at: datetime | None = None,
                                waiting_status: str = "WAITING_APPROVAL") -> dict:
        if "workflow.manage" not in principal.permissions:
            raise PermissionError("workflow.manage permission is required")
        current = await self._owned_workflow(principal, workflow_id)
        if current is None:
            raise LookupError("Workflow not found")
        if waiting_status not in {"WAITING_APPROVAL", "WAITING_USER", "WAITING_CONFIRMATION"}:
            raise ValueError("Unsupported human wait status")
        WorkflowEngine.validate_transition(current["status"], waiting_status)
        task_id = uuid4()
        await self.session.execute(text("""
          INSERT INTO workflow.human_task(
            human_task_id,workflow_id,task_type,title,instructions,assigned_role,
            assigned_user_id,requested_by,request_data,due_at)
          VALUES(:id,CAST(:workflow AS uuid),:type,:title,:instructions,:role,
            CAST(:assignee AS uuid),CAST(:requester AS uuid),CAST(:data AS jsonb),:due)
        """), {"id": task_id, "workflow": workflow_id, "type": task_type,
               "title": title, "instructions": instructions, "role": assigned_role,
               "assignee": assigned_user_id, "requester": principal.user_id,
               "data": json.dumps(request_data or {}, ensure_ascii=False), "due": due_at})
        await self.session.execute(text("""
          UPDATE workflow.business_workflow
          SET status=:status,suspended_reason=:reason,version=version+1,updated_at=now()
          WHERE workflow_id=CAST(:id AS uuid)
        """), {"id": workflow_id, "status": waiting_status, "reason": title})
        await self._event(workflow_id, "HUMAN_TASK_CREATED", principal.user_id,
                          {"human_task_id": str(task_id), "waiting_status": waiting_status})
        await self._outbox(workflow_id, "HUMAN_TASK_CREATED",
                           {"human_task_id": str(task_id), "title": title})
        await self.session.commit()
        return {"human_task_id": str(task_id), "status": "PENDING",
                "workflow_status": waiting_status}

    async def resolve_human_task(self, principal: Principal, human_task_id: str, *,
                                 decision: str, comment: str | None = None,
                                 decision_data: dict | None = None) -> dict:
        if "workflow.approve" not in principal.permissions:
            raise PermissionError("workflow.approve permission is required")
        if decision not in {"APPROVED", "REJECTED", "INFO_REQUESTED"}:
            raise ValueError("Unsupported human task decision")
        result = await self.session.execute(text("""
          SELECT h.workflow_id,h.status,w.status AS workflow_status
          FROM workflow.human_task h
          JOIN workflow.business_workflow w ON w.workflow_id=h.workflow_id
          WHERE h.human_task_id=CAST(:id AS uuid)
            AND w.tenant_id=CAST(:tenant AS uuid)
            AND w.dealership_id=CAST(:dealer AS uuid)
            AND (h.assigned_user_id=CAST(:user AS uuid)
              OR (h.assigned_user_id IS NULL AND
                  (h.assigned_role IS NULL OR
                   h.assigned_role=ANY(CAST(:roles AS text[])))))
          FOR UPDATE OF h,w
        """), {"id": human_task_id, "tenant": principal.tenant_id,
               "dealer": principal.dealership_id, "user": principal.user_id,
               "roles": list(getattr(principal, "roles", frozenset()))})
        row = result.mappings().first()
        if row is None:
            raise LookupError("Human task not found or not assigned to this user")
        if row["status"] != "PENDING":
            raise ValueError("Human task has already been resolved")
        target = {"APPROVED": "RUNNING", "REJECTED": "FAILED",
                  "INFO_REQUESTED": "WAITING_USER"}[decision]
        WorkflowEngine.validate_transition(row["workflow_status"], target)
        data = dict(decision_data or {})
        if comment:
            data["comment"] = comment
        await self.session.execute(text("""
          UPDATE workflow.human_task
          SET status=:decision,decision_data=CAST(:data AS jsonb),
              resolved_by=CAST(:user AS uuid),resolved_at=now()
          WHERE human_task_id=CAST(:id AS uuid)
        """), {"id": human_task_id, "decision": decision,
               "data": json.dumps(data, ensure_ascii=False), "user": principal.user_id})
        await self.session.execute(text("""
          UPDATE workflow.business_workflow
          SET status=:target,suspended_reason=NULL,version=version+1,updated_at=now()
          WHERE workflow_id=:workflow
        """), {"workflow": row["workflow_id"], "target": target})
        await self._event(row["workflow_id"], "HUMAN_TASK_RESOLVED", principal.user_id,
                          {"human_task_id": human_task_id, "decision": decision})
        if target == "RUNNING":
            await self._outbox(row["workflow_id"], "WORKFLOW_RESUME_REQUESTED",
                               {"human_task_id": human_task_id})
        await self.session.commit()
        return {"human_task_id": human_task_id, "decision": decision,
                "workflow_status": target}

    async def begin_compensation(self, principal: Principal, workflow_id: str,
                                 failure_reason: dict) -> dict:
        if "workflow.manage" not in principal.permissions:
            raise PermissionError("workflow.manage permission is required")
        current = await self._owned_workflow(principal, workflow_id)
        if current is None:
            raise LookupError("Workflow not found")
        WorkflowEngine.validate_transition(current["status"], "COMPENSATING")
        saga_id = uuid4()
        await self.session.execute(text("""
          INSERT INTO workflow.saga_instance(saga_id,workflow_id,status,failure_reason)
          VALUES(:id,CAST(:workflow AS uuid),'COMPENSATING',CAST(:reason AS jsonb))
          ON CONFLICT(workflow_id) DO UPDATE SET status='COMPENSATING',
            failure_reason=EXCLUDED.failure_reason,finished_at=NULL
        """), {"id": saga_id, "workflow": workflow_id,
               "reason": json.dumps(failure_reason, ensure_ascii=False)})
        actual_id = await self.session.execute(text("""
          SELECT saga_id FROM workflow.saga_instance WHERE workflow_id=CAST(:id AS uuid)
        """), {"id": workflow_id})
        saga_id = actual_id.scalar_one()
        await self.session.execute(text("""
          INSERT INTO workflow.saga_step(
            saga_step_id,saga_id,workflow_step_id,sequence_no,forward_tool_key,
            compensation_tool_key,forward_request,forward_response,status)
          SELECT gen_random_uuid(),:saga,s.step_id,
            ROW_NUMBER() OVER (ORDER BY s.sequence_no DESC),s.step_key,
            s.compensation_tool_key,s.input_data,s.output_data,
            CASE WHEN s.compensation_tool_key IS NULL THEN 'NOT_COMPENSATABLE'
              ELSE 'COMPENSATION_PENDING' END
          FROM workflow.workflow_step s
          WHERE s.workflow_id=CAST(:workflow AS uuid)
            AND s.status='SUCCEEDED' AND s.side_effect=true
          ON CONFLICT(saga_id,workflow_step_id) DO NOTHING
        """), {"saga": saga_id, "workflow": workflow_id})
        await self.session.execute(text("""
          UPDATE workflow.saga_step
          SET status='COMPENSATION_PENDING',lease_owner=NULL,lease_expires_at=NULL,
              next_attempt_at=NULL,updated_at=now()
          WHERE saga_id=:saga AND status='COMPENSATION_FAILED'
            AND attempt_count<max_attempts
        """), {"saga": saga_id})
        count_result = await self.session.execute(text("""
          SELECT COUNT(*) AS total,
                 COUNT(*) FILTER (WHERE status='COMPENSATION_PENDING') AS pending
          FROM workflow.saga_step WHERE saga_id=:saga
        """), {"saga": saga_id})
        counts = count_result.mappings().one()
        if counts["total"] == 0:
            final_status = "COMPENSATED"
        elif counts["pending"] == 0:
            final_status = "COMPENSATION_FAILED"
        else:
            final_status = "COMPENSATING"
        await self.session.execute(text("""
          UPDATE workflow.saga_instance SET status=:status,
            finished_at=CASE WHEN :is_compensated THEN now() ELSE NULL END
          WHERE saga_id=:saga
        """), {"saga": saga_id, "status": final_status,
             "is_compensated": final_status == "COMPENSATED"})
        await self.session.execute(text("""
          UPDATE workflow.business_workflow SET status=:status,
            last_error=CAST(:reason AS jsonb),version=version+1,updated_at=now()
          WHERE workflow_id=CAST(:workflow AS uuid)
        """), {"workflow": workflow_id, "status": final_status,
               "reason": json.dumps(failure_reason, ensure_ascii=False)})
        await self._event(workflow_id, "COMPENSATION_STARTED", principal.user_id,
                          {"saga_id": str(saga_id), "reason": failure_reason,
                           "status": final_status})
        if final_status == "COMPENSATING":
            await self._outbox(workflow_id, "COMPENSATION_REQUESTED", {"saga_id": str(saga_id)})
        await self.session.commit()
        return {"saga_id": str(saga_id), "status": final_status}

    async def claim_compensation_step(self, saga_id: str, worker_id: str,
                                      lease_seconds: int = 60) -> dict | None:
        result = await self.session.execute(text("""
          WITH candidate AS (
            SELECT saga_step_id FROM workflow.saga_step
            WHERE saga_id=CAST(:saga AS uuid)
              AND (status='COMPENSATION_PENDING' OR
                   (status='COMPENSATING' AND lease_expires_at<now()))
              AND (next_attempt_at IS NULL OR next_attempt_at<=now())
              AND (lease_expires_at IS NULL OR lease_expires_at<now())
            ORDER BY sequence_no LIMIT 1 FOR UPDATE SKIP LOCKED
          )
          UPDATE workflow.saga_step s
          SET status='COMPENSATING',attempt_count=attempt_count+1,
              lease_owner=:worker,
              lease_expires_at=now()+make_interval(secs=>:lease_seconds),updated_at=now()
          FROM candidate c WHERE s.saga_step_id=c.saga_step_id
          RETURNING s.saga_step_id::text,s.workflow_step_id::text,
                    s.compensation_tool_key,s.compensation_request,s.forward_request,
                    s.forward_response,s.idempotency_key,s.attempt_count,s.max_attempts
        """), {"saga": saga_id, "worker": worker_id,
               "lease_seconds": max(10, min(lease_seconds, 900))})
        row = result.mappings().first()
        await self.session.commit()
        return dict(row) if row else None

    async def complete_compensation_step(self, saga_step_id: str, worker_id: str, *,
                                         success: bool, response: dict | None = None,
                                         error: dict | None = None, retryable: bool = False,
                                         retry_delay_seconds: int = 10) -> str:
        result = await self.session.execute(text("""
          SELECT saga_id,attempt_count,max_attempts
          FROM workflow.saga_step
          WHERE saga_step_id=CAST(:id AS uuid) AND status='COMPENSATING'
            AND lease_owner=:worker FOR UPDATE
        """), {"id": saga_step_id, "worker": worker_id})
        row = result.first()
        if row is None:
            await self.session.rollback()
            raise RuntimeError("Compensation step lease is missing or expired")
        will_retry = (not success) and retryable and row.attempt_count < row.max_attempts
        status = "COMPENSATED" if success else (
            "COMPENSATION_PENDING" if will_retry else "COMPENSATION_FAILED"
        )
        await self.session.execute(text("""
          UPDATE workflow.saga_step
          SET status=:status,compensation_response=CAST(:response AS jsonb),
              last_error=CAST(:error AS jsonb),
              next_attempt_at=CASE WHEN :retry THEN now()+make_interval(secs=>:delay)
                ELSE NULL END,lease_owner=NULL,lease_expires_at=NULL,updated_at=now()
          WHERE saga_step_id=CAST(:id AS uuid)
        """), {"id": saga_step_id, "status": status,
               "response": json.dumps(response, ensure_ascii=False) if response is not None else None,
               "error": json.dumps(error, ensure_ascii=False) if error is not None else None,
               "retry": will_retry, "delay": max(1, min(retry_delay_seconds, 3600))})
        saga_id = row.saga_id
        if success:
            await self.session.execute(text("""
              UPDATE workflow.workflow_step ws SET status='COMPENSATED',updated_at=now()
              FROM workflow.saga_step ss
              WHERE ss.saga_step_id=CAST(:id AS uuid) AND ws.step_id=ss.workflow_step_id
            """), {"id": saga_step_id})
        counts_result = await self.session.execute(text("""
          SELECT COUNT(*) FILTER (WHERE status IN ('COMPENSATION_PENDING','COMPENSATING')) AS pending,
                 COUNT(*) FILTER (WHERE status IN ('COMPENSATION_FAILED','NOT_COMPENSATABLE')) AS failed
          FROM workflow.saga_step WHERE saga_id=:saga
        """), {"saga": saga_id})
        counts = counts_result.mappings().one()
        if counts["pending"] == 0:
            final_status = "COMPENSATION_FAILED" if counts["failed"] else "COMPENSATED"
            await self.session.execute(text("""
              UPDATE workflow.saga_instance SET status=:status,
                finished_at=CASE WHEN :is_compensated THEN now() ELSE NULL END
              WHERE saga_id=:saga
            """), {"saga": saga_id, "status": final_status,
                   "is_compensated": final_status == "COMPENSATED"})
            await self.session.execute(text("""
              UPDATE workflow.business_workflow SET status=:status,
                version=version+1,updated_at=now()
              WHERE workflow_id=(SELECT workflow_id FROM workflow.saga_instance WHERE saga_id=:saga)
            """), {"saga": saga_id,
                   "status": "COMPENSATED" if final_status == "COMPENSATED"
                   else "COMPENSATION_FAILED"})
        await self.session.commit()
        return status

