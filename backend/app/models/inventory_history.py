from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.models.base import Base


class InventoryHistory(Base):
    """
    Tracks every stock-level change for an inventory item over time.
    Powers timeline views and future AI agent analysis.
    """
    __tablename__ = "inventory_history"

    id = Column(Integer, primary_key=True, index=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True)
    change_type = Column(String, nullable=False)     # restock, reservation, adjustment, release
    old_quantity = Column(Integer, nullable=False)
    new_quantity = Column(Integer, nullable=False)
    quantity_delta = Column(Integer, nullable=False)  # positive = stock added, negative = removed
    changed_by = Column(String, nullable=True)        # user email / "system" / "agent"
    notes = Column(Text, nullable=True)
    reference_id = Column(String, nullable=True)      # e.g. PO number, workflow id
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    inventory = relationship("Inventory", back_populates="history")
