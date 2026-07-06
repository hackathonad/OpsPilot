from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.inventory import (
    InventoryCreate, InventoryUpdate, InventoryResponse,
    InventoryWithDealer, PaginatedInventoryResponse, InventoryStats
)
from app.schemas.inventory_history import InventoryHistoryResponse
from app.services.inventory import inventory_service

router = APIRouter()


@router.get("/stats", response_model=InventoryStats)
async def get_inventory_stats(db: Session = Depends(get_db)):
    """
    Returns aggregate inventory statistics:
    total products, low stock count, critical count, inventory value, etc.
    """
    return inventory_service.get_stats(db)


@router.get("/categories", response_model=List[str])
async def get_inventory_categories(db: Session = Depends(get_db)):
    """Returns a list of distinct inventory categories for filter dropdowns."""
    return inventory_service.get_categories(db)


@router.get("/", response_model=PaginatedInventoryResponse)
async def list_inventory(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    dealer_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    needs_reorder: Optional[bool] = Query(None),
    sort_by: str = Query("product_name"),
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
):
    """
    Retrieve paginated inventory with full search, filter, and sort capabilities.
    Embeds dealer information in each inventory item.
    """
    return inventory_service.get_paginated_inventory(
        db,
        page=page,
        page_size=page_size,
        search=search,
        category=category,
        dealer_id=dealer_id,
        status=status,
        needs_reorder=needs_reorder,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{id}", response_model=InventoryWithDealer)
async def get_inventory_item(id: int, db: Session = Depends(get_db)):
    """Get a single inventory item with full dealer information."""
    return inventory_service.get_by_id_with_dealer(db, id=id)


@router.get("/{id}/history", response_model=List[InventoryHistoryResponse])
async def get_inventory_history(
    id: int,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Get the stock change history for a specific inventory item."""
    return inventory_service.get_history(db, inventory_id=id, limit=limit)


@router.post("/", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
async def create_inventory(payload: InventoryCreate, db: Session = Depends(get_db)):
    """Create a new inventory item. Status is auto-calculated from quantity vs reorder threshold."""
    return inventory_service.create_item(db, obj_in=payload)


@router.patch("/{id}", response_model=InventoryWithDealer)
async def update_inventory(id: int, payload: InventoryUpdate, db: Session = Depends(get_db)):
    """
    Partially update an inventory item.
    Stock status is automatically recalculated on update.
    """
    return inventory_service.update_item(db, id=id, obj_in=payload)


@router.delete("/{id}", response_model=InventoryResponse)
async def delete_inventory(id: int, db: Session = Depends(get_db)):
    """Delete an inventory item."""
    return inventory_service.delete_item(db, id=id)
