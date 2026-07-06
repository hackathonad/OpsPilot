"""
Pydantic schemas for the CustomerResponseAgent.
"""
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


# ── Situation constants ───────────────────────────────────────────────────────

SITUATION_RESERVATION_CONFIRMED = "reservation_confirmed"
SITUATION_LOW_STOCK = "low_stock"
SITUATION_OUT_OF_STOCK = "out_of_stock"
SITUATION_RESTOCKING = "restocking"
SITUATION_PURCHASE_CONFIRMED = "purchase_confirmed"
SITUATION_SUPPLIER_DELAY = "supplier_delay"
SITUATION_DELIVERY_CONFIRMED = "delivery_confirmed"
SITUATION_REFUND_CONFIRMATION = "refund_confirmation"
SITUATION_ORDER_UPDATE = "order_update"
SITUATION_COMPLAINT_RECEIVED = "complaint_received"

ALL_SITUATIONS = [
    SITUATION_RESERVATION_CONFIRMED,
    SITUATION_LOW_STOCK,
    SITUATION_OUT_OF_STOCK,
    SITUATION_RESTOCKING,
    SITUATION_PURCHASE_CONFIRMED,
    SITUATION_SUPPLIER_DELAY,
    SITUATION_DELIVERY_CONFIRMED,
    SITUATION_REFUND_CONFIRMATION,
    SITUATION_ORDER_UPDATE,
    SITUATION_COMPLAINT_RECEIVED,
]


class CustomerResponseInput(BaseModel):
    """Input schema for the CustomerResponseAgent."""

    # Customer contact details
    customer_name: str = Field(default="Valued Customer")
    customer_email: str = Field(default="customer@example.com")

    # Product / order context
    product: Optional[str] = Field(default=None)
    quantity: Optional[int] = Field(default=None)
    available_quantity: Optional[int] = Field(default=None)
    expected_delivery: Optional[str] = Field(
        default=None,
        description="Human-readable delivery estimate, e.g. '3-5 business days'"
    )

    # Situation resolved deterministically by the workflow orchestrator
    situation: str = Field(
        default=SITUATION_ORDER_UPDATE,
        description="Situation key that drives template selection"
    )

    # Optional supplementary data from upstream agents
    inventory_data: Optional[Dict[str, Any]] = Field(default=None)
    procurement_data: Optional[Dict[str, Any]] = Field(default=None)

    # Workflow linkage
    workflow_log_id: Optional[int] = Field(default=None)


class CustomerResponseOutput(BaseModel):
    """Output schema returned in AgentOutput.data by the CustomerResponseAgent."""

    customer_response_id: int
    customer_email: str
    subject: str
    body: str
    situation: str
    status: str               # sent / failed / pending
    delivery_status: str      # simulated / delivered / failed
    provider: str             # mock / resend / smtp / gmail
    response_time_ms: int
