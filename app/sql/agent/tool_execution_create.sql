-- name: agent.tool_execution.create
INSERT INTO agent.tool_execution(
    execution_id, task_id, tool_key, tenant_id, dealership_id, user_id,
    status, request_data, response_data, finished_at
)
VALUES(
    :id, CAST(:task AS uuid), :tool, CAST(:tenant AS uuid), CAST(:dealer AS uuid),
    CAST(:user AS uuid), :status, CAST(:request AS jsonb), CAST(:response AS jsonb), now()
)
