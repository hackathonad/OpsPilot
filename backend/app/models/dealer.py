from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base


class Dealer(Base):
    __tablename__ = "dealers"

    id = Column(Integer, primary_key=True, index=True)
    dealer_code = Column(String, unique=True, index=True, nullable=False)  # e.g. "D001"
    name = Column(String, index=True, nullable=False)
    contact_email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    city = Column(String, nullable=True)
    address = Column(String, nullable=True)
    products_supplied = Column(String, nullable=True)    # description string
    avg_lead_time_days = Column(Integer, default=7)
    payment_terms = Column(String, default="Net 30")
    reliability_score = Column(Float, default=5.0)
    status = Column(String, default="active")           # active, inactive, pending
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    inventory_items = relationship("Inventory", back_populates="dealer", cascade="all, delete-orphan")
    replies = relationship("SupplierReply", back_populates="supplier", cascade="all, delete-orphan")
