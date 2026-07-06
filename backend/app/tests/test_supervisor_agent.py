import asyncio
import unittest
from datetime import datetime
from unittest.mock import AsyncMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.agents.supervisor.failure_manager import FailureManager
from app.agents.supervisor.retry_manager import RetryManager
from app.agents.supervisor.state_machine import (
    InvalidWorkflowTransition,
    WorkflowState,
    WorkflowStateMachine,
)
from app.agents.supervisor.summary_service import WorkflowSummaryService
from app.models.agent_execution import AgentExecution
from app.models.analytics_log import AnalyticsLog
from app.models.approval import Approval
from app.models.base import Base
from app.models.communication_log import CommunicationLog
from app.models.customer_email import CustomerEmail
from app.models.customer_response import CustomerResponse
from app.models.dealer import Dealer
from app.models.email_history import EmailHistory
from app.models.inventory import Inventory
from app.models.inventory_history import InventoryHistory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.response_template import ResponseTemplate
from app.models.supplier_reply import SupplierReply
from app.models.user import User
from app.models.workflow_log import WorkflowLog


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


class SupervisorTestCase(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

    def tearDown(self):
        self.db.close()

    def create_workflow(self, status="running"):
        workflow = WorkflowLog(
            workflow_name="Supervisor Test Workflow",
            status=status,
            trigger_type="manual",
            logs=[],
        )
        self.db.add(workflow)
        self.db.commit()
        self.db.refresh(workflow)
        return workflow


class TestWorkflowStateMachine(unittest.TestCase):
    def test_valid_state_transitions(self):
        self.assertEqual(
            WorkflowStateMachine.transition(WorkflowState.CREATED, WorkflowState.RUNNING),
            WorkflowState.RUNNING,
        )
        self.assertEqual(
            WorkflowStateMachine.transition(WorkflowState.RUNNING, WorkflowState.WAITING),
            WorkflowState.WAITING,
        )
        self.assertEqual(
            WorkflowStateMachine.transition(WorkflowState.WAITING, WorkflowState.RUNNING),
            WorkflowState.RUNNING,
        )
        self.assertEqual(
            WorkflowStateMachine.transition(WorkflowState.RUNNING, WorkflowState.COMPLETED),
            WorkflowState.COMPLETED,
        )

    def test_invalid_terminal_transition_raises(self):
        with self.assertRaises(InvalidWorkflowTransition):
            WorkflowStateMachine.transition(WorkflowState.COMPLETED, WorkflowState.RUNNING)


class TestRetryManager(unittest.TestCase):
    def test_retry_decision_stops_after_limit(self):
        manager = RetryManager(max_retries=2)
        first = manager.get_decision(0)
        second = manager.get_decision(1)
        exhausted = manager.get_decision(2)

        self.assertTrue(first.should_retry)
        self.assertEqual(first.retry_count, 1)
        self.assertTrue(second.should_retry)
        self.assertEqual(second.retry_count, 2)
        self.assertFalse(exhausted.should_retry)

    def test_retry_run_recovers_after_transient_failure(self):
        manager = RetryManager(max_retries=2)
        calls = {"count": 0}
        retries = []

        async def flaky():
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("temporary failure")
            return "ok"

        def on_retry(retry_count, exc):
            retries.append((retry_count, str(exc)))

        with patch("app.agents.supervisor.retry_manager.asyncio.sleep", new=AsyncMock()):
            result = run(manager.run("flaky", flaky, on_retry=on_retry))

        self.assertEqual(result, "ok")
        self.assertEqual(calls["count"], 2)
        self.assertEqual(retries[0][0], 1)
        self.assertIn("temporary failure", retries[0][1])


class TestFailureRecovery(SupervisorTestCase):
    def test_failure_manager_marks_workflow_failed(self):
        workflow = self.create_workflow(status=WorkflowState.RUNNING.value)

        FailureManager.record_failure(
            self.db,
            workflow,
            current_agent="Inventory Agent",
            error="reservation failed",
            retry_count=2,
        )

        self.db.refresh(workflow)
        self.assertEqual(workflow.status, WorkflowState.FAILED.value)
        self.assertIsNotNone(workflow.completed_at)
        self.assertTrue(
            any(entry["event"] == "SUPERVISOR_FAILURE_RECORDED" for entry in workflow.logs)
        )


class TestWorkflowSummaryService(SupervisorTestCase):
    def test_summary_includes_state_agent_elapsed_failures_and_retries(self):
        workflow = self.create_workflow(status=WorkflowState.FAILED.value)
        workflow.started_at = datetime.utcnow()
        workflow.completed_at = datetime.utcnow()
        workflow.logs = [
            {
                "timestamp": datetime.utcnow().isoformat(),
                "event": "SUPERVISOR_RETRY",
                "message": "Retrying Inventory Agent",
            },
            {
                "timestamp": datetime.utcnow().isoformat(),
                "event": "SUPERVISOR_FAILURE_RECORDED",
                "message": "Inventory Agent failed",
            },
        ]
        self.db.add(workflow)
        self.db.commit()

        execution = AgentExecution(
            agent_name="Inventory Agent",
            agent_type="inventory",
            status="failed",
            success=False,
            workflow_log_id=workflow.id,
            execution_time_ms=20,
            tokens_used=0,
            created_at=datetime.utcnow(),
        )
        self.db.add(execution)
        self.db.commit()

        summary = WorkflowSummaryService.build_summary(self.db, workflow)

        self.assertEqual(summary["current_state"], WorkflowState.FAILED.value)
        self.assertEqual(summary["current_agent"], "Inventory Agent")
        self.assertGreaterEqual(summary["elapsed_time_ms"], 0)
        self.assertEqual(summary["retry_count"], 1)
        self.assertEqual(len(summary["failures"]), 1)
        self.assertEqual(summary["completion_status"], WorkflowState.FAILED.value)

    def test_metrics_counts_workflow_states(self):
        self.create_workflow(status=WorkflowState.COMPLETED.value)
        self.create_workflow(status=WorkflowState.FAILED.value)
        self.create_workflow(status=WorkflowState.RUNNING.value)

        metrics = WorkflowSummaryService.get_metrics(self.db)

        self.assertEqual(metrics["total_workflows"], 3)
        self.assertEqual(metrics["completed_workflows"], 1)
        self.assertEqual(metrics["failed_workflows"], 1)
        self.assertEqual(metrics["running_workflows"], 1)


if __name__ == "__main__":
    unittest.main()
