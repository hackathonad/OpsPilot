from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from app.models.base import Base


class CommunicationLog(Base):
    """
    Agent-level event log specific to the CustomerResponseAgent.
    Records key steps: email generated, sent, failed, etc.
    Complements the shared WorkflowLog for finer CRA visibility.
    """
    __tablename__ = "communication_logs"

    id = Column(Integer, primary_key=True, index=True)

    workflow_log_id = Column(
        Integer, ForeignKey("workflow_logs.id"), nullable=True, index=True
    )
    customer_response_id = Column(Integer, nullable=True)   # soft FK to avoid circular deps

    # Event name e.g. CUSTOMER_RESPONSE_STARTED / EMAIL_GENERATED / EMAIL_SENT / EMAIL_FAILED
    event = Column(String, nullable=False, index=True)
    message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)
