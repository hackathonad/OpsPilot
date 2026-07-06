import asyncio
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.agents.analytics.agent import operations_analytics_agent
from app.agents.analytics.kpi_calculator import calculate_kpis
from app.agents.analytics.supplier_performance import calculate_supplier_performance
from app.agents.analytics.trend_detector import detect_inventory_trends
from app.agents.analytics.recommendation_engine import generate_recommendations
from app.agents.analytics.report_builder import build_report
from app.api.v1.endpoints.analytics import router as analytics_router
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


class AnalyticsTestCase(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()

        self.supplier_good = Dealer(
            id=1,
            dealer_code="D100",
            name="Reliable Supplies",
            contact_email="good@supplier.com",
            city="Mumbai",
            avg_lead_time_days=4,
            reliability_score=4.8,
            status="active",
        )
        self.supplier_bad = Dealer(
            id=2,
            dealer_code="D200",
            name="Delay Traders",
            contact_email="bad@supplier.com",
            city="Delhi",
            avg_lead_time_days=9,
            reliability_score=2.7,
            status="active",
        )
        self.db.add_all([self.supplier_good, self.supplier_bad])

        self.inventory_fast = Inventory(
            id=1,
            product_id="P100",
            product_name="Fast Moving Keyboard",
            sku="F-100",
            category="Peripherals",
            quantity_on_hand=10,
            quantity_reserved=2,
            available_stock=8,
            reorder_threshold=12,
            needs_reorder=True,
            primary_dealer_id=1,
            unit_price=100.0,
            status="low_stock",
        )
        self.inventory_slow = Inventory(
            id=2,
            product_id="P200",
            product_name="Slow Moving Monitor",
            sku="S-200",
            category="Displays",
            quantity_on_hand=50,
            quantity_reserved=0,
            available_stock=50,
            reorder_threshold=10,
            needs_reorder=False,
            primary_dealer_id=2,
            unit_price=350.0,
            status="healthy",
        )
        self.inventory_low = Inventory(
            id=3,
            product_id="P300",
            product_name="Low Stock Mouse",
            sku="L-300",
            category="Peripherals",
            quantity_on_hand=3,
            quantity_reserved=0,
            available_stock=3,
            reorder_threshold=15,
            needs_reorder=True,
            primary_dealer_id=1,
            unit_price=25.0,
            status="critical",
        )
        self.db.add_all([self.inventory_fast, self.inventory_slow, self.inventory_low])

        now = datetime.utcnow()
        self.workflow_completed = WorkflowLog(
            id=1,
            workflow_name="Order Workflow",
            status="completed",
            trigger_type="email",
            started_at=now - timedelta(minutes=10),
            completed_at=now - timedelta(minutes=5),
            logs=[],
        )
        self.workflow_failed = WorkflowLog(
            id=2,
            workflow_name="Order Workflow",
            status="failed",
            trigger_type="manual",
            started_at=now - timedelta(minutes=20),
            completed_at=now - timedelta(minutes=18),
            logs=[],
        )
        self.db.add_all([self.workflow_completed, self.workflow_failed])

        self.approval_auto = AgentExecution(
            id=1,
            agent_name="Approval Agent",
            agent_type="approval",
            status="completed",
            success=True,
            workflow_log_id=1,
            execution_time_ms=240,
            tokens_used=120,
            output_data={"auto_approved": True, "requires_manual_review": False},
            created_at=now - timedelta(minutes=7),
        )
        self.approval_manual = AgentExecution(
            id=2,
            agent_name="Approval Agent",
            agent_type="approval",
            status="completed",
            success=True,
            workflow_log_id=2,
            execution_time_ms=420,
            tokens_used=150,
            output_data={"auto_approved": False, "requires_manual_review": True},
            created_at=now - timedelta(minutes=17),
        )
        self.inventory_execution = AgentExecution(
            id=3,
            agent_name="Inventory Agent",
            agent_type="inventory",
            status="completed",
            success=True,
            workflow_log_id=1,
            execution_time_ms=180,
            tokens_used=40,
            output_data={"status": "AVAILABLE"},
            created_at=now - timedelta(minutes=8),
        )
        self.db.add_all([self.approval_auto, self.approval_manual, self.inventory_execution])

        self.po_good = PurchaseOrder(
            id=1,
            po_number="PO-100",
            status="delivered",
            total_amount=1000.0,
            created_at=now - timedelta(days=4),
            expected_delivery=now - timedelta(days=1),
            supplier_id=1,
            priority="high",
        )
        self.po_bad = PurchaseOrder(
            id=2,
            po_number="PO-200",
            status="sent",
            total_amount=2000.0,
            created_at=now - timedelta(days=5),
            expected_delivery=now - timedelta(days=2),
            supplier_id=2,
            priority="medium",
        )
        self.db.add_all([self.po_good, self.po_bad])
        self.db.flush()

        self.po_item_fast = PurchaseOrderItem(
            id=1,
            purchase_order_id=1,
            inventory_id=1,
            quantity=20,
            unit_price=100.0,
            total_price=2000.0,
        )
        self.po_item_low = PurchaseOrderItem(
            id=2,
            purchase_order_id=2,
            inventory_id=3,
            quantity=10,
            unit_price=25.0,
            total_price=250.0,
        )
        self.db.add_all([self.po_item_fast, self.po_item_low])

        self.txn_fast = InventoryTransaction(
            id=1,
            inventory_id=1,
            transaction_type="out",
            quantity=12,
            reference_id="WF-1",
            reference_type="workflow",
            performed_by="system",
            created_at=now - timedelta(days=1),
        )
        self.txn_slow = InventoryTransaction(
            id=2,
            inventory_id=2,
            transaction_type="out",
            quantity=1,
            reference_id="WF-2",
            reference_type="workflow",
            performed_by="system",
            created_at=now - timedelta(days=1),
        )
        self.db.add_all([self.txn_fast, self.txn_slow])

        self.supplier_reply_delay = SupplierReply(
            id=1,
            supplier_id=2,
            po_number="PO-200",
            delivery_status="delayed",
            status="processed",
            received_at=now - timedelta(days=2),
            parsed_data={"delay_detected": True},
        )
        self.db.add(self.supplier_reply_delay)

        self.customer_response_low = CustomerResponse(
            id=1,
            workflow_log_id=1,
            customer_email="customer@example.com",
            customer_name="Customer One",
            situation="low_stock",
            subject="Update",
            body="Low stock",
            product="Fast Moving Keyboard",
            quantity=5,
            available_quantity=8,
            expected_delivery="3 days",
            status="sent",
            sent_at=now - timedelta(days=1),
        )
        self.customer_response_out = CustomerResponse(
            id=2,
            workflow_log_id=2,
            customer_email="customer2@example.com",
            customer_name="Customer Two",
            situation="out_of_stock",
            subject="Update",
            body="Out of stock",
            product="Low Stock Mouse",
            quantity=10,
            available_quantity=0,
            expected_delivery="7 days",
            status="sent",
            sent_at=now - timedelta(days=1),
        )
        self.db.add_all([self.customer_response_low, self.customer_response_out])
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_kpi_calculator_metrics(self):
        kpis = calculate_kpis(self.db)

        self.assertEqual(kpis.total_workflows, 2)
        self.assertEqual(kpis.successful_workflows, 1)
        self.assertEqual(kpis.failed_workflows, 1)
        self.assertAlmostEqual(kpis.average_execution_time_ms, 280.0)
        self.assertAlmostEqual(kpis.average_tokens_used, 103.33, places=2)
        self.assertEqual(kpis.auto_approval_rate, 50.0)
        self.assertEqual(kpis.manual_approval_rate, 50.0)
        self.assertEqual(kpis.workflow_success_percentage, 50.0)

    def test_trend_detector_returns_inventory_buckets(self):
        trends = detect_inventory_trends(self.db, range_days=30, limit=5)

        self.assertGreaterEqual(len(trends.low_stock_products), 1)
        self.assertEqual(trends.low_stock_products[0].sku, "L-300")
        self.assertGreaterEqual(len(trends.fast_moving_inventory), 1)
        self.assertGreaterEqual(len(trends.slow_moving_inventory), 1)
        self.assertGreaterEqual(len(trends.frequently_ordered_products), 1)
        self.assertIn("low_stock", trends.customer_pressure_signals)
        self.assertIn("out_of_stock", trends.customer_pressure_signals)

    def test_supplier_performance_scoring(self):
        suppliers = calculate_supplier_performance(self.db, range_days=30, limit=5)

        self.assertEqual(suppliers.total_purchase_orders, 2)
        self.assertEqual(suppliers.total_fulfilled_purchase_orders, 1)
        self.assertGreaterEqual(len(suppliers.top_performers), 1)
        self.assertEqual(suppliers.top_performers[0].supplier_name, "Reliable Supplies")
        self.assertGreaterEqual(suppliers.lowest_performers[0].delay_percentage, suppliers.top_performers[0].delay_percentage)

    def test_recommendation_engine_generates_actions(self):
        kpis = calculate_kpis(self.db)
        trends = detect_inventory_trends(self.db, range_days=30, limit=5)
        suppliers = calculate_supplier_performance(self.db, range_days=30, limit=5)

        recommendations = generate_recommendations(kpis, trends, suppliers)

        self.assertGreaterEqual(len(recommendations), 3)
        self.assertTrue(any("Reorder inventory" in item for item in recommendations))
        self.assertTrue(any("manual approvals" in item or "approval threshold" in item for item in recommendations))

    def test_report_builder_returns_health_score(self):
        kpis = calculate_kpis(self.db)
        trends = detect_inventory_trends(self.db, range_days=30, limit=5)
        suppliers = calculate_supplier_performance(self.db, range_days=30, limit=5)
        recommendations = generate_recommendations(kpis, trends, suppliers)

        report = build_report(kpis, trends, suppliers, recommendations)

        self.assertIn("operational_health_score", report)
        self.assertIn("executive_summary", report)
        self.assertIn("supplier_report", report)
        self.assertIn("inventory_report", report)
        self.assertGreaterEqual(report["operational_health_score"], 0.0)

    def test_agent_execution_builds_dashboard(self):
        output = run(operations_analytics_agent.execute({}, db=self.db))

        self.assertTrue(output.success)
        self.assertIn("operational_health_score", output.data)
        self.assertIn("kpis", output.data)
        self.assertIn("trends", output.data)
        self.assertIn("supplier_performance", output.data)
        self.assertGreaterEqual(len(output.data["recommendations"]), 1)

    def test_health_check(self):
        result = operations_analytics_agent.health_check(self.db)

        self.assertTrue(result["healthy"])
        self.assertTrue(result["database_connected"])
        self.assertEqual(result["total_workflows"], 2)


class TestAnalyticsEndpointsIntegration(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()

        dealer = Dealer(
            id=1,
            dealer_code="D300",
            name="Endpoint Supplier",
            contact_email="endpoint@supplier.com",
            city="Pune",
            avg_lead_time_days=5,
            reliability_score=4.5,
            status="active",
        )
        inventory = Inventory(
            id=1,
            product_id="P900",
            product_name="Endpoint Widget",
            sku="E-900",
            category="Endpoint",
            quantity_on_hand=4,
            quantity_reserved=0,
            available_stock=4,
            reorder_threshold=10,
            needs_reorder=True,
            primary_dealer_id=1,
            unit_price=90.0,
            status="low_stock",
        )
        workflow = WorkflowLog(
            id=1,
            workflow_name="Endpoint Workflow",
            status="completed",
            trigger_type="manual",
            started_at=datetime.utcnow() - timedelta(minutes=5),
            completed_at=datetime.utcnow(),
            logs=[],
        )
        execution = AgentExecution(
            id=1,
            agent_name="Approval Agent",
            agent_type="approval",
            status="completed",
            success=True,
            workflow_log_id=1,
            execution_time_ms=120,
            tokens_used=30,
            output_data={"auto_approved": True, "requires_manual_review": False},
            created_at=datetime.utcnow(),
        )
        purchase_order = PurchaseOrder(
            id=1,
            po_number="PO-ENDPOINT",
            status="delivered",
            total_amount=500.0,
            created_at=datetime.utcnow() - timedelta(days=3),
            expected_delivery=datetime.utcnow() - timedelta(days=1),
            supplier_id=1,
            priority="medium",
        )
        purchase_order_item = PurchaseOrderItem(
            id=1,
            purchase_order_id=1,
            inventory_id=1,
            quantity=5,
            unit_price=90.0,
            total_price=450.0,
        )
        self.db.add_all([dealer, inventory, workflow, execution, purchase_order, purchase_order_item])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        app.dependency_overrides.clear()

    def test_dashboard_summary_and_recommendations_endpoints(self):
        def override_get_db():
            try:
                yield self.db
            finally:
                pass

        app.dependency_overrides[get_db] = override_get_db

        with patch("app.main.init_db", return_value=None):
            with TestClient(app) as client:
                dashboard = client.get("/api/v1/analytics/dashboard")
                self.assertEqual(dashboard.status_code, 200)
                self.assertIn("operational_health_score", dashboard.json())

                summary = client.get("/api/v1/analytics/summary")
                self.assertEqual(summary.status_code, 200)
                self.assertIn("executive_summary", summary.json())

                recommendations = client.get("/api/v1/analytics/recommendations")
                self.assertEqual(recommendations.status_code, 200)
                self.assertIn("recommendations", recommendations.json())

                supplier_performance = client.get("/api/v1/analytics/supplier-performance")
                self.assertEqual(supplier_performance.status_code, 200)
                self.assertIn("suppliers", supplier_performance.json())

                inventory_insights = client.get("/api/v1/analytics/inventory-insights")
                self.assertEqual(inventory_insights.status_code, 200)
                self.assertIn("low_stock_products", inventory_insights.json())


if __name__ == "__main__":
    unittest.main()
