from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class ApprovalBase(BaseModel):
    entity_type: str
    entity_id: int
    status: Optional[str] = "pending"
    requested_by: int
    approved_by: Optional[int] = None
    comments: Optional[str] = None

class ApprovalCreate(ApprovalBase):
    pass

class ApprovalUpdate(BaseModel):
    status: Optional[str] = None
    approved_by: Optional[int] = None
    comments: Optional[str] = None

class ApprovalResponse(ApprovalBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
