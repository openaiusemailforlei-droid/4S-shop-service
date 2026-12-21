import pytest
from app.workflow.state import WorkflowEngine

def test_workflow_allows_pending_to_running():
    WorkflowEngine.validate_transition("PENDING","RUNNING")

def test_workflow_rejects_terminal_restart():
    with pytest.raises(ValueError):
        WorkflowEngine.validate_transition("SUCCEEDED","RUNNING")

def test_workflow_allows_waiting_confirmation_resume():
    WorkflowEngine.validate_transition("WAITING_CONFIRMATION","RUNNING")
