from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class AnalyticsLogBase(BaseModel):
    metric_name: str
    metric_value: float
    category: Optional[str] = "general"

class AnalyticsLogCreate(AnalyticsLogBase):
    pass

class AnalyticsLogUpdate(BaseModel):
    metric_name: Optional[str] = None
    metric_value: Optional[float] = None
    category: Optional[str] = None

class AnalyticsLogResponse(AnalyticsLogBase):
    id: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
