from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class SupplierReplyBase(BaseModel):
    supplier_id: int
    email_subject: Optional[str] = None
    email_body: Optional[str] = None
    received_at: Optional[datetime] = None
    status: Optional[str] = "unread"

class SupplierReplyCreate(SupplierReplyBase):
    pass

class SupplierReplyUpdate(BaseModel):
    supplier_id: Optional[int] = None
    email_subject: Optional[str] = None
    email_body: Optional[str] = None
    status: Optional[str] = None

class SupplierReplyResponse(SupplierReplyBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
