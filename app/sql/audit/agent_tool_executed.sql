-- name: audit.agent_tool_executed
INSERT INTO audit.agent_event(
    tenant_id, dealership_id, user_id, task_id, event_type, event_data
)
VALUES(
    CAST(:tenant AS uuid), CAST(:dealer AS uuid), CAST(:user AS uuid),
    CAST(:task AS uuid), 'TOOL_EXECUTED', CAST(:data AS jsonb)
)
