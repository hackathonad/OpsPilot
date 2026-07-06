from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.inventory import Inventory
from app.schemas.inventory import (
    InventoryCreate, InventoryUpdate, InventoryWithDealer,
    PaginatedInventoryResponse, InventoryStats
)
from app.repositories.inventory import inventory_repository
from app.repositories.inventory_history import inventory_history_repository
from app.schemas.inventory_history import InventoryHistoryCreate
from app.services.base import BaseService
from app.core.exceptions import NotFoundException


def calculate_stock_status(available_stock: int, reorder_threshold: int) -> str:
    """
    Pure business logic: derive stock status from quantities.
    Never hardcodes status strings in UI.
    """
    if available_stock <= 0:
        return "out_of_stock"
    elif available_stock <= reorder_threshold * 0.4:
        return "critical"
    elif available_stock <= reorder_threshold:
        return "low_stock"
    return "healthy"


class InventoryService(BaseService[Inventory, InventoryCreate, InventoryUpdate]):

    def get_by_id_with_dealer(self, db: Session, *, id: int) -> Inventory:
        item = inventory_repository.get_with_dealer(db, id=id)
        if not item:
            raise NotFoundException(f"Inventory item with ID {id} not found")
        return item

    def get_paginated_inventory(
        self,
        db: Session,
        *,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        category: Optional[str] = None,
        dealer_id: Optional[int] = None,
        status: Optional[str] = None,
        needs_reorder: Optional[bool] = None,
        sort_by: str = "product_name",
        sort_order: str = "asc",
    ) -> PaginatedInventoryResponse:
        skip = (page - 1) * page_size
        items, total = inventory_repository.get_paginated(
            db,
            skip=skip,
            limit=page_size,
            search=search,
            category=category,
            dealer_id=dealer_id,
            status=status,
            needs_reorder=needs_reorder,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        total_pages = max(1, -(-total // page_size))  # ceiling division
        return PaginatedInventoryResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_stats(self, db: Session) -> InventoryStats:
        raw = inventory_repository.get_stats(db)
        return InventoryStats(**raw)

    def get_categories(self, db: Session) -> List[str]:
        return inventory_repository.get_distinct_categories(db)

    def get_history(self, db: Session, *, inventory_id: int, limit: int = 50) -> list:
        # Verify inventory exists
        if not inventory_repository.get(db, inventory_id):
            raise NotFoundException(f"Inventory item with ID {inventory_id} not found")
        return inventory_history_repository.get_by_inventory_id(
            db, inventory_id=inventory_id, limit=limit
        )

    def create_item(self, db: Session, *, obj_in: InventoryCreate) -> Inventory:
        # Auto-calculate status before persisting
        status = calculate_stock_status(
            obj_in.available_stock or 0,
            obj_in.reorder_threshold or 10
        )
        data = obj_in.model_dump()
        data["status"] = status
        from app.schemas.inventory import InventoryCreate as IC
        patched = IC(**data)
        return inventory_repository.create(db, obj_in=patched)

    def update_item(self, db: Session, *, id: int, obj_in: InventoryUpdate) -> Inventory:
        db_obj = self.get_by_id(db, id)
        updated = inventory_repository.update(db, db_obj=db_obj, obj_in=obj_in)
        # Recalculate status after update
        new_status = calculate_stock_status(
            updated.available_stock or 0,
            updated.reorder_threshold or 10
        )
        if updated.status != new_status:
            updated.status = new_status
            db.commit()
            db.refresh(updated)
        return updated


inventory_service = InventoryService(inventory_repository)
