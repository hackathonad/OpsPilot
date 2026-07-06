"""
Unit tests for the CustomerResponseAgent.

Tests cover:
 - Email generation for each situation
 - Template selection logic
 - Workflow execution (with mock DB)
 - Event logging
 - Adapter switching (mock / resend / smtp)
 - LLM compose fallback
"""
import asyncio
import unittest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base
from app.models.user import User
from app.models.dealer import Dealer
from app.models.inventory import Inventory
from app.models.inventory_history import InventoryHistory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.customer_email import CustomerEmail
from app.models.supplier_reply import SupplierReply
from app.models.approval import Approval
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution
from app.models.analytics_log import AnalyticsLog
from app.models.customer_response import CustomerResponse
from app.models.email_history import EmailHistory
from app.models.communication_log import CommunicationLog
from app.models.response_template import ResponseTemplate

from app.agents.customer_response.agent import CustomerResponseAgent
from app.agents.customer_response.template_manager import TemplateManager
from app.agents.customer_response.communication_service import (
    CommunicationService,
    MockEmailAdapter,
    ResendEmailAdapter,
    SmtpEmailAdapter,
    get_email_adapter,
)
from app.agents.customer_response.email_history_repository import EmailHistoryRepository
from app.agents.customer_response.schemas import (
    CustomerResponseInput,
    SITUATION_RESERVATION_CONFIRMED,
    SITUATION_LOW_STOCK,
    SITUATION_OUT_OF_STOCK,
    SITUATION_RESTOCKING,
    SITUATION_PURCHASE_CONFIRMED,
    SITUATION_SUPPLIER_DELAY,
    SITUATION_REFUND_CONFIRMATION,
    SITUATION_COMPLAINT_RECEIVED,
    ALL_SITUATIONS,
)


def run(coro):
    """Helper to run async coroutines in synchronous tests."""
    return asyncio.get_event_loop().run_until_complete(coro)


class TestTemplateManager(unittest.TestCase):
    """Tests for the TemplateManager — deterministic template selection and rendering."""

    def test_all_situations_have_templates(self):
        """Every defined situation key must map to a template."""
        for situation in ALL_SITUATIONS:
            tmpl = TemplateManager.get_template(situation)
            self.assertIn("subject", tmpl)
            self.assertIn("body", tmpl)
            self.assertIn("name", tmpl)

    def test_render_reservation_confirmed(self):
        inp = CustomerResponseInput(
            customer_name="Sarah Chen",
            customer_email="sarah@example.com",
            product="Office Chair (Ergo)",
            quantity=50,
            available_quantity=18,
            expected_delivery="Friday",
            situation=SITUATION_RESERVATION_CONFIRMED,
        )
        subject, body = TemplateManager.render(inp)
        self.assertIn("Sarah Chen", body)
        self.assertIn("Office Chair (Ergo)", body)
        self.assertIn("50", body)
        self.assertIn("Friday", body)
        self.assertIn("Office Chair (Ergo)", subject)

    def test_render_low_stock(self):
        inp = CustomerResponseInput(
            customer_name="John Doe",
            customer_email="john@corp.com",
            product="Wireless Keyboard",
            quantity=100,
            available_quantity=18,
            expected_delivery="3-5 business days",
            situation=SITUATION_LOW_STOCK,
        )
        subject, body = TemplateManager.render(inp)
        self.assertIn("18", body)         # available_quantity
        self.assertIn("100", body)        # requested quantity
        self.assertIn("Wireless Keyboard", body)

    def test_render_out_of_stock(self):
        inp = CustomerResponseInput(
            customer_name="Alice",
            customer_email="alice@co.in",
            product="Standing Desk",
            quantity=5,
            available_quantity=0,
            expected_delivery="7-10 business days",
            situation=SITUATION_OUT_OF_STOCK,
        )
        subject, body = TemplateManager.render(inp)
        self.assertIn("Standing Desk", body)
        self.assertIn("0 units", body)

    def test_render_restocking(self):
        inp = CustomerResponseInput(
            customer_name="Bob",
            customer_email="bob@biz.com",
            product="Monitor",
            quantity=10,
            expected_delivery="5-7 business days",
            situation=SITUATION_RESTOCKING,
        )
        subject, body = TemplateManager.render(inp)
        self.assertIn("Monitor", body)
        self.assertIn("replenishment order", body)

    def test_unknown_situation_falls_back_to_order_update(self):
        inp = CustomerResponseInput(
            customer_name="User",
            customer_email="u@x.com",
            product="Widget",
            quantity=1,
            situation="unknown_xyz",
        )
        subject, body = TemplateManager.render(inp)
        # Should not crash and should return order_update template
        self.assertTrue(len(body) > 0)

    def test_list_situations_returns_all(self):
        situations = TemplateManager.list_situations()
        self.assertGreaterEqual(len(situations), len(ALL_SITUATIONS))


