from typing import List, Optional
from pydantic import BaseModel, Field


class InventoryAgentInput(BaseModel):
    """
    Input schema for the Inventory Intelligence Agent.
    Accepts both singular fields and plural lists from Customer Intelligence Agent.
    """
    product: Optional[str] = Field(None, description="Product SKU or name to verify")
    requested_quantity: Optional[int] = Field(None, description="Quantity requested")
    
    # Plural versions (from Customer Intelligence Agent)
    products: Optional[List[str]] = Field(None, description="List of product SKUs or names")
    quantities: Optional[List[int]] = Field(None, description="Matching list of quantities")
    
    workflow_log_id: Optional[int] = Field(None, description="Associated workflow log ID")
    customer_name: Optional[str] = None
    email: Optional[str] = None


class InventoryAgentOutput(BaseModel):
    """
    Output schema for the Inventory Intelligence Agent.
    """
    product: str = Field(..., description="Matched product SKU or name")
    requested_quantity: int = Field(..., description="Requested quantity")
    available_quantity: int = Field(..., description="Available quantity of stock")
    reserved_quantity: int = Field(..., description="Quantity successfully reserved")
    status: str = Field(..., description="AVAILABLE | LOW_STOCK | OUT_OF_STOCK")
    requires_procurement: bool = Field(..., description="True if stock is low or out")
    recommended_next_agent: Optional[str] = Field(None, description="Procurement Agent or Supervisor Agent")
