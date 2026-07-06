import unittest
import asyncio
from datetime import datetime, date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base
from app.models.inventory import Inventory
from app.models.dealer import Dealer
from app.models.user import User
from app.models.inventory_history import InventoryHistory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.customer_email import CustomerEmail
from app.models.supplier_reply import SupplierReply
from app.models.approval import Approval
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution
from app.models.analytics_log import AnalyticsLog

from app.agents.inventory.stock_helpers import find_inventory_item, calculate_available_stock
from app.agents.inventory.decision_engine import InventoryDecisionEngine
from app.agents.inventory.reservation_service import ReservationService
from app.agents.inventory.agent import InventoryAgent


class TestInventoryAgent(unittest.TestCase):
    
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()
        
        # Seed a dealer
        self.dealer = Dealer(
            dealer_code="D999",
            name="Test Supplier Co.",
            contact_email="test@supplier.com",
            phone="+91 99999 99999",
            city="Mumbai",
            status="active"
        )
        self.db.add(self.dealer)
        self.db.flush()
        
        # Seed inventory products
        self.item_a = Inventory(
            product_id="P901",
            product_name="Test Widget A",
            sku="T-100",
            category="Test",
            quantity_on_hand=20,
            quantity_reserved=5,
            available_stock=15,
            reorder_threshold=10,
            needs_reorder=False,
            unit="pcs",
            unit_price=100.0,
            primary_dealer_id=self.dealer.id,
            status="healthy"
        )
        self.item_b = Inventory(
            product_id="P902",
            product_name="Test Gadget B",
            sku="T-200",
            category="Test",
            quantity_on_hand=8,
            quantity_reserved=1,
            available_stock=7,
            reorder_threshold=10,
            needs_reorder=True,
            unit="pcs",
            unit_price=200.0,
            primary_dealer_id=self.dealer.id,
            status="low_stock"
        )
        self.db.add(self.item_a)
        self.db.add(self.item_b)
        self.db.commit()
        
    def tearDown(self):
        self.db.close()
        
    def test_stock_calculation_helpers(self):
        item = self.db.query(Inventory).filter(Inventory.sku == "T-100").first()
        self.assertEqual(calculate_available_stock(item), 15)
        
        # Exact SKU match
        self.assertEqual(find_inventory_item(self.db, "T-100").product_id, "P901")
        # Case-insensitive SKU match
        self.assertEqual(find_inventory_item(self.db, "t-100").product_id, "P901")
        # Parenthesized SKU match
        self.assertEqual(find_inventory_item(self.db, "Wireless Keyboard (T-100)").product_id, "P901")
        # Exact Name match
        self.assertEqual(find_inventory_item(self.db, "Test Widget A").sku, "T-100")
        # Partial Name match
        self.assertEqual(find_inventory_item(self.db, "Widget").sku, "T-100")
        # Non-existing item
        self.assertIsNone(find_inventory_item(self.db, "NonExisting"))
        
    def test_decision_engine(self):
        item = self.db.query(Inventory).filter(Inventory.sku == "T-100").first()
        
        # Scenario 1: Stock is AVAILABLE and remains healthy
        status, reserved_qty, requires_proc, next_agent = InventoryDecisionEngine.evaluate_stock(item, 2)
        self.assertEqual(status, "AVAILABLE")
        self.assertEqual(reserved_qty, 2)
        self.assertFalse(requires_proc)
        self.assertEqual(next_agent, "Supervisor Agent")
        
        # Scenario 2: Stock is AVAILABLE but reservation pushes remaining stock below threshold
        status, reserved_qty, requires_proc, next_agent = InventoryDecisionEngine.evaluate_stock(item, 8)
        self.assertEqual(status, "LOW_STOCK")
        self.assertEqual(reserved_qty, 8)
        self.assertTrue(requires_proc)
        self.assertEqual(next_agent, "Procurement Agent")
        
        # Scenario 3: Insufficient stock (OUT_OF_STOCK)
        status, reserved_qty, requires_proc, next_agent = InventoryDecisionEngine.evaluate_stock(item, 25)
        self.assertEqual(status, "OUT_OF_STOCK")
        self.assertEqual(reserved_qty, 0)
        self.assertTrue(requires_proc)
        self.assertEqual(next_agent, "Procurement Agent")
        
    def test_reservation_service(self):
        item = self.db.query(Inventory).filter(Inventory.sku == "T-100").first()
        self.assertEqual(item.quantity_reserved, 5)
        self.assertEqual(item.available_stock, 15)
        
        # Perform reservation
        ReservationService.reserve_stock(self.db, item, 5, reference_id="wf_999", reference_type="workflow")
        
        # Check DB state updates
        self.db.refresh(item)
        self.assertEqual(item.quantity_reserved, 10)
        self.assertEqual(item.available_stock, 10)
        self.assertTrue(item.needs_reorder)
        self.assertEqual(item.status, "low_stock")
        
        # Verify transaction log exists
        from app.models.inventory_transaction import InventoryTransaction
        txn = self.db.query(InventoryTransaction).filter(InventoryTransaction.reference_id == "wf_999").first()
        self.assertIsNotNone(txn)
        self.assertEqual(txn.transaction_type, "reserve")
        self.assertEqual(txn.quantity, 5)
        
        # Verify history log exists
        from app.models.inventory_history import InventoryHistory
        hist = self.db.query(InventoryHistory).filter(InventoryHistory.reference_id == "wf_999").first()
        self.assertIsNotNone(hist)
        self.assertEqual(hist.change_type, "reservation")
        self.assertEqual(hist.quantity_delta, -5)
        
    def test_inventory_agent_execution(self):
        agent = InventoryAgent()
        
        # Run agent execution for AVAILABLE stock
        input_data = {
            "product": "Test Widget A",
            "requested_quantity": 3
        }
        
        loop = asyncio.get_event_loop()
        output = loop.run_until_complete(agent.execute_core(input_data=input_data, db=self.db))
        
        self.assertTrue(output.success)
        self.assertEqual(output.data["product"], "Test Widget A")
        self.assertEqual(output.data["requested_quantity"], 3)
        self.assertEqual(output.data["reserved_quantity"], 3)
        self.assertEqual(output.data["status"], "AVAILABLE")
        self.assertFalse(output.data["requires_procurement"])
        self.assertEqual(output.next_agent, "Supervisor Agent")


if __name__ == "__main__":
    unittest.main()
