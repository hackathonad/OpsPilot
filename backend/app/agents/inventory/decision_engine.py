from typing import Tuple, Optional
from app.models.inventory import Inventory
from app.agents.inventory.stock_helpers import calculate_available_stock, is_below_reorder_threshold

class InventoryDecisionEngine:
    """
    Deterministic business logic engine for inventory checks.
    Does NOT use LLMs.
    """
    
    @staticmethod
    def evaluate_stock(item: Inventory, requested_qty: int) -> Tuple[str, int, bool, str]:
        """
        Evaluate stock availability based on business rules.
        Returns:
            Tuple[status, reserved_qty, requires_procurement, recommended_next_agent]
        """
        available_qty = calculate_available_stock(item)
        
        # Rule 1: No stock at all or insufficient stock
        if available_qty <= 0 or available_qty < requested_qty:
            return (
                "OUT_OF_STOCK",
                0,
                True,
                "Procurement Agent"
            )
            
        # Rule 2: Sufficient stock, but reservation drops available stock below reorder threshold
        remaining_stock = available_qty - requested_qty
        if is_below_reorder_threshold(item, remaining_stock):
            return (
                "LOW_STOCK",
                requested_qty,
                True,
                "Procurement Agent"
            )
            
        # Rule 3: Sufficient stock and remains healthy after reservation
        return (
            "AVAILABLE",
            requested_qty,
            False,
            "Supervisor Agent"
        )
