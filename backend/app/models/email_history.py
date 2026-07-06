from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base


class EmailHistory(Base):
    """
    Audit log of every email send attempt made by the CommunicationService.
    Tracks delivery status and provider details so we can diagnose failures.
    """
    __tablename__ = "email_history"

    id = Column(Integer, primary_key=True, index=True)

    # Link to the parent generated response
    customer_response_id = Column(
        Integer, ForeignKey("customer_responses.id"), nullable=True, index=True
    )

    # Addressing
    to_address = Column(String, nullable=False)
    from_address = Column(String, nullable=False, default="noreply@opspilot.ai")
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)

    # Send attempt metadata
    provider = Column(String, nullable=False, default="mock")   # mock / resend / smtp / gmail
    delivery_status = Column(String, nullable=False, default="simulated")
    # delivered / bounced / failed / simulated
    response_time_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    customer_response = relationship("CustomerResponse", back_populates="email_history")
