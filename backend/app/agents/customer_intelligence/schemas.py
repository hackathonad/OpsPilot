from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class EmailAnalysisInput(BaseModel):
    """Input accepted by the Customer Intelligence Agent."""

    # Option A: raw email content passed directly (for testing)
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    subject: Optional[str] = None
    body: str = Field(..., description="Full email body text")

    # Option B: reference to a stored CustomerEmail record
    email_id: Optional[int] = None


class ProductMention(BaseModel):
    """A product or SKU mentioned in the email."""
    product_name: str
    quantity: Optional[int] = None
    sku: Optional[str] = None


class EmailAnalysisOutput(BaseModel):
    """
    Structured analysis output produced by the Customer Intelligence Agent.
    This is the JSON payload passed to the next agent in the chain.
    """
    customer_name: str
    email: str
    subject: Optional[str] = None
    intent: str               # One of SUPPORTED_INTENTS
    priority: str             # low, medium, high, urgent
    products: List[str]       # Product names mentioned
    quantities: List[int]     # Matching quantities (same order as products)
    confidence: float         # 0.0 – 1.0 LLM self-assessed confidence
    summary: str              # 1-2 sentence summary for operations team
    next_agent: str           # Which agent should handle this next
    sentiment: Optional[str] = None    # positive, neutral, negative
    language: Optional[str] = "en"
    raw_llm_response: Optional[str] = None   # Stored for debugging only


SUPPORTED_INTENTS = [
    "Product Inquiry",
    "Bulk Purchase",
    "Stock Availability",
    "Order Status",
    "Refund Request",
    "Complaint",
    "Supplier Inquiry",
    "General Question",
]

PRIORITY_LEVELS = ["low", "medium", "high", "urgent"]
