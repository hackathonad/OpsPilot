from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.dealer import (
    DealerCreate, DealerUpdate, DealerResponse,
    DealerWithInventory, PaginatedDealerResponse, DealerStats
)
from app.services.dealer import dealer_service

router = APIRouter()


@router.get("/stats", response_model=DealerStats)
async def get_dealer_stats(db: Session = Depends(get_db)):
    """Returns aggregate dealer statistics: total, active, avg reliability, avg lead time."""
    return dealer_service.get_stats(db)


@router.get("/", response_model=List[DealerResponse])
async def list_dealers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Retrieve all dealers."""
    return dealer_service.get_list(db, skip=skip, limit=limit)


@router.get("/{id}", response_model=DealerWithInventory)
async def get_dealer(id: int, db: Session = Depends(get_db)):
    """Get a single dealer with their full inventory product list."""
    return dealer_service.get_with_inventory(db, id=id)


@router.get("/{id}/inventory", response_model=DealerWithInventory)
async def get_dealer_inventory(id: int, db: Session = Depends(get_db)):
    """Get all inventory items supplied by a specific dealer."""
    return dealer_service.get_with_inventory(db, id=id)


@router.post("/", response_model=DealerResponse, status_code=status.HTTP_201_CREATED)
async def create_dealer(payload: DealerCreate, db: Session = Depends(get_db)):
    """Create a new dealer profile."""
    return dealer_service.create_item(db, obj_in=payload)


@router.patch("/{id}", response_model=DealerResponse)
async def update_dealer(id: int, payload: DealerUpdate, db: Session = Depends(get_db)):
    """Partially update a dealer's profile information."""
    return dealer_service.update_item(db, id=id, obj_in=payload)


@router.delete("/{id}", response_model=DealerResponse)
async def delete_dealer(id: int, db: Session = Depends(get_db)):
    """Delete a dealer profile."""
    return dealer_service.delete_item(db, id=id)
