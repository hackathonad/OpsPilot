from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class CustomerEmailBase(BaseModel):
    sender: str
    recipient: str
    subject: Optional[str] = None
    body: Optional[str] = None
    received_at: Optional[datetime] = None
    status: Optional[str] = "unread"
    priority: Optional[str] = "medium"

class CustomerEmailCreate(CustomerEmailBase):
    pass

class CustomerEmailUpdate(BaseModel):
    sender: Optional[str] = None
    recipient: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None

class CustomerEmailResponse(CustomerEmailBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
