from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base

class CustomerEmail(Base):
    __tablename__ = "customer_emails"

    id = Column(Integer, primary_key=True, index=True)
    sender = Column(String, index=True, nullable=False)
    recipient = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    body = Column(Text, nullable=True)
    received_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="unread")  # unread, read, processed, error
    priority = Column(String, default="medium")  # low, medium, high, urgent
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    workflow_logs = relationship("WorkflowLog", back_populates="customer_email", cascade="all, delete-orphan")
