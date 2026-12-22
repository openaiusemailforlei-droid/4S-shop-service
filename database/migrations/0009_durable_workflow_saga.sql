ALTER TABLE workflow.business_workflow
  ADD COLUMN IF NOT EXISTS suspended_reason TEXT,
  ADD COLUMN IF NOT EXISTS resume_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS attempt_count INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS next_attempt_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS lease_owner VARCHAR(160),
  ADD COLUMN IF NOT EXISTS lease_expires_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS last_error JSONB,
  ADD COLUMN IF NOT EXISTS cancel_requested BOOLEAN NOT NULL DEFAULT false;

CREATE TABLE IF NOT EXISTS workflow.workflow_step (
  step_id UUID PRIMARY KEY,
  workflow_id UUID NOT NULL REFERENCES workflow.business_workflow(workflow_id) ON DELETE CASCADE,
  step_key VARCHAR(160) NOT NULL,
  sequence_no INTEGER NOT NULL,
  status VARCHAR(32) NOT NULL DEFAULT 'PENDING'
    CHECK (status IN ('PENDING','READY','RUNNING','SUCCEEDED','FAILED','RETRY_PENDING',
      'WAITING_USER','WAITING_APPROVAL','WAITING_EXTERNAL','COMPENSATING','COMPENSATED',
      'COMPENSATION_FAILED','CANCELLED','SKIPPED')),
  input_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  output_data JSONB,
  error_data JSONB,
  idempotency_key VARCHAR(200),
  side_effect BOOLEAN NOT NULL DEFAULT false,
  compensation_tool_key VARCHAR(160),
  attempt_count INTEGER NOT NULL DEFAULT 0,
  max_attempts INTEGER NOT NULL DEFAULT 3,
  next_attempt_at TIMESTAMPTZ,
  lease_owner VARCHAR(160),
  lease_expires_at TIMESTAMPTZ,
  started_at TIMESTAMPTZ,
  finished_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(workflow_id, step_key),
  UNIQUE(workflow_id, sequence_no)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_workflow_step_idempotency
  ON workflow.workflow_step(workflow_id, idempotency_key) WHERE idempotency_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_workflow_step_claim
  ON workflow.workflow_step(status, next_attempt_at, sequence_no);

CREATE TABLE IF NOT EXISTS workflow.workflow_checkpoint (
  checkpoint_id UUID PRIMARY KEY,
  workflow_id UUID NOT NULL REFERENCES workflow.business_workflow(workflow_id) ON DELETE CASCADE,
  checkpoint_no INTEGER NOT NULL,
  workflow_version INTEGER NOT NULL,
  current_step_key VARCHAR(160),
  state_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(workflow_id, checkpoint_no)
);
CREATE INDEX IF NOT EXISTS ix_workflow_checkpoint_latest
  ON workflow.workflow_checkpoint(workflow_id, checkpoint_no DESC);

CREATE TABLE IF NOT EXISTS workflow.human_task (
  human_task_id UUID PRIMARY KEY,
  workflow_id UUID NOT NULL REFERENCES workflow.business_workflow(workflow_id) ON DELETE CASCADE,
  step_id UUID REFERENCES workflow.workflow_step(step_id) ON DELETE SET NULL,
  task_type VARCHAR(40) NOT NULL,
  status VARCHAR(24) NOT NULL DEFAULT 'PENDING'
    CHECK (status IN ('PENDING','APPROVED','REJECTED','INFO_REQUESTED','CANCELLED','TIMED_OUT')),
  title VARCHAR(300) NOT NULL,
  instructions TEXT,
  assigned_role VARCHAR(120),
  assigned_user_id UUID,
  requested_by UUID NOT NULL,
  request_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  decision_data JSONB,
  due_at TIMESTAMPTZ,
  resolved_by UUID,
  resolved_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_human_task_inbox
  ON workflow.human_task(status, assigned_role, assigned_user_id, due_at);

CREATE TABLE IF NOT EXISTS workflow.saga_instance (
  saga_id UUID PRIMARY KEY,
  workflow_id UUID NOT NULL UNIQUE REFERENCES workflow.business_workflow(workflow_id) ON DELETE CASCADE,
  status VARCHAR(32) NOT NULL DEFAULT 'RUNNING'
    CHECK (status IN ('RUNNING','COMPENSATING','COMPENSATED','COMPENSATION_FAILED')),
  failure_reason JSONB,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS workflow.saga_step (
  saga_step_id UUID PRIMARY KEY,
  saga_id UUID NOT NULL REFERENCES workflow.saga_instance(saga_id) ON DELETE CASCADE,
  workflow_step_id UUID NOT NULL REFERENCES workflow.workflow_step(step_id) ON DELETE CASCADE,
  sequence_no INTEGER NOT NULL,
  forward_tool_key VARCHAR(160) NOT NULL,
  compensation_tool_key VARCHAR(160),
  forward_request JSONB NOT NULL DEFAULT '{}'::jsonb,
  forward_response JSONB,
  compensation_request JSONB,
  compensation_response JSONB,
  status VARCHAR(32) NOT NULL DEFAULT 'PENDING'
    CHECK (status IN ('PENDING','FORWARD_SUCCEEDED','COMPENSATION_PENDING',
      'COMPENSATING','COMPENSATED','COMPENSATION_FAILED','NOT_COMPENSATABLE')),
  idempotency_key VARCHAR(200),
  attempt_count INTEGER NOT NULL DEFAULT 0,
  last_error JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(saga_id, workflow_step_id),
  UNIQUE(saga_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS workflow.workflow_event (
  event_id BIGSERIAL PRIMARY KEY,
  workflow_id UUID NOT NULL REFERENCES workflow.business_workflow(workflow_id) ON DELETE CASCADE,
  event_type VARCHAR(100) NOT NULL,
  from_status VARCHAR(32),
  to_status VARCHAR(32),
  actor_user_id UUID,
  event_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_workflow_event_history
  ON workflow.workflow_event(workflow_id, event_id DESC);

CREATE TABLE IF NOT EXISTS workflow.outbox_event (
  event_id UUID PRIMARY KEY,
  aggregate_id UUID NOT NULL,
  event_type VARCHAR(120) NOT NULL,
  payload JSONB NOT NULL,
  status VARCHAR(24) NOT NULL DEFAULT 'PENDING'
    CHECK (status IN ('PENDING','PROCESSING','PUBLISHED','FAILED')),
  attempt_count INTEGER NOT NULL DEFAULT 0,
  available_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  locked_until TIMESTAMPTZ,
  last_error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  published_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_workflow_outbox_pending
  ON workflow.outbox_event(status, available_at, created_at);

ALTER TABLE workflow.saga_step
  ADD COLUMN IF NOT EXISTS max_attempts INTEGER NOT NULL DEFAULT 3,
  ADD COLUMN IF NOT EXISTS next_attempt_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS lease_owner VARCHAR(160),
  ADD COLUMN IF NOT EXISTS lease_expires_at TIMESTAMPTZ;
