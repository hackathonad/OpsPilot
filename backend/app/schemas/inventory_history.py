from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class InventoryHistoryBase(BaseModel):
    inventory_id: int
    change_type: str            # restock, reservation, adjustment, release
    old_quantity: int
    new_quantity: int
    quantity_delta: int
    changed_by: Optional[str] = "system"
    notes: Optional[str] = None
    reference_id: Optional[str] = None


class InventoryHistoryCreate(InventoryHistoryBase):
    pass


class InventoryHistoryResponse(InventoryHistoryBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
