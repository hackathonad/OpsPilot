import asyncio
import unittest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base
from app.models.inventory import Inventory
from app.models.inventory_history import InventoryHistory
from app.models.inventory_transaction import InventoryTransaction
from app.models.communication_log import CommunicationLog
from app.models.email_history import EmailHistory
from app.models.dealer import Dealer
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.customer_email import CustomerEmail
from app.models.supplier_reply import SupplierReply
from app.models.approval import Approval
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution
from app.models.user import User
from app.models.customer_response import CustomerResponse
from app.models.response_template import ResponseTemplate

from app.agents.operations_analytics.agent import operations_analytics_agent


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


class TestOperationsAnalyticsAgent(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()

        # Seed static data
        self.user = User(
            id=1,
            email="admin@opspilot.ai",
            hashed_password="x",
            full_name="Admin",
            role="admin",
            is_active=True,
        )
        self.db.add(self.user)

        self.supplier = Dealer(
            id=1,
            dealer_code="D001",
            name="Supplier Alpha",
            contact_email="alpha@supplier.com",
            phone="+919999999999",
            city="Delhi",
            avg_lead_time_days=4,
            reliability_score=4.8,
            status="active",
        )
        self.db.add(self.supplier)

        self.item_a = Inventory(
            id=1,
            product_id="P100",
            product_name="Wireless Keyboard",
            sku="WK-100",
            category="Keyboards",
            quantity_on_hand=5,
            quantity_reserved=0,
            available_stock=5,
            reorder_threshold=10,
            needs_reorder=True,
            unit="pcs",
            unit_price=100.0,
            primary_dealer_id=1,
            status="low_stock",
        )
        self.db.add(self.item_a)

        # Seed workflow log
        self.wf = WorkflowLog(
            id=1,
            workflow_name="Customer Order Intake Workflow",
            status="completed",
            trigger_type="email",
            customer_email_id=None,
            started_at=datetime.utcnow() - timedelta(minutes=5),
            completed_at=datetime.utcnow(),
            logs=[],
        )
        self.db.add(self.wf)

        self.exec_cia = AgentExecution(
            id=1,
            agent_name="Customer Intelligence Agent",
            agent_type="customer_intelligence",
            status="completed",
            success=True,
            workflow_log_id=1,
            execution_time_ms=120,
            tokens_used=150,
            created_at=datetime.utcnow(),
        )
        self.db.add(self.exec_cia)

        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_dry_run_no_database(self):
        output = run(operations_analytics_agent.execute(input_data={}, db=None))
        self.assertTrue(output.success)
        self.assertIn("operational_health_score", output.data)
        self.assertIn("kpis", output.data)
        self.assertIn("supplier_scorecard", output.data)
        self.assertEqual(output.data["kpis"]["total_workflows"], 10)

    def test_analytics_metrics_calculation(self):
        # Seed an additional failed workflow to test stats
        wf_failed = WorkflowLog(
            id=2,
            workflow_name="Customer Order Intake Workflow",
            status="failed",
            trigger_type="email",
            started_at=datetime.utcnow() - timedelta(minutes=2),
            completed_at=datetime.utcnow(),
            logs=[],
        )
        self.db.add(wf_failed)

        # Seed a delayed purchase order
        po = PurchaseOrder(
            id=1,
            po_number="PO-2026-0001",
            status="sent",
            total_amount=500.0,
            expected_delivery=datetime.utcnow() - timedelta(days=2),  # delayed
            supplier_id=1,
            priority="medium",
        )
        self.db.add(po)
        self.db.commit()

        # Mock LLM to run offline
        llm = MagicMock()
        llm.provider_name = "mock"
        llm_resp = MagicMock()
        llm_resp.content = '{"executive_summary": "AI summary text", "recommendations": ["Rec A", "Rec B", "Rec C"]}'
        llm_resp.tokens_used = 50
        llm_resp.provider = "mock"
        llm_resp.model = "mock-model"
        llm.complete = AsyncMock(return_value=llm_resp)

        # Assign mock LLM directly to the agent instance
        operations_analytics_agent._llm = llm
        output = run(operations_analytics_agent.execute(input_data={}, db=self.db))

        self.assertTrue(output.success)
        data = output.data
        self.assertIn("operational_health_score", data)
        self.assertEqual(data["kpis"]["total_workflows"], 2)
        self.assertEqual(data["kpis"]["completed_workflows"], 1)
        self.assertEqual(data["kpis"]["failed_workflows"], 1)

        # Verify supplier performance scorecard values
        self.assertEqual(len(data["supplier_scorecard"]), 1)
        card = data["supplier_scorecard"][0]
        self.assertEqual(card["supplier_name"], "Supplier Alpha")
        self.assertEqual(card["total_pos"], 1)
        self.assertEqual(card["delayed_pos_count"], 1)
        self.assertEqual(card["performance_rank"], 1)

        # Verify inventory insights
        self.assertEqual(len(data["inventory_insights"]), 1)
        insight = data["inventory_insights"][0]
        self.assertEqual(insight["sku"], "WK-100")
        self.assertTrue(insight["needs_reorder"])
        self.assertTrue(insight["predicted_shortage"])
        self.assertEqual(insight["recommended_reorder_qty"], 15)  # threshold=10 * 2 - available=5 => 15

        # Verify LLM responses
        self.assertEqual(data["executive_summary"], "AI summary text")
        self.assertEqual(data["recommendations"], ["Rec A", "Rec B", "Rec C"])
