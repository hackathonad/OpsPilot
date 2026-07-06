from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from app.models.base import Base


class ResponseTemplate(Base):
    """
    Reusable email templates stored in the database.
    Each situation maps to exactly one active template.
    Templates use {placeholder} syntax for variable interpolation.
    """
    __tablename__ = "response_templates"

    id = Column(Integer, primary_key=True, index=True)

    # Situation key — unique identifier for template lookup
    # e.g. reservation_confirmed, low_stock, out_of_stock, restocking,
    #       purchase_confirmed, supplier_delay, refund_confirmation, order_update
    situation = Column(String, nullable=False, unique=True, index=True)

    # Human-readable name
    name = Column(String, nullable=False)

    # Template strings with {placeholder} tokens
    subject_template = Column(String, nullable=False)
    body_template = Column(Text, nullable=False)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
