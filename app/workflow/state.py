from enum import StrEnum

class WorkflowStatus(StrEnum):
    PENDING="PENDING"
    RUNNING="RUNNING"
    WAITING_CONFIRMATION="WAITING_CONFIRMATION"
    SUCCEEDED="SUCCEEDED"
    FAILED="FAILED"
    CANCELLED="CANCELLED"

class WorkflowEngine:
    ALLOWED={
        WorkflowStatus.PENDING:{WorkflowStatus.RUNNING,WorkflowStatus.CANCELLED},
        WorkflowStatus.RUNNING:{WorkflowStatus.WAITING_CONFIRMATION,WorkflowStatus.SUCCEEDED,
                                WorkflowStatus.FAILED,WorkflowStatus.CANCELLED},
        WorkflowStatus.WAITING_CONFIRMATION:{WorkflowStatus.RUNNING,WorkflowStatus.CANCELLED},
        WorkflowStatus.SUCCEEDED:set(),
        WorkflowStatus.FAILED:set(),
        WorkflowStatus.CANCELLED:set(),
    }

    @classmethod
    def validate_transition(cls,current: str,target: str) -> None:
        try:
            source=WorkflowStatus(current)
            destination=WorkflowStatus(target)
        except ValueError as exc:
            raise ValueError("Unknown workflow status") from exc
        if destination not in cls.ALLOWED[source]:
            raise ValueError(f"Invalid workflow transition: {source} -> {destination}")
