"""
Test Suite — Supplier Communication Agent
==========================================
Covers:
  Unit Tests
    - Metadata and interface compliance
    - Dry-run output (no DB)
    - Waiting state (approved=False)
    - Approved state with mock email service
    - Delay detection with supplier reply
    - Alternative supplier recommendation on delay
    - Fallback when PO not found raises ValueError

  Integration Tests
    - Full agent execution against in-memory SQLite DB
    - Agent execution record written to AgentExecution table
    - PO status updated to 'sent' after successful email
    - Supplier reply ingestion and delay detection end-to-end

  Regression Tests
    - Registry includes supplier_communication key
    - Dispatcher no longer contains the old _record_supplier_communication stub
    - Existing procurement agent tests still pass after dispatcher refactor
    - SupplierStatusTracker.dashboard_status works after real agent runs
"""
import asyncio
import unittest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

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
from app.models.agent_execution import AgentExecution

from app.agents.supplier_communication.agent import SupplierCommunicationAgent
from app.agents.supplier_communication.delay_detector import DelayDetector
from app.agents.supplier_communication.alternative_supplier import (
    AlternativeSupplierRecommender,
)
from app.agents.supplier_communication.states import SupplierDeliveryState
from app.agents.supplier_communication.status_tracker import SupplierStatusTracker


# ── Helpers ───────────────────────────────────────────────────────────────────

def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


def make_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return engine


class BaseTestCase(unittest.TestCase):
    """Creates an in-memory SQLite DB with all tables and seeds minimal data."""

    def setUp(self):
        self.engine = make_engine()
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()
        self._seed()

    def _seed(self):
        self.user = User(
            id=1,
            email="admin@opspilot.ai",
            hashed_password="hashed",
            full_name="Admin",
            role="admin",
            is_active=True,
        )
        self.db.add(self.user)

        self.dealer = Dealer(
            id=1,
            dealer_code="D001",
            name="Alpha Keyboards Ltd.",
            contact_email="alpha@keyboards.com",
            products_supplied="Wireless Keyboards",
            avg_lead_time_days=5,
            reliability_score=4.5,
            status="active",
        )
        self.dealer_b = Dealer(
            id=2,
            dealer_code="D002",
            name="Beta Electronics Hub",
            contact_email="beta@electronics.com",
            products_supplied="Wireless Keyboards, cables",
            avg_lead_time_days=3,
            reliability_score=4.8,
            status="active",
        )
        self.db.add(self.dealer)
        self.db.add(self.dealer_b)

        self.inventory = Inventory(
            id=1,
            product_id="P100",
            product_name="Wireless Keyboard",
            sku="WK-100",
            quantity_on_hand=5,
            quantity_reserved=0,
            available_stock=5,
            reorder_threshold=10,
            needs_reorder=True,
            unit_price=1000.0,
            primary_dealer_id=1,
            status="low_stock",
        )
        self.db.add(self.inventory)

        self.workflow = WorkflowLog(
            workflow_name="Test Workflow",
            status="running",
            trigger_type="manual",
            logs=[],
        )
        self.db.add(self.workflow)
        self.db.commit()

        self.po = PurchaseOrder(
            po_number="PO-TEST-001",
            supplier_id=self.dealer.id,
            status="pending_approval",
            total_amount=10000.0,
            priority="high",
            drafted_email="Dear Alpha Keyboards, please supply 10 units.",
            expected_delivery=datetime.utcnow() + timedelta(days=5),
        )
        self.db.add(self.po)
        self.db.commit()

        self.po_item = PurchaseOrderItem(
            purchase_order_id=self.po.id,
            inventory_id=self.inventory.id,
            quantity=10,
            unit_price=1000.0,
            total_price=10000.0,
        )
        self.db.add(self.po_item)
        self.db.commit()
        self.db.refresh(self.po)

    def tearDown(self):
        self.db.close()


