from enum import StrEnum


class WorkflowStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    WAITING_CONFIRMATION = "WAITING_CONFIRMATION"
    WAITING_USER = "WAITING_USER"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    WAITING_EXTERNAL = "WAITING_EXTERNAL"
    RETRY_PENDING = "RETRY_PENDING"
    COMPENSATING = "COMPENSATING"
    COMPENSATION_FAILED = "COMPENSATION_FAILED"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    COMPENSATED = "COMPENSATED"
    CANCELLED = "CANCELLED"


class WorkflowEngine:
    ALLOWED = {
        WorkflowStatus.PENDING: {WorkflowStatus.RUNNING, WorkflowStatus.CANCELLED},
        WorkflowStatus.RUNNING: {
            WorkflowStatus.WAITING_CONFIRMATION, WorkflowStatus.WAITING_USER,
            WorkflowStatus.WAITING_APPROVAL, WorkflowStatus.WAITING_EXTERNAL,
            WorkflowStatus.RETRY_PENDING, WorkflowStatus.SUCCEEDED, WorkflowStatus.FAILED,
            WorkflowStatus.COMPENSATING, WorkflowStatus.CANCELLED,
        },
        WorkflowStatus.WAITING_CONFIRMATION: {
            WorkflowStatus.RUNNING, WorkflowStatus.WAITING_USER, WorkflowStatus.FAILED,
            WorkflowStatus.COMPENSATING, WorkflowStatus.CANCELLED,
        },
        WorkflowStatus.WAITING_USER: {
            WorkflowStatus.RUNNING, WorkflowStatus.WAITING_APPROVAL, WorkflowStatus.FAILED,
            WorkflowStatus.COMPENSATING, WorkflowStatus.CANCELLED,
        },
        WorkflowStatus.WAITING_APPROVAL: {
            WorkflowStatus.RUNNING, WorkflowStatus.WAITING_USER, WorkflowStatus.FAILED,
            WorkflowStatus.COMPENSATING, WorkflowStatus.CANCELLED,
        },
        WorkflowStatus.WAITING_EXTERNAL: {
            WorkflowStatus.RUNNING, WorkflowStatus.RETRY_PENDING, WorkflowStatus.FAILED,
            WorkflowStatus.COMPENSATING, WorkflowStatus.CANCELLED,
        },
        WorkflowStatus.RETRY_PENDING: {
            WorkflowStatus.RUNNING, WorkflowStatus.FAILED, WorkflowStatus.COMPENSATING,
            WorkflowStatus.CANCELLED,
        },
        WorkflowStatus.COMPENSATING: {
            WorkflowStatus.COMPENSATED, WorkflowStatus.COMPENSATION_FAILED,
        },
        WorkflowStatus.COMPENSATION_FAILED: {
            WorkflowStatus.COMPENSATING, WorkflowStatus.CANCELLED,
        },
        WorkflowStatus.FAILED: {WorkflowStatus.COMPENSATING},
        WorkflowStatus.SUCCEEDED: set(),
        WorkflowStatus.COMPENSATED: set(),
        WorkflowStatus.CANCELLED: set(),
    }

    @classmethod
    def validate_transition(cls, current: str, target: str) -> None:
        try:
            source = WorkflowStatus(current)
            destination = WorkflowStatus(target)
        except ValueError as exc:
            raise ValueError("Unknown workflow status") from exc
        if destination not in cls.ALLOWED[source]:
            raise ValueError(f"Invalid workflow transition: {source} -> {destination}")
