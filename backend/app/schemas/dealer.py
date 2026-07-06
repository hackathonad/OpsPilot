from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


# ── Inventory summary embedded in dealer responses ───────────────────────────
class InventorySummary(BaseModel):
    id: int
    product_id: str
    product_name: str
    sku: str
    category: Optional[str] = None
    available_stock: int
    status: str
    unit_price: float

    model_config = ConfigDict(from_attributes=True)


# ── Core Dealer schemas ───────────────────────────────────────────────────────
class DealerBase(BaseModel):
    dealer_code: str
    name: str
    contact_email: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    products_supplied: Optional[str] = None
    avg_lead_time_days: Optional[int] = 7
    payment_terms: Optional[str] = "Net 30"
    reliability_score: Optional[float] = 5.0
    status: Optional[str] = "active"


class DealerCreate(DealerBase):
    pass


class DealerUpdate(BaseModel):
    name: Optional[str] = None
    contact_email: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    products_supplied: Optional[str] = None
    avg_lead_time_days: Optional[int] = None
    payment_terms: Optional[str] = None
    reliability_score: Optional[float] = None
    status: Optional[str] = None


class DealerResponse(DealerBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DealerWithInventory(DealerResponse):
    """Full dealer response embedding its inventory product list."""
    inventory_items: List[InventorySummary] = []

    model_config = ConfigDict(from_attributes=True)


# ── Pagination ────────────────────────────────────────────────────────────────
class PaginatedDealerResponse(BaseModel):
    items: List[DealerResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ── Stats ─────────────────────────────────────────────────────────────────────
class DealerStats(BaseModel):
    total_dealers: int
    active_dealers: int
    avg_reliability_score: float
    avg_lead_time_days: float
