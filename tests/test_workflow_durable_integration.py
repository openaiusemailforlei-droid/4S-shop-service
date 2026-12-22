from __future__ import annotations

import os
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.security import Principal
from app.workflow.durable import DurableWorkflowRepository
from app.workflow.repository import WorkflowRepository


DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="TEST_DATABASE_URL is required for durable workflow integration tests",
)


@pytest.mark.asyncio
async def test_durable_step_failure_runs_saga_compensation():
    engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    tenant, dealership, user = str(uuid4()), str(uuid4()), str(uuid4())
    principal = Principal(
        tenant, dealership, user,
        frozenset({"workflow.create", "workflow.manage", "workflow.approve"}),
    )
    workflow_id = None
    try:
        async with factory() as session:
            workflow_repo = WorkflowRepository(session)
            durable = DurableWorkflowRepository(session)
            created = await workflow_repo.create(principal, "INTEGRATION_SAGA", {})
            workflow_id = created["workflow_id"]
            await workflow_repo.transition(principal, workflow_id, "RUNNING", 1)

            first = await durable.create_step(
                principal, workflow_id, step_key="reserve_slot", sequence_no=1,
                input_data={"slot_id": "SLOT-1"}, side_effect=True,
                idempotency_key=f"{workflow_id}:reserve-slot",
                compensation_tool_key="appointment.release_slot",
            )
            await durable.create_step(
                principal, workflow_id, step_key="create_booking", sequence_no=2,
                input_data={"customer_id": "C-1"}, side_effect=False,
            )

            step_one = await durable.claim_next_step(workflow_id, "worker-1")
            assert step_one["step_id"] == first["step_id"]
            assert await durable.complete_step(
                step_one["step_id"], "worker-1", {"reservation_id": "R-1"}
            )

            step_two = await durable.claim_next_step(workflow_id, "worker-1")
            assert step_two["step_key"] == "create_booking"
            status = await durable.fail_step(
                step_two["step_id"], "worker-1",
                {"code": "DMS_UNAVAILABLE"}, retryable=False,
            )
            assert status == "COMPENSATING"

            saga = await session.execute(
                text("""
                  SELECT saga_id::text FROM workflow.saga_instance
                  WHERE workflow_id=CAST(:id AS uuid)
                """),
                {"id": workflow_id},
            )
            saga_id = saga.scalar_one()
            compensation = await durable.claim_compensation_step(saga_id, "worker-2")
            assert compensation["compensation_tool_key"] == "appointment.release_slot"
            result = await durable.complete_compensation_step(
                compensation["saga_step_id"], "worker-2",
                success=True, response={"released": True},
            )
            assert result == "COMPENSATED"

            workflow = await workflow_repo.get(principal, workflow_id)
            assert workflow["status"] == "COMPENSATED"
    finally:
        if workflow_id:
            async with factory() as session:
                await session.execute(
                    text("DELETE FROM workflow.business_workflow WHERE workflow_id=CAST(:id AS uuid)"),
                    {"id": workflow_id},
                )
                await session.commit()
        await engine.dispose()
