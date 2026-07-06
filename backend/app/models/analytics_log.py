from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime
from app.models.base import Base

class AnalyticsLog(Base):
    __tablename__ = "analytics_logs"

    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String, index=True, nullable=False)
    metric_value = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    category = Column(String, default="general", index=True)  # system, business, model
