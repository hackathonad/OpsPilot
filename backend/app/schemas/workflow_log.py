from datetime import datetime
from typing import List, Optional, Any
from pydantic import BaseModel, ConfigDict

class WorkflowLogBase(BaseModel):
    workflow_name: str
    status: Optional[str] = "running"
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    trigger_type: Optional[str] = "email"
    customer_email_id: Optional[int] = None
    logs: Optional[List[Any]] = None

class WorkflowLogCreate(WorkflowLogBase):
    pass

class WorkflowLogUpdate(BaseModel):
    status: Optional[str] = None
    completed_at: Optional[datetime] = None
    logs: Optional[List[Any]] = None

class WorkflowLogResponse(WorkflowLogBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
