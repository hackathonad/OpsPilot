from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict

class PurchaseOrderItemBase(BaseModel):
    inventory_id: int
    quantity: int
    unit_price: float

class PurchaseOrderItemCreate(PurchaseOrderItemBase):
    pass

class PurchaseOrderItemResponse(PurchaseOrderItemBase):
    id: int
    purchase_order_id: int
    total_price: float

    model_config = ConfigDict(from_attributes=True)


class PurchaseOrderBase(BaseModel):
    status: Optional[str] = "draft"
    expected_delivery: Optional[datetime] = None

class PurchaseOrderCreate(PurchaseOrderBase):
    items: List[PurchaseOrderItemCreate]

class PurchaseOrderUpdate(BaseModel):
    status: Optional[str] = None
    expected_delivery: Optional[datetime] = None

class PurchaseOrderResponse(PurchaseOrderBase):
    id: int
    total_amount: float
    created_at: datetime
    updated_at: datetime
    items: List[PurchaseOrderItemResponse]

    model_config = ConfigDict(from_attributes=True)
