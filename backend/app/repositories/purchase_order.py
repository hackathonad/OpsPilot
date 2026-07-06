from typing import List
from sqlalchemy.orm import Session
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.schemas.purchase_order import PurchaseOrderCreate, PurchaseOrderUpdate
from app.repositories.base import BaseRepository

class PurchaseOrderRepository(BaseRepository[PurchaseOrder, PurchaseOrderCreate, PurchaseOrderUpdate]):
    def create(self, db: Session, *, obj_in: PurchaseOrderCreate) -> PurchaseOrder:
        # Create core PurchaseOrder
        db_obj = PurchaseOrder(
            status=obj_in.status or "draft",
            expected_delivery=obj_in.expected_delivery,
            total_amount=0.0
        )
        db.add(db_obj)
        db.flush()  # Generate purchase_order.id
        
        # Create associated items and compute total price
        total_amount = 0.0
        for item_in in obj_in.items:
            item_total = item_in.quantity * item_in.unit_price
            total_amount += item_total
            
            db_item = PurchaseOrderItem(
                purchase_order_id=db_obj.id,
                inventory_id=item_in.inventory_id,
                quantity=item_in.quantity,
                unit_price=item_in.unit_price,
                total_price=item_total
            )
            db.add(db_item)
            
        db_obj.total_amount = total_amount
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

purchase_order_repository = PurchaseOrderRepository(PurchaseOrder)
