from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.models.base import Base

class WorkflowLog(Base):
    __tablename__ = "workflow_logs"

    id = Column(Integer, primary_key=True, index=True)
    workflow_name = Column(String, index=True, nullable=False)
    status = Column(String, default="running")  # running, completed, failed
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    trigger_type = Column(String, default="email")  # email, manual, scheduler, webhook
    customer_email_id = Column(Integer, ForeignKey("customer_emails.id"), nullable=True)
    logs = Column(JSON, nullable=True)  # List of log messages

    # Relationships
    customer_email = relationship("CustomerEmail", back_populates="workflow_logs")
    agent_executions = relationship("AgentExecution", back_populates="workflow_log", cascade="all, delete-orphan")