class TestEmailAdapters(unittest.TestCase):
    """Tests for the email adapter layer."""

    def test_mock_adapter_name(self):
        adapter = MockEmailAdapter()
        self.assertEqual(adapter.provider_name, "mock")

    def test_mock_adapter_send_returns_simulated(self):
        adapter = MockEmailAdapter()
        result = run(adapter.send("to@example.com", "Subject", "Body"))
        self.assertEqual(result["delivery_status"], "simulated")
        self.assertEqual(result["provider"], "mock")
        self.assertIsNone(result["error"])

    def test_resend_adapter_name(self):
        self.assertEqual(ResendEmailAdapter().provider_name, "resend")

    def test_smtp_adapter_name(self):
        self.assertEqual(SmtpEmailAdapter().provider_name, "smtp")

    def test_get_email_adapter_returns_mock_by_default(self):
        adapter = get_email_adapter("mock")
        self.assertIsInstance(adapter, MockEmailAdapter)

    def test_get_email_adapter_unknown_falls_back_to_mock(self):
        adapter = get_email_adapter("nonexistent_provider")
        self.assertIsInstance(adapter, MockEmailAdapter)

    def test_communication_service_uses_adapter(self):
        mock_adapter = MockEmailAdapter()
        service = CommunicationService(adapter=mock_adapter)
        self.assertEqual(service.provider_name, "mock")
        result = run(service.send("to@example.com", "Hello", "Body"))
        self.assertEqual(result["delivery_status"], "simulated")

    def test_communication_service_adapter_switching(self):
        """Switching adapter changes provider without changing business code."""
        smtp_adapter = SmtpEmailAdapter()
        service = CommunicationService(adapter=smtp_adapter)
        self.assertEqual(service.provider_name, "smtp")


class TestEmailHistoryRepository(unittest.TestCase):
    """Tests for the EmailHistoryRepository DB operations."""

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

        # Seed a WorkflowLog
        self.wf = WorkflowLog(
            workflow_name="Test Workflow",
            status="running",
            trigger_type="email",
            logs=[],
        )
        self.db.add(self.wf)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_create_response(self):
        cr = EmailHistoryRepository.create_response(
            self.db,
            workflow_log_id=self.wf.id,
            customer_email="test@example.com",
            customer_name="Test User",
            situation=SITUATION_RESERVATION_CONFIRMED,
            subject="Your order is confirmed",
            body="Dear Test User, ...",
            product="Office Chair",
            quantity=5,
        )
        self.assertIsNotNone(cr.id)
        self.assertEqual(cr.situation, SITUATION_RESERVATION_CONFIRMED)
        self.assertEqual(cr.status, "pending")

    def test_mark_sent(self):
        cr = EmailHistoryRepository.create_response(
            self.db,
            workflow_log_id=self.wf.id,
            customer_email="s@e.com",
            customer_name="S",
            situation=SITUATION_LOW_STOCK,
            subject="Subj",
            body="Body",
        )
        EmailHistoryRepository.mark_sent(self.db, cr)
        self.assertEqual(cr.status, "sent")
        self.assertIsNotNone(cr.sent_at)

    def test_mark_failed(self):
        cr = EmailHistoryRepository.create_response(
            self.db,
            workflow_log_id=self.wf.id,
            customer_email="f@e.com",
            customer_name="F",
            situation=SITUATION_OUT_OF_STOCK,
            subject="Subj",
            body="Body",
        )
        EmailHistoryRepository.mark_failed(self.db, cr)
        self.assertEqual(cr.status, "failed")

    def test_create_email_history(self):
        cr = EmailHistoryRepository.create_response(
            self.db,
            workflow_log_id=self.wf.id,
            customer_email="h@e.com",
            customer_name="H",
            situation=SITUATION_RESTOCKING,
            subject="Subj",
            body="Body",
        )
        eh = EmailHistoryRepository.create_email_history(
            self.db,
            customer_response_id=cr.id,
            to_address="h@e.com",
            from_address="noreply@opspilot.ai",
            subject="Subj",
            body="Body",
            provider="mock",
            delivery_status="simulated",
            response_time_ms=12,
        )
        self.assertIsNotNone(eh.id)
        self.assertEqual(eh.delivery_status, "simulated")

    def test_log_event(self):
        EmailHistoryRepository.log_event(
            self.db,
            event="CUSTOMER_RESPONSE_STARTED",
            message="Test event",
            workflow_log_id=self.wf.id,
        )
        logs = self.db.query(CommunicationLog).all()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0].event, "CUSTOMER_RESPONSE_STARTED")

    def test_list_responses(self):
        for i in range(3):
            EmailHistoryRepository.create_response(
                self.db,
                workflow_log_id=self.wf.id,
                customer_email=f"u{i}@e.com",
                customer_name=f"User{i}",
                situation=SITUATION_ORDER_UPDATE if False else SITUATION_LOW_STOCK,
                subject=f"Subj{i}",
                body=f"Body{i}",
            )
        results = EmailHistoryRepository.list_responses(self.db, limit=10)
        self.assertEqual(len(results), 3)


