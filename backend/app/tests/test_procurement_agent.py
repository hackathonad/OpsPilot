import unittest
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.base import Base
from app.models.inventory import Inventory
from app.models.dealer import Dealer
from app.models.user import User
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.approval import Approval
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution
from app.models.inventory_history import InventoryHistory
from app.models.inventory_transaction import InventoryTransaction
from app.models.customer_email import CustomerEmail
from app.models.supplier_reply import SupplierReply
from app.models.analytics_log import AnalyticsLog

from app.agents.procurement.supplier_selection import SupplierSelectionService
from app.agents.procurement.purchase_order_service import PurchaseOrderService
from app.agents.procurement.approval_service import ApprovalService
from app.agents.procurement.agent import ProcurementAgent


class TestProcurementAgent(unittest.TestCase):
    
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()
        
        # Seed default user
        self.user = User(
            id=1,
            email="guest@opspilot.ai",
            hashed_password="hashed_admin_password",
            full_name="Admin User",
            role="admin",
            is_active=True
        )
        self.db.add(self.user)
        
        # Seed dealers
        self.dealer_a = Dealer(
            id=1,
            dealer_code="D001",
            name="Alpha Keyboards Ltd.",
            contact_email="alpha@keyboards.com",
            products_supplied="Wireless Keyboards, mice",
            avg_lead_time_days=5,
            reliability_score=4.5,
            status="active"
        )
        self.dealer_b = Dealer(
            id=2,
            dealer_code="D002",
            name="Beta Electronics Hub",
            contact_email="beta@electronics.com",
            products_supplied="Wireless Keyboards, cables",
            avg_lead_time_days=3,
            reliability_score=4.8,  # Higher reliability score
            status="active"
        )
        self.dealer_c = Dealer(
            id=3,
            dealer_code="D003",
            name="Gamma Office Inc.",
            contact_email="gamma@office.com",
            products_supplied="Office chairs, furniture",
            avg_lead_time_days=2,
            reliability_score=4.2,
            status="active"
        )
        self.db.add(self.dealer_a)
        self.db.add(self.dealer_b)
        self.db.add(self.dealer_c)
        
        # Seed inventory
        self.item_a = Inventory(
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
            primary_dealer_id=self.dealer_a.id, # Alpha is preferred
            status="low_stock"
        )
        self.db.add(self.item_a)
        self.db.commit()
        
    def tearDown(self):
        self.db.close()
        
    def test_supplier_selection(self):
        # 1. Query for Wireless Keyboard.
        # Candidate A (Alpha): Supplies keyboard, reliability=4.5, lead_time=5, preferred=True
        # Candidate B (Beta): Supplies keyboard, reliability=4.8, lead_time=3, preferred=False
        # Ranking should pick Candidate B first because of higher reliability (4.8 > 4.5)
        selected = SupplierSelectionService.select_supplier(
            self.db,
            product_name="Wireless Keyboard",
            sku="WK-100",
            primary_dealer_id=self.item_a.primary_dealer_id
        )
        self.assertIsNotNone(selected)
        self.assertEqual(selected.id, self.dealer_b.id)  # Picks Beta Electronics
        
        # 2. Query where dealer Alpha is the ONLY active candidate for mice
        selected_mice = SupplierSelectionService.select_supplier(
            self.db,
            product_name="mice"
        )
        self.assertEqual(selected_mice.id, self.dealer_a.id)

    def test_purchase_order_generation(self):
        # Generate PO
        po = PurchaseOrderService.create_po(
            self.db,
            self.dealer_a,
            inventory_id=self.item_a.id,
            qty=10,
            unit_price=1000.0,
            priority="high",
            drafted_email="Email Body Copy"
        )
        
        self.assertIsNotNone(po)
        self.assertTrue(po.po_number.startswith("PO-"))
        self.assertEqual(po.supplier_id, self.dealer_a.id)
        self.assertEqual(po.total_amount, 10000.0)
        self.assertEqual(po.priority, "high")
        self.assertEqual(po.status, "draft")
        self.assertEqual(po.drafted_email, "Email Body Copy")
        
        # Check line item
        po_item = self.db.query(PurchaseOrderItem).filter(PurchaseOrderItem.purchase_order_id == po.id).first()
        self.assertIsNotNone(po_item)
        self.assertEqual(po_item.inventory_id, self.item_a.id)
        self.assertEqual(po_item.quantity, 10)
        self.assertEqual(po_item.unit_price, 1000.0)
        self.assertEqual(po_item.total_price, 10000.0)

    def test_approval_state_transitions(self):
        po = PurchaseOrderService.create_po(
            self.db,
            self.dealer_a,
            inventory_id=self.item_a.id,
            qty=10,
            unit_price=1000.0
        )
        
        # Create approval request
        approval = ApprovalService.create_approval_request(self.db, po, requested_by_user_id=1)
        self.db.refresh(po)
        self.assertEqual(po.status, "pending_approval")
        self.assertEqual(approval.status, "pending")
        self.assertEqual(approval.requested_by, 1)
        
        # Approve PO
        ApprovalService.approve_po(self.db, po, approved_by_user_id=1, comments="Looks good!")
        self.db.refresh(po)
        self.db.refresh(approval)
        self.assertEqual(po.status, "approved")
        self.assertEqual(approval.status, "approved")
        self.assertEqual(approval.comments, "Looks good!")
        
        # Approval no longer bypasses Supervisor with a mock Supplier Communication execution.
        supplier_agent_exec = self.db.query(AgentExecution).filter(
            AgentExecution.agent_type == "supplier_communication"
        ).first()
        self.assertIsNone(supplier_agent_exec)
        
        # Reject flow testing
        po_rej = PurchaseOrderService.create_po(
            self.db,
            self.dealer_b,
            inventory_id=self.item_a.id,
            qty=5,
            unit_price=1000.0
        )
        approval_rej = ApprovalService.create_approval_request(self.db, po_rej, requested_by_user_id=1)
        ApprovalService.reject_po(self.db, po_rej, rejected_by_user_id=1, comments="Too expensive.")
        self.db.refresh(po_rej)
        self.db.refresh(approval_rej)
        self.assertEqual(po_rej.status, "rejected")
        self.assertEqual(approval_rej.status, "rejected")
        self.assertEqual(approval_rej.comments, "Too expensive.")

    def test_workflow_logging(self):
        # Create workflow log
        wl = WorkflowLog(
            workflow_name="Procurement Agent Integration Test",
            status="running",
            logs=[]
        )
        self.db.add(wl)
        self.db.commit()
        
        # Trigger event logging through Approval service
        po = PurchaseOrderService.create_po(
            self.db,
            self.dealer_b,
            inventory_id=self.item_a.id,
            qty=20,
            unit_price=1000.0
        )
        
        ApprovalService.create_approval_request(
            self.db,
            po,
            requested_by_user_id=1,
            workflow_log_id=wl.id
        )
        
        self.db.refresh(wl)
        self.assertTrue(len(wl.logs) > 0)
        
        # Check first log event format
        first_event = wl.logs[0]
        self.assertEqual(first_event["event"], "APPROVAL_REQUESTED")
        self.assertIn("PO-", first_event["message"])

    def test_procurement_agent_execution(self):
        agent = ProcurementAgent()
        input_data = {
            "product": "Wireless Keyboard",
            "requested_quantity": 25
        }
        loop = asyncio.get_event_loop()
        output = loop.run_until_complete(agent.execute_core(input_data=input_data, db=self.db))
        
        self.assertTrue(output.success)
        self.assertEqual(output.data["requested_quantity"], 25)
        self.assertEqual(output.data["status"], "pending_approval")
        # Confirms offline fallback works (it picked dealer_b because of highest reliability)
        self.assertIn("Dear Beta Electronics Hub,", output.data["drafted_email"])


if __name__ == "__main__":
    unittest.main()
