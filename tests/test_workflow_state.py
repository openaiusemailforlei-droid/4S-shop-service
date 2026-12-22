import pytest

from app.workflow.state import WorkflowEngine


def test_workflow_allows_pending_to_running():
    WorkflowEngine.validate_transition("PENDING", "RUNNING")


def test_workflow_rejects_terminal_restart():
    with pytest.raises(ValueError):
        WorkflowEngine.validate_transition("SUCCEEDED", "RUNNING")


def test_workflow_allows_waiting_confirmation_resume():
    WorkflowEngine.validate_transition("WAITING_CONFIRMATION", "RUNNING")


def test_workflow_can_suspend_for_approval_and_resume():
    WorkflowEngine.validate_transition("RUNNING", "WAITING_APPROVAL")
    WorkflowEngine.validate_transition("WAITING_APPROVAL", "RUNNING")


def test_workflow_can_retry_and_resume():
    WorkflowEngine.validate_transition("RUNNING", "RETRY_PENDING")
    WorkflowEngine.validate_transition("RETRY_PENDING", "RUNNING")


def test_failed_workflow_can_enter_compensation():
    WorkflowEngine.validate_transition("FAILED", "COMPENSATING")
    WorkflowEngine.validate_transition("COMPENSATING", "COMPENSATED")


def test_compensation_failure_can_be_retried():
    WorkflowEngine.validate_transition("COMPENSATING", "COMPENSATION_FAILED")
    WorkflowEngine.validate_transition("COMPENSATION_FAILED", "COMPENSATING")
