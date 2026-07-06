from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from app.models.inventory import Inventory
from app.models.inventory_transaction import InventoryTransaction
from app.models.inventory_history import InventoryHistory
from app.services.inventory import calculate_stock_status
from app.core.logging import logger

class ReservationService:
    """Handles stock reservations, transaction logging, and history records."""
    
    @staticmethod
    def reserve_stock(
        db: Session,
        item: Inventory,
        qty: int,
        reference_id: Optional[str] = None,
        reference_type: str = "agent",
        performed_by: str = "Inventory Agent"
    ) -> None:
        """
        Deducts available stock and creates transaction audit records.
        """
        if qty <= 0:
            return
            
        old_quantity = item.quantity_on_hand
        old_available = item.available_stock
        old_reserved = item.quantity_reserved or 0
        
        # 1. Update Inventory item
        item.quantity_reserved = old_reserved + qty
        item.available_stock = item.quantity_on_hand - item.quantity_reserved
        
        # Recalculate reorder needs and status
        item.needs_reorder = item.available_stock <= (item.reorder_threshold or 10)
        item.status = calculate_stock_status(item.available_stock, item.reorder_threshold or 10)
        item.updated_at = datetime.utcnow()
        
        db.add(item)
        db.flush() # flush to get database values or confirm constraints
        
        # 2. Log Inventory Transaction
        transaction = InventoryTransaction(
            inventory_id=item.id,
            transaction_type="reserve",
            quantity=qty,
            unit_price=item.unit_price,
            reference_id=reference_id,
            reference_type=reference_type,
            performed_by=performed_by,
            notes=f"Reserved {qty} unit(s) for customer request via {performed_by}",
            created_at=datetime.utcnow()
        )
        db.add(transaction)
        
        # 3. Log Inventory History
        history = InventoryHistory(
            inventory_id=item.id,
            change_type="reservation",
            old_quantity=old_available,
            new_quantity=item.available_stock,
            quantity_delta=-qty,
            changed_by=performed_by,
            notes=f"Reservation of {qty} units. Old reserved: {old_reserved}, New reserved: {item.quantity_reserved}",
            reference_id=reference_id,
            created_at=datetime.utcnow()
        )
        db.add(history)
        
        # Save changes to DB
        db.commit()
        db.refresh(item)
        logger.info(f"Successfully reserved {qty} units of SKU {item.sku}. New reserved: {item.quantity_reserved}, available: {item.available_stock}")
