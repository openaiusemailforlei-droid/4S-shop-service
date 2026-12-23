-- name: agent.task.update_status
UPDATE agent.agent_task
SET status = :status, task_state = CAST(:state AS jsonb), updated_at = now()
WHERE task_id = CAST(:id AS uuid)
