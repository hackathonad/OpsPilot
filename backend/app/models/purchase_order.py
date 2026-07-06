from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base

class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    status = Column(String, default="draft")  # draft, sent, confirmed, delivered, cancelled
    total_amount = Column(Float, default=0.0)
    expected_delivery = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # New Columns for Procurement
    po_number = Column(String, unique=True, index=True, nullable=True)
    supplier_id = Column(Integer, ForeignKey("dealers.id"), nullable=True)
    priority = Column(String, default="medium")  # low, medium, high, urgent
    drafted_email = Column(String, nullable=True)

    # Relationships
    items = relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")
    supplier = relationship("Dealer")


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"

    id = Column(Integer, primary_key=True, index=True)
    purchase_order_id = Column(Integer, ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False)
    inventory_id = Column(Integer, ForeignKey("inventory.id"), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, default=0.0)
    total_price = Column(Float, default=0.0)

    # Relationships
    purchase_order = relationship("PurchaseOrder", back_populates="items")
    inventory = relationship("Inventory", back_populates="purchase_order_items")