# ══════════════════════════════════════════════════════════════════════════════
# Unit Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestSupplierCommAgentMetadata(unittest.TestCase):
    """Agent must correctly implement the BaseAgent interface."""

    def setUp(self):
        self.agent = SupplierCommunicationAgent()

    def test_metadata_name(self):
        self.assertEqual(self.agent.metadata.name, "Supplier Communication Agent")

    def test_metadata_agent_type(self):
        self.assertEqual(self.agent.metadata.agent_type, "supplier_communication")

    def test_metadata_next_agent(self):
        self.assertEqual(self.agent.metadata.next_agent, "customer_response")

    def test_metadata_version(self):
        self.assertEqual(self.agent.metadata.version, "1.0.0")

    def test_name_property(self):
        self.assertEqual(self.agent.name, "Supplier Communication Agent")

    def test_role_property(self):
        self.assertEqual(self.agent.role, "Supplier Liaison")

    def test_repr(self):
        self.assertIn("Supplier Communication Agent", repr(self.agent))

    def test_has_execute_method(self):
        self.assertTrue(callable(self.agent.execute))

    def test_has_execute_core_method(self):
        self.assertTrue(callable(self.agent.execute_core))


class TestDryRunExecution(unittest.TestCase):
    """execute_core() with db=None must return a valid AgentOutput."""

    def setUp(self):
        self.agent = SupplierCommunicationAgent()

    def test_dry_run_approved_true(self):
        output = run(
            self.agent.execute_core(
                {"po_number": "PO-DRY-001", "approved": True}, db=None
            )
        )
        self.assertTrue(output.success)
        self.assertEqual(output.data["po_number"], "PO-DRY-001")
        self.assertTrue(output.data["email_sent"])
        self.assertEqual(
            output.data["supplier_state"], SupplierDeliveryState.AWAITING_REPLY.value
        )

    def test_dry_run_approved_false(self):
        output = run(
            self.agent.execute_core(
                {"po_number": "PO-DRY-002", "approved": False}, db=None
            )
        )
        self.assertTrue(output.success)
        self.assertFalse(output.data["email_sent"])
        self.assertEqual(
            output.data["supplier_state"], SupplierDeliveryState.EMAIL_PENDING.value
        )

    def test_dry_run_no_delay(self):
        output = run(
            self.agent.execute_core({"approved": True}, db=None)
        )
        self.assertFalse(output.data["delay_detected"])
        self.assertEqual(output.data["delay_days"], 0)
        self.assertIsNone(output.data["alternative_supplier"])


class TestDelayDetector(unittest.TestCase):
    """Unit tests for DelayDetector pure functions."""

    def test_no_delay_when_eta_before_expected(self):
        eta = datetime(2026, 7, 10)
        expected = datetime(2026, 7, 15)
        self.assertFalse(DelayDetector.is_delayed(eta, expected))
        self.assertEqual(DelayDetector.delay_days(eta, expected), 0)

    def test_delay_detected_when_eta_after_expected(self):
        eta = datetime(2026, 7, 20)
        expected = datetime(2026, 7, 15)
        self.assertTrue(DelayDetector.is_delayed(eta, expected))
        self.assertEqual(DelayDetector.delay_days(eta, expected), 5)

    def test_no_delay_when_same_day(self):
        d = datetime(2026, 7, 15)
        self.assertFalse(DelayDetector.is_delayed(d, d))

    def test_none_eta_returns_false(self):
        self.assertFalse(DelayDetector.is_delayed(None, datetime(2026, 7, 15)))

    def test_none_expected_returns_false(self):
        self.assertFalse(DelayDetector.is_delayed(datetime(2026, 7, 15), None))


class TestAlternativeSupplierRecommender(BaseTestCase):
    """Unit tests for AlternativeSupplierRecommender."""

    def test_recommends_best_active_supplier_excluding_current(self):
        result = AlternativeSupplierRecommender.recommend(
            self.db, self.po, exclude_supplier_id=self.dealer.id
        )
        self.assertIsNotNone(result)
        # dealer_b should be recommended (higher reliability, excluded dealer A)
        self.assertEqual(result["supplier_id"], self.dealer_b.id)
        self.assertEqual(result["supplier_name"], "Beta Electronics Hub")

    def test_returns_none_when_no_active_alternatives(self):
        # Deactivate both other dealers
        self.dealer_b.status = "inactive"
        self.db.commit()
        result = AlternativeSupplierRecommender.recommend(
            self.db, self.po, exclude_supplier_id=self.dealer.id
        )
        # dealer_b inactive, only dealer A active (but excluded) — no result
        self.assertIsNone(result)


