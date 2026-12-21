from app.workflow.state import WorkflowState, WorkflowStatus

class WorkflowEngine:
    """State transition guard; persistence and business adapters are supplied by deployments."""
    _allowed = {
      WorkflowStatus.PENDING:{WorkflowStatus.RUNNING,WorkflowStatus.CANCELLED},
      WorkflowStatus.RUNNING:{WorkflowStatus.WAITING_CONFIRMATION,WorkflowStatus.SUCCEEDED,WorkflowStatus.FAILED,WorkflowStatus.CANCELLED},
      WorkflowStatus.WAITING_CONFIRMATION:{WorkflowStatus.RUNNING,WorkflowStatus.CANCELLED},
      WorkflowStatus.SUCCEEDED:set(), WorkflowStatus.FAILED:set(), WorkflowStatus.CANCELLED:set()
    }
    def transition(self, state: WorkflowState, target: WorkflowStatus) -> WorkflowState:
        if target not in self._allowed[state.status]: raise ValueError(f"Invalid workflow transition: {state.status} -> {target}")
        state.status=target; state.version += 1
        return state