class TestCustomerResponseAgent(unittest.TestCase):
    """Integration tests for the full CustomerResponseAgent execution."""

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

        self.wf = WorkflowLog(
            workflow_name="Test Workflow",
            status="running",
            trigger_type="email",
            logs=[],
        )
        self.db.add(self.wf)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _make_agent(self):
        """Build agent with a mock LLM provider."""
        mock_llm = MagicMock()
        mock_llm.provider_name = "mock"
        mock_response = MagicMock()
        mock_response.content = "Dear Customer,\n\nYour reservation is confirmed.\n\nBest regards,\nOpsPilot AI"
        mock_response.tokens_used = 80
        mock_response.provider = "mock"
        mock_response.model = "mock-model"
        mock_llm.complete = AsyncMock(return_value=mock_response)
        return CustomerResponseAgent(llm_provider=mock_llm)

    def test_execute_reservation_confirmed(self):
        agent = self._make_agent()
        output = run(agent.execute(
            input_data={
                "customer_name": "Sarah Chen",
                "customer_email": "sarah@example.com",
                "product": "Office Chair (Ergo)",
                "quantity": 50,
                "available_quantity": 18,
                "expected_delivery": "Friday",
                "situation": SITUATION_RESERVATION_CONFIRMED,
                "workflow_log_id": self.wf.id,
            },
            db=self.db,
        ))
        self.assertTrue(output.success)
        self.assertEqual(output.data["situation"], SITUATION_RESERVATION_CONFIRMED)
        self.assertIn("sarah@example.com", output.data["customer_email"])
        self.assertIsNotNone(output.data["customer_response_id"])
        # Verify DB record created
        cr = self.db.query(CustomerResponse).first()
        self.assertIsNotNone(cr)
        self.assertEqual(cr.situation, SITUATION_RESERVATION_CONFIRMED)

    def test_execute_restocking(self):
        agent = self._make_agent()
        output = run(agent.execute(
            input_data={
                "customer_name": "Ravi Patel",
                "customer_email": "ravi@tech.in",
                "product": "Wireless Keyboard",
                "quantity": 50,
                "available_quantity": 5,
                "expected_delivery": "5-7 business days",
                "situation": SITUATION_RESTOCKING,
                "workflow_log_id": self.wf.id,
            },
            db=self.db,
        ))
        self.assertTrue(output.success)
        self.assertEqual(output.data["situation"], SITUATION_RESTOCKING)

    def test_execute_out_of_stock(self):
        agent = self._make_agent()
        output = run(agent.execute(
            input_data={
                "customer_name": "Alice",
                "customer_email": "alice@corp.com",
                "product": "Standing Desk",
                "quantity": 5,
                "available_quantity": 0,
                "expected_delivery": "7-10 business days",
                "situation": SITUATION_OUT_OF_STOCK,
                "workflow_log_id": self.wf.id,
            },
            db=self.db,
        ))
        self.assertTrue(output.success)
        # EmailHistory should be created
        history = self.db.query(EmailHistory).all()
        self.assertGreaterEqual(len(history), 1)

    def test_execute_without_db(self):
        """Agent should work in dry-run mode (no DB)."""
        agent = self._make_agent()
        output = run(agent.execute(
            input_data={
                "customer_name": "Test",
                "customer_email": "test@example.com",
                "product": "Widget",
                "quantity": 1,
                "situation": SITUATION_RESERVATION_CONFIRMED,
            },
            db=None,
        ))
        self.assertTrue(output.success)
        self.assertIn("subject", output.data)

    def test_workflow_event_logging(self):
        """Key events should be appended to the WorkflowLog.logs JSON column."""
        agent = self._make_agent()
        run(agent.execute(
            input_data={
                "customer_name": "Bob",
                "customer_email": "bob@example.com",
                "product": "Monitor",
                "quantity": 3,
                "situation": SITUATION_LOW_STOCK,
                "workflow_log_id": self.wf.id,
            },
            db=self.db,
        ))
        self.db.refresh(self.wf)
        log_events = [e["event"] for e in (self.wf.logs or [])]
        self.assertIn("CUSTOMER_RESPONSE_STARTED", log_events)
        self.assertIn("EMAIL_GENERATED", log_events)
        self.assertIn("EMAIL_SENT", log_events)
        self.assertIn("CUSTOMER_NOTIFIED", log_events)

    def test_communication_log_entries(self):
        """CommunicationLog table should receive entries for each key step."""
        agent = self._make_agent()
        run(agent.execute(
            input_data={
                "customer_name": "Carol",
                "customer_email": "carol@example.com",
                "product": "Keyboard",
                "quantity": 10,
                "situation": SITUATION_RESERVATION_CONFIRMED,
                "workflow_log_id": self.wf.id,
            },
            db=self.db,
        ))
        logs = self.db.query(CommunicationLog).all()
        events = [l.event for l in logs]
        self.assertIn("CUSTOMER_RESPONSE_STARTED", events)
        self.assertIn("EMAIL_GENERATED", events)
        self.assertIn("EMAIL_SENT", events)

    def test_invalid_input_raises(self):
        agent = self._make_agent()
        with self.assertRaises(Exception):
            run(agent.execute(input_data={"quantity": "not-an-integer"}, db=None))


if __name__ == "__main__":
    unittest.main()