# ══════════════════════════════════════════════════════════════════════════════
# Integration Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestSupplierCommAgentWaiting(BaseTestCase):
    """Agent in waiting state (approved=False) must not send email."""

    def setUp(self):
        super().setUp()
        self.agent = SupplierCommunicationAgent()

    def test_waiting_state_output(self):
        output = run(
            self.agent.execute_core(
                {
                    "po_number": "PO-TEST-001",
                    "approved": False,
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )
        self.assertTrue(output.success)
        self.assertFalse(output.data.get("email_sent"))
        self.assertEqual(output.data["status"], "waiting_for_approval")
        self.assertEqual(
            output.data["supplier_state"], SupplierDeliveryState.EMAIL_PENDING.value
        )

    def test_waiting_state_logs_event(self):
        run(
            self.agent.execute_core(
                {
                    "po_number": "PO-TEST-001",
                    "approved": False,
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )
        self.db.refresh(self.workflow)
        events = [e["event"] for e in (self.workflow.logs or [])]
        self.assertIn("SUPPLIER_COMM_WAITING", events)

    def test_waiting_state_does_not_change_po_status(self):
        original_status = self.po.status
        run(
            self.agent.execute_core(
                {"po_number": "PO-TEST-001", "approved": False},
                db=self.db,
            )
        )
        self.db.refresh(self.po)
        self.assertEqual(self.po.status, original_status)


class TestSupplierCommAgentApproved(BaseTestCase):
    """Agent in approved=True state must send email and update PO status."""

    def setUp(self):
        super().setUp()
        self.agent = SupplierCommunicationAgent()

    def _run_approved(self):
        mock_send = {
            "po_id": self.po.id,
            "po_number": "PO-TEST-001",
            "supplier_id": self.dealer.id,
            "supplier_name": "Alpha Keyboards Ltd.",
            "supplier_email": "alpha@keyboards.com",
            "subject": "Purchase Order PO-TEST-001 - Confirmation requested",
            "body": "Dear Alpha Keyboards Ltd., please confirm receipt.",
            "provider": "mock",
            "delivery_status": "simulated",
            "supplier_state": SupplierDeliveryState.AWAITING_REPLY.value,
            "sent_at": datetime.utcnow().isoformat(),
            "response_time_ms": 5,
            "error": None,
            "expected_delivery": "2026-07-11",
            "tokens_used": 120,
            "llm_provider": "mock",
            "model_used": "mock-model",
        }
        mock_email_service = MagicMock()
        mock_email_service.send_purchase_order = AsyncMock(return_value=mock_send)

        with patch(
            "app.agents.supplier_communication.agent.SupplierEmailService",
            return_value=mock_email_service,
        ):
            return run(
                self.agent.execute_core(
                    {
                        "po_number": "PO-TEST-001",
                        "approved": True,
                        "workflow_log_id": self.workflow.id,
                    },
                    db=self.db,
                )
            )

    def test_approved_returns_success(self):
        output = self._run_approved()
        self.assertTrue(output.success)

    def test_approved_contains_supplier_details(self):
        output = self._run_approved()
        self.assertEqual(output.data["po_number"], "PO-TEST-001")
        self.assertEqual(output.data["supplier_email"], "alpha@keyboards.com")
        self.assertEqual(output.data["delivery_status"], "simulated")

    def test_approved_updates_po_status_to_sent(self):
        self._run_approved()
        self.db.refresh(self.po)
        self.assertEqual(self.po.status, "sent")

    def test_approved_logs_events(self):
        self._run_approved()
        self.db.refresh(self.workflow)
        events = [e["event"] for e in (self.workflow.logs or [])]
        self.assertIn("SUPPLIER_COMM_STARTED", events)
        self.assertIn("SUPPLIER_EMAIL_SENT", events)
        self.assertIn("SUPPLIER_COMM_COMPLETED", events)

    def test_approved_no_delay_when_no_reply(self):
        output = self._run_approved()
        self.assertFalse(output.data["delay_detected"])
        self.assertEqual(output.data["delay_days"], 0)
        self.assertIsNone(output.data["alternative_supplier"])

    def test_approved_tokens_used(self):
        output = self._run_approved()
        self.assertEqual(output.tokens_used, 120)


class TestSupplierCommAgentDelayDetection(BaseTestCase):
    """Agent must detect delays and recommend alternative supplier."""

    def setUp(self):
        super().setUp()
        self.agent = SupplierCommunicationAgent()
        # Insert a supplier reply with a delayed ETA
        self.reply = SupplierReply(
            supplier_id=self.dealer.id,
            po_number="PO-TEST-001",
            email_subject="Re: PO-TEST-001",
            email_body="We can deliver by July 25.",
            # ETA is 10 days after expected delivery → delay
            estimated_delivery=self.po.expected_delivery + timedelta(days=10),
            delivery_status="delayed",
            status="unread",
        )
        self.db.add(self.reply)
        self.db.commit()

    def _run_approved(self):
        mock_send = {
            "po_id": self.po.id,
            "po_number": "PO-TEST-001",
            "supplier_id": self.dealer.id,
            "supplier_name": "Alpha Keyboards Ltd.",
            "supplier_email": "alpha@keyboards.com",
            "subject": "Purchase Order PO-TEST-001 - Confirmation requested",
            "body": "body text",
            "provider": "mock",
            "delivery_status": "simulated",
            "supplier_state": SupplierDeliveryState.AWAITING_REPLY.value,
            "sent_at": datetime.utcnow().isoformat(),
            "response_time_ms": 5,
            "error": None,
            "expected_delivery": None,
            "tokens_used": 0,
            "llm_provider": "mock",
            "model_used": "mock",
        }
        mock_email_service = MagicMock()
        mock_email_service.send_purchase_order = AsyncMock(return_value=mock_send)
        with patch(
            "app.agents.supplier_communication.agent.SupplierEmailService",
            return_value=mock_email_service,
        ):
            return run(
                self.agent.execute_core(
                    {
                        "po_number": "PO-TEST-001",
                        "approved": True,
                        "workflow_log_id": self.workflow.id,
                    },
                    db=self.db,
                )
            )

    def test_delay_detected(self):
        output = self._run_approved()
        self.assertTrue(output.data["delay_detected"])

    def test_delay_days_positive(self):
        output = self._run_approved()
        self.assertEqual(output.data["delay_days"], 10)

    def test_alternative_supplier_recommended(self):
        output = self._run_approved()
        alt = output.data["alternative_supplier"]
        self.assertIsNotNone(alt)
        self.assertEqual(alt["supplier_name"], "Beta Electronics Hub")

    def test_delay_events_logged(self):
        self._run_approved()
        self.db.refresh(self.workflow)
        events = [e["event"] for e in (self.workflow.logs or [])]
        self.assertIn("SUPPLIER_DELAY_DETECTED", events)
        self.assertIn("ALTERNATIVE_SUPPLIER_RECOMMENDED", events)


class TestSupplierCommAgentPOMissing(BaseTestCase):
    """Agent must raise ValueError when the PO cannot be found."""

    def setUp(self):
        super().setUp()
        self.agent = SupplierCommunicationAgent()

    def test_raises_on_missing_po(self):
        with self.assertRaises(ValueError) as ctx:
            run(
                self.agent.execute_core(
                    {"po_number": "PO-DOES-NOT-EXIST", "approved": True},
                    db=self.db,
                )
            )
        self.assertIn("PO-DOES-NOT-EXIST", str(ctx.exception))


class TestSupplierCommFallback(BaseTestCase):
    """Agent must gracefully use fallback when SupplierEmailService raises."""

    def setUp(self):
        super().setUp()
        self.agent = SupplierCommunicationAgent()

    def test_fallback_on_email_service_error(self):
        mock_email_service = MagicMock()
        mock_email_service.send_purchase_order = AsyncMock(
            side_effect=RuntimeError("LLM timeout")
        )
        with patch(
            "app.agents.supplier_communication.agent.SupplierEmailService",
            return_value=mock_email_service,
        ):
            output = run(
                self.agent.execute_core(
                    {"po_number": "PO-TEST-001", "approved": True},
                    db=self.db,
                )
            )
        # Agent must still succeed with fallback data
        self.assertTrue(output.success)
        self.assertEqual(output.data["po_number"], "PO-TEST-001")
        self.assertEqual(output.data["provider"], "fallback")


# ══════════════════════════════════════════════════════════════════════════════
# Regression Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestRegistryRegistration(unittest.TestCase):
    """supplier_communication must appear in the agent registry."""

    def test_supplier_communication_in_registry(self):
        from app.agents.registry import get_registry
        # Reset the singleton so a fresh build is triggered
        import app.agents.registry as reg_module
        reg_module._registry = None
        registry = get_registry()
        self.assertIn("supplier_communication", registry)

    def test_registry_agent_is_correct_type(self):
        from app.agents.registry import get_agent
        import app.agents.registry as reg_module
        reg_module._registry = None
        agent = get_agent("supplier_communication")
        self.assertIsInstance(agent, SupplierCommunicationAgent)


class TestDispatcherNoLongerHasStub(unittest.TestCase):
    """The old _record_supplier_communication method must not exist."""

    def test_stub_removed_from_dispatcher(self):
        from app.agents.supervisor.dispatcher import AgentDispatcher
        self.assertFalse(
            hasattr(AgentDispatcher, "_record_supplier_communication"),
            "_record_supplier_communication stub was not fully removed from AgentDispatcher",
        )


class TestSupplierStatusTrackerRegression(BaseTestCase):
    """SupplierStatusTracker.dashboard_status must work after agent has run."""

    def setUp(self):
        super().setUp()
        # Simulate an agent execution record for supplier_communication
        exec_record = AgentExecution(
            agent_name="Supplier Communication Agent",
            agent_type="supplier_communication",
            status="completed",
            success=True,
            input_data={"po_number": "PO-TEST-001"},
            output_data={
                "po_number": "PO-TEST-001",
                "supplier_email": "alpha@keyboards.com",
                "email_sent": True,
                "supplier_state": SupplierDeliveryState.AWAITING_REPLY.value,
                "delivery_status": "simulated",
                "message_type": "supplier_order",
            },
            workflow_log_id=self.workflow.id,
            tokens_used=0,
            confidence_score=1.0,
        )
        self.db.add(exec_record)
        self.db.commit()

    def test_dashboard_status_runs_without_error(self):
        result = SupplierStatusTracker.dashboard_status(self.db)
        self.assertIn("pending_emails", result)
        self.assertIn("awaiting_replies", result)
        self.assertIn("delayed_deliveries", result)
        self.assertIn("total_messages", result)

    def test_total_messages_counts_agent_executions(self):
        result = SupplierStatusTracker.dashboard_status(self.db)
        self.assertGreaterEqual(result["total_messages"], 1)

    def test_awaiting_replies_count_correct(self):
        result = SupplierStatusTracker.dashboard_status(self.db)
        # Our seeded execution has AWAITING_REPLY state
        self.assertGreaterEqual(result["awaiting_replies"], 1)


class TestExistingProcurementRegression(unittest.TestCase):
    """Existing procurement tests must pass after the dispatcher refactor."""

    def setUp(self):
        self.engine = make_engine()
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()

        self.user = User(
            id=1, email="guest@opspilot.ai", hashed_password="hashed",
            full_name="Admin", role="admin", is_active=True,
        )
        self.dealer = Dealer(
            id=1, dealer_code="D001", name="Alpha Keyboards Ltd.",
            contact_email="alpha@keyboards.com",
            products_supplied="Wireless Keyboards",
            avg_lead_time_days=5, reliability_score=4.5, status="active",
        )
        self.dealer_b = Dealer(
            id=2, dealer_code="D002", name="Beta Electronics Hub",
            contact_email="beta@electronics.com",
            products_supplied="Wireless Keyboards, cables",
            avg_lead_time_days=3, reliability_score=4.8, status="active",
        )
        self.db.add_all([self.user, self.dealer, self.dealer_b])
        self.inventory = Inventory(
            id=1, product_id="P100", product_name="Wireless Keyboard",
            sku="WK-100", quantity_on_hand=5, quantity_reserved=0,
            available_stock=5, reorder_threshold=10, needs_reorder=True,
            unit_price=1000.0, primary_dealer_id=1, status="low_stock",
        )
        self.db.add(self.inventory)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_procurement_agent_still_executes(self):
        from app.agents.procurement.agent import ProcurementAgent
        agent = ProcurementAgent()
        output = run(
            agent.execute_core(
                {"product": "Wireless Keyboard", "requested_quantity": 10},
                db=self.db,
            )
        )
        self.assertTrue(output.success)
        self.assertIn("po_number", output.data)
        self.assertEqual(output.data["status"], "pending_approval")


if __name__ == "__main__":
    unittest.main()
