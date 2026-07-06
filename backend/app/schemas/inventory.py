from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


# ── Dealer embedded in inventory responses ──────────────────────────────────
class DealerSummary(BaseModel):
    id: int
    dealer_code: str
    name: str
    city: Optional[str] = None
    avg_lead_time_days: Optional[int] = None
    payment_terms: Optional[str] = None
    reliability_score: Optional[float] = None
    contact_email: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ── Core Inventory schemas ───────────────────────────────────────────────────
class InventoryBase(BaseModel):
    product_id: str = Field(..., description="Unique product identifier e.g. P001")
    product_name: str
    sku: str = Field(..., description="Unique Stock Keeping Unit e.g. WK-100")
    category: Optional[str] = None
    quantity_on_hand: Optional[int] = 0
    quantity_reserved: Optional[int] = 0
    available_stock: Optional[int] = 0
    reorder_threshold: Optional[int] = 10
    needs_reorder: Optional[bool] = False
    unit: Optional[str] = "pcs"
    unit_price: Optional[float] = 0.0
    primary_dealer_id: Optional[int] = None
    last_restocked_date: Optional[date] = None
    status: Optional[str] = "in_stock"


class InventoryCreate(InventoryBase):
    pass


class InventoryUpdate(BaseModel):
    product_name: Optional[str] = None
    category: Optional[str] = None
    quantity_on_hand: Optional[int] = None
    quantity_reserved: Optional[int] = None
    available_stock: Optional[int] = None
    reorder_threshold: Optional[int] = None
    needs_reorder: Optional[bool] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    primary_dealer_id: Optional[int] = None
    last_restocked_date: Optional[date] = None
    status: Optional[str] = None


class InventoryResponse(InventoryBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InventoryWithDealer(InventoryResponse):
    """Full inventory response embedding dealer info."""
    dealer: Optional[DealerSummary] = None

    model_config = ConfigDict(from_attributes=True)


# ── Pagination ───────────────────────────────────────────────────────────────
class PaginatedInventoryResponse(BaseModel):
    items: List[InventoryWithDealer]
    total: int
    page: int
    page_size: int
    total_pages: int


# ── Stats ────────────────────────────────────────────────────────────────────
class InventoryStats(BaseModel):
    total_products: int
    healthy_count: int
    low_stock_count: int
    critical_count: int
    out_of_stock_count: int
    needs_reorder_count: int
    total_inventory_value: float
    recently_restocked: int   # restocked in last 7 days
