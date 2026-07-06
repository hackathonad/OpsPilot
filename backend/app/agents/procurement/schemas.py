from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ProcurementAgentInput(BaseModel):
    """Input parameters for the Procurement Agent."""
    product: str = Field(..., description="Matched product name or SKU")
    requested_quantity: int = Field(..., description="Quantity requested to purchase")
    workflow_log_id: Optional[int] = Field(None, description="Workflow Log ID")
    customer_name: Optional[str] = None
    email: Optional[str] = None


class ProcurementAgentOutput(BaseModel):
    """Output parameters returned by the Procurement Agent."""
    po_number: str = Field(..., description="Generated Purchase Order Number")
    supplier_name: str = Field(..., description="Selected Supplier Name")
    supplier_email: str = Field(..., description="Supplier Contact Email")
    requested_quantity: int = Field(..., description="Quantity requested")
    estimated_cost: float = Field(..., description="Estimated cost of the PO")
    expected_delivery: datetime = Field(..., description="Expected delivery timestamp")
    priority: str = Field(..., description="PO priority level (low/medium/high/urgent)")
    status: str = Field(..., description="Draft / Pending Approval")
    drafted_email: str = Field(..., description="LLM-generated professional email draft")
