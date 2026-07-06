from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.models.base import Base


class InventoryTransaction(Base):
    """
    Records individual stock movement events (in/out/adjust).
    Provides audit trail for every quantity change.
    Future: linked to Purchase Orders and AI agent executions.
    """
    __tablename__ = "inventory_transactions"

    id = Column(Integer, primary_key=True, index=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True)
    transaction_type = Column(String, nullable=False)   # in, out, adjust, reserve, release
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=True)
    reference_id = Column(String, nullable=True)        # PO id, workflow id, agent execution id
    reference_type = Column(String, nullable=True)      # purchase_order, workflow, manual, agent
    performed_by = Column(String, nullable=True)        # user email / "system" / "agent_name"
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    inventory = relationship("Inventory", back_populates="transactions")
