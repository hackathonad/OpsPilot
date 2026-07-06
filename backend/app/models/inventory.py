from datetime import date, datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Date, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.models.base import Base


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(String, unique=True, index=True, nullable=False)   # e.g. "P001"
    product_name = Column(String, index=True, nullable=False)
    sku = Column(String, unique=True, index=True, nullable=False)
    category = Column(String, index=True, nullable=True)
    quantity_on_hand = Column(Integer, default=0)
    quantity_reserved = Column(Integer, default=0)
    available_stock = Column(Integer, default=0)          # quantity_on_hand - quantity_reserved
    reorder_threshold = Column(Integer, default=10)
    needs_reorder = Column(Boolean, default=False)
    unit = Column(String, default="pcs")
    unit_price = Column(Float, default=0.0)
    primary_dealer_id = Column(Integer, ForeignKey("dealers.id"), nullable=True)
    last_restocked_date = Column(Date, nullable=True)
    status = Column(String, default="in_stock")           # healthy, low_stock, critical, out_of_stock
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    dealer = relationship("Dealer", back_populates="inventory_items")
    purchase_order_items = relationship("PurchaseOrderItem", back_populates="inventory")
    history = relationship(
        "InventoryHistory", back_populates="inventory", cascade="all, delete-orphan",
        order_by="InventoryHistory.created_at.desc()"
    )
    transactions = relationship(
        "InventoryTransaction", back_populates="inventory", cascade="all, delete-orphan",
        order_by="InventoryTransaction.created_at.desc()"
    )
