from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.analytics.schemas import InventoryTrendItem, InventoryTrendReport
from app.models.customer_response import CustomerResponse
from app.models.inventory import Inventory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem


def _build_item(
    inventory: Inventory,
    movement_volume: int,
    order_frequency: int,
    ordered_quantity: int,
    trend_label: str,
) -> InventoryTrendItem:
    reorder_threshold = inventory.reorder_threshold or 0
    available_stock = inventory.available_stock or 0
    recommended_reorder_qty = max(reorder_threshold * 2 - available_stock, 0)
    return InventoryTrendItem(
        inventory_id=inventory.id,
        sku=inventory.sku,
        product_name=inventory.product_name,
        category=inventory.category,
        available_stock=available_stock,
        reorder_threshold=reorder_threshold,
        movement_volume=movement_volume,
        order_frequency=order_frequency,
        ordered_quantity=ordered_quantity,
        recommended_reorder_qty=recommended_reorder_qty,
        trend_label=trend_label,
    )


def detect_inventory_trends(db: Optional[Session], range_days: int = 30, limit: int = 10) -> InventoryTrendReport:
    if db is None:
        return InventoryTrendReport()

    cutoff = datetime.utcnow() - timedelta(days=range_days)
    inventories = db.query(Inventory).all()

    movement_by_inventory: Dict[int, int] = defaultdict(int)
    for transaction in (
        db.query(InventoryTransaction)
        .filter(InventoryTransaction.created_at >= cutoff)
        .all()
    ):
        if transaction.transaction_type in {"out", "reserve"}:
            movement_by_inventory[transaction.inventory_id] += abs(transaction.quantity or 0)

    order_stats = (
        db.query(
            PurchaseOrderItem.inventory_id,
            func.count(PurchaseOrderItem.id),
            func.coalesce(func.sum(PurchaseOrderItem.quantity), 0),
        )
        .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderItem.purchase_order_id)
        .filter(PurchaseOrder.created_at >= cutoff)
        .group_by(PurchaseOrderItem.inventory_id)
        .all()
    )
    order_frequency_by_inventory = {row[0]: int(row[1] or 0) for row in order_stats}
    ordered_quantity_by_inventory = {row[0]: int(row[2] or 0) for row in order_stats}

    low_stock_products: List[InventoryTrendItem] = []
    replenishment_candidates: List[InventoryTrendItem] = []
    fast_moving_inventory: List[InventoryTrendItem] = []
    slow_moving_inventory: List[InventoryTrendItem] = []
    frequently_ordered_products: List[InventoryTrendItem] = []

    for inventory in inventories:
        movement_volume = movement_by_inventory.get(inventory.id, 0)
        order_frequency = order_frequency_by_inventory.get(inventory.id, 0)
        ordered_quantity = ordered_quantity_by_inventory.get(inventory.id, 0)
        item = _build_item(
            inventory,
            movement_volume=movement_volume,
            order_frequency=order_frequency,
            ordered_quantity=ordered_quantity,
            trend_label="stable",
        )

        shortage = (inventory.reorder_threshold or 0) - (inventory.available_stock or 0)
        if (inventory.needs_reorder or inventory.available_stock <= (inventory.reorder_threshold or 0)):
            item.trend_label = "low_stock"
            low_stock_products.append(item)
            replenishment_candidates.append(item)

        if movement_volume > 0:
            fast_moving_inventory.append(
                item.model_copy(update={"trend_label": "fast_moving"})
            )

        if movement_volume <= 2 and (inventory.available_stock or 0) > (inventory.reorder_threshold or 0):
            slow_moving_inventory.append(
                item.model_copy(update={"trend_label": "slow_moving"})
            )

        if order_frequency > 0:
            frequently_ordered_products.append(
                item.model_copy(update={"trend_label": "frequently_ordered"})
            )

    low_stock_products.sort(key=lambda item: (item.available_stock - item.reorder_threshold, -item.ordered_quantity))
    fast_moving_inventory.sort(key=lambda item: (-item.movement_volume, -item.ordered_quantity, item.product_name))
    slow_moving_inventory.sort(key=lambda item: (item.movement_volume, -item.available_stock, item.product_name))
    frequently_ordered_products.sort(key=lambda item: (-item.order_frequency, -item.ordered_quantity, item.product_name))
    replenishment_candidates.sort(key=lambda item: (item.available_stock - item.reorder_threshold, -item.ordered_quantity))

    customer_signals = Counter(
        response.situation
        for response in db.query(CustomerResponse)
        .filter(CustomerResponse.created_at >= cutoff)
        .all()
        if response.situation in {"low_stock", "out_of_stock", "restocking", "supplier_delay"}
    )

    return InventoryTrendReport(
        low_stock_products=low_stock_products[:limit],
        fast_moving_inventory=fast_moving_inventory[:limit],
        slow_moving_inventory=slow_moving_inventory[:limit],
        frequently_ordered_products=frequently_ordered_products[:limit],
        replenishment_candidates=replenishment_candidates[:limit],
        customer_pressure_signals=dict(customer_signals),
    )
