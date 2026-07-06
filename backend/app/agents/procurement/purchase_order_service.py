import random
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.dealer import Dealer
from app.core.logging import logger

class PurchaseOrderService:
    """Service for managing Purchase Order generation and persistence."""
    
    @staticmethod
    def generate_po_number(db: Session) -> str:
        """
        Generate a unique PO number matching the format PO-YYYYMMDD-XXXX.
        """
        date_str = datetime.utcnow().strftime("%Y%m%d")
        
        # Ensure uniqueness by appending 4 random digits and checking existence
        for _ in range(10):
            rand_val = "".join(random.choices("0123456789", k=4))
            po_num = f"PO-{date_str}-{rand_val}"
            
            # Check if exists
            exists = db.query(PurchaseOrder).filter(PurchaseOrder.po_number == po_num).first()
            if not exists:
                return po_num
                
        # Fallback
        timestamp_sec = int(datetime.utcnow().timestamp()) % 10000
        return f"PO-{date_str}-{timestamp_sec:04d}"

    @staticmethod
    def create_po(
        db: Session,
        dealer: Dealer,
        inventory_id: int,
        qty: int,
        unit_price: float,
        priority: str = "medium",
        drafted_email: Optional[str] = None
    ) -> PurchaseOrder:
        """
        Generates and inserts a PurchaseOrder along with its items in draft state.
        """
        po_number = PurchaseOrderService.generate_po_number(db)
        
        lead_days = dealer.avg_lead_time_days if dealer.avg_lead_time_days is not None else 7
        expected_delivery = datetime.utcnow() + timedelta(days=lead_days)
        total_amount = qty * unit_price
        
        # Create core PO
        po = PurchaseOrder(
            po_number=po_number,
            supplier_id=dealer.id,
            status="draft",
            priority=priority,
            total_amount=total_amount,
            expected_delivery=expected_delivery,
            drafted_email=drafted_email,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(po)
        db.flush() # Generate po.id
        
        # Create associated item line
        item = PurchaseOrderItem(
            purchase_order_id=po.id,
            inventory_id=inventory_id,
            quantity=qty,
            unit_price=unit_price,
            total_price=total_amount
        )
        db.add(item)
        
        db.commit()
        db.refresh(po)
        
        logger.info(f"[PurchaseOrderService] Created Purchase Order {po.po_number} (ID: {po.id}) total value: {po.total_amount}")
        return po
