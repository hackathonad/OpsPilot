import asyncio
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agents.executive_copilot.agent import executive_copilot_agent
from app.agents.executive_copilot.query_engine import query_engine
from app.api.v1.endpoints.copilot import router as copilot_router
from app.database.session import get_db
from app.main import app
from app.models.agent_execution import AgentExecution
from app.models.approval import Approval
from app.models.base import Base
from app.models.customer_response import CustomerResponse
from app.models.dealer import Dealer
from app.models.inventory import Inventory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.supplier_reply import SupplierReply
from app.models.workflow_log import WorkflowLog


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


class ExecutiveCopilotTestCase(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()
        self._seed()

    def tearDown(self):
        self.db.close()

    def _seed(self):
        now = datetime.utcnow()
        dealer = Dealer(
            id=1,
            dealer_code="D001",
            name="Reliable Supplies",
            contact_email="supplier@example.com",
            avg_lead_time_days=4,
            reliability_score=4.7,
            status="active",
        )
        inventory = Inventory(
            id=1,
            product_id="P001",
            product_name="Wireless Keyboard",
            sku="WK-100",
            category="Peripherals",
            quantity_on_hand=4,
            quantity_reserved=1,
            available_stock=3,
            reorder_threshold=10,
            needs_reorder=True,
            primary_dealer_id=1,
            unit_price=120.0,
            status="low_stock",
        )
        workflow_ok = WorkflowLog(
            id=1,
            workflow_name="Customer Order Intake",
            status="completed",
            trigger_type="email",
            started_at=now - timedelta(hours=2),
            completed_at=now - timedelta(hours=1, minutes=45),
            logs=[],
        )
        workflow_failed = WorkflowLog(
            id=2,
            workflow_name="Procurement Escalation",
            status="failed",
            trigger_type="manual",
            started_at=now - timedelta(hours=3),
            completed_at=now - timedelta(hours=3, minutes=10),
            logs=[],
        )
        execution_failed = AgentExecution(
            id=1,
            agent_name="Inventory Agent",
            agent_type="inventory",
            status="failed",
            success=False,
            workflow_log_id=2,
            execution_time_ms=220,
            tokens_used=40,
            error_message="stock reservation timeout",
            created_at=now - timedelta(hours=3),
        )
        approval_execution = AgentExecution(
            id=2,
            agent_name="Approval Agent",
            agent_type="approval",
            status="completed",
            success=True,
            workflow_log_id=2,
            execution_time_ms=180,
            tokens_used=55,
            output_data={"auto_approved": False, "requires_manual_review": True, "decision": "pending_manual_review"},
            created_at=now - timedelta(hours=2, minutes=45),
        )
        po = PurchaseOrder(
            id=1,
            po_number="PO-001",
            status="sent",
            total_amount=1200.0,
            expected_delivery=now - timedelta(days=1),
            created_at=now - timedelta(days=4),
            supplier_id=1,
            priority="high",
        )
        po_item = PurchaseOrderItem(
            id=1,
            purchase_order_id=1,
            inventory_id=1,
            quantity=10,
            unit_price=120.0,
            total_price=1200.0,
        )
        supplier_reply = SupplierReply(
            id=1,
            supplier_id=1,
            po_number="PO-001",
            delivery_status="delayed",
            status="processed",
            received_at=now - timedelta(days=1),
            parsed_data={"delay_detected": True},
        )
        transaction = InventoryTransaction(
            id=1,
            inventory_id=1,
            transaction_type="out",
            quantity=6,
            reference_id="WF-1",
            reference_type="workflow",
            performed_by="system",
            created_at=now - timedelta(hours=10),
        )
        customer_response = CustomerResponse(
            id=1,
            workflow_log_id=1,
            customer_email="buyer@example.com",
            customer_name="Buyer One",
            situation="low_stock",
            subject="Update",
            body="Working on it",
            product="Wireless Keyboard",
            quantity=3,
            available_quantity=3,
            expected_delivery="3 days",
            status="sent",
            sent_at=now - timedelta(hours=2),
        )

        self.db.add_all([
            dealer,
            inventory,
            workflow_ok,
            workflow_failed,
            execution_failed,
            approval_execution,
            po,
            po_item,
            supplier_reply,
            transaction,
            customer_response,
        ])
        self.db.commit()

    def test_direct_agent_answer_contains_sources(self):
        output = run(executive_copilot_agent.execute({"question": "Why did workflows fail today?"}, db=self.db))

        self.assertTrue(output.success)
        self.assertIn("failed workflow", output.data["answer"].lower())
        self.assertGreater(len(output.data["sources"]), 0)
        self.assertGreater(output.data["confidence"], 0)

    def test_query_engine_collects_context(self):
        result = query_engine.collect(self.db, "What should I reorder first?", limit=5)
        self.assertIn("inventory", result.sections)
        self.assertGreaterEqual(result.summary.get("inventory_pressure", 0), 1)


class TestExecutiveCopilotEndpoints(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()
        self._seed()

    def tearDown(self):
        self.db.close()
        app.dependency_overrides.clear()

    def _seed(self):
        dealer = Dealer(
            id=1,
            dealer_code="D900",
            name="Delay Traders",
            contact_email="delay@example.com",
            avg_lead_time_days=7,
            reliability_score=3.2,
            status="active",
        )
        inventory = Inventory(
            id=1,
            product_id="P900",
            product_name="Office Monitor",
            sku="MN-900",
            category="Displays",
            quantity_on_hand=2,
            quantity_reserved=0,
            available_stock=2,
            reorder_threshold=8,
            needs_reorder=True,
            primary_dealer_id=1,
            unit_price=300.0,
            status="critical",
        )
        workflow = WorkflowLog(
            id=1,
            workflow_name="Sample Workflow",
            status="completed",
            trigger_type="email",
            started_at=datetime.utcnow() - timedelta(hours=1),
            completed_at=datetime.utcnow() - timedelta(minutes=50),
            logs=[],
        )
        self.db.add_all([dealer, inventory, workflow])
        self.db.commit()

    def test_chat_history_and_suggestions_endpoints(self):
        def override_get_db():
            try:
                yield self.db
            finally:
                pass

        app.dependency_overrides[get_db] = override_get_db

        with patch("app.main.init_db", return_value=None):
            with TestClient(app) as client:
                chat = client.post("/api/v1/copilot/chat", json={"question": "Summarize today\'s operations."})
                self.assertEqual(chat.status_code, 200)
                body = chat.json()
                self.assertIn("answer", body)
                self.assertIn("confidence", body)
                self.assertIn("sources", body)

                history = client.get("/api/v1/copilot/history")
                self.assertEqual(history.status_code, 200)
                self.assertGreaterEqual(len(history.json()["items"]), 1)

                suggestions = client.get("/api/v1/copilot/suggestions")
                self.assertEqual(suggestions.status_code, 200)
                self.assertIsInstance(suggestions.json(), list)


if __name__ == "__main__":
    unittest.main()
