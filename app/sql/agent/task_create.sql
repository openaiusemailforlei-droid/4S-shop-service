-- name: agent.task.create
INSERT INTO agent.agent_task(
    task_id, session_id, tenant_id, dealership_id, user_id, user_message, status
)
VALUES(
    :id, CAST(:session AS uuid), CAST(:tenant AS uuid), CAST(:dealer AS uuid),
    CAST(:user AS uuid), :message, 'RECEIVED'
)
