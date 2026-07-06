from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.models.base import Base

class SupplierReply(Base):
    __tablename__ = "supplier_replies"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("dealers.id"), nullable=False)
    email_subject = Column(String, nullable=True)
    email_body = Column(Text, nullable=True)
    received_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="unread")  # unread, read, processed
    po_number = Column(String, nullable=True, index=True)
    estimated_delivery = Column(DateTime, nullable=True)
    tracking_number = Column(String, nullable=True)
    invoice_number = Column(String, nullable=True)
    delivery_status = Column(String, nullable=True, index=True)
    parsed_data = Column(JSON, nullable=True)
    # Relationships
    supplier = relationship("Dealer", back_populates="replies")
