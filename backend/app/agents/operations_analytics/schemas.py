from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class AnalyticsAgentInput(BaseModel):
    range: Optional[str] = Field("30d", description="Analysis date range filter, e.g. 7d, 30d")
    limit: Optional[int] = Field(50, description="Max records to scan for sub-entities")

class WorkflowKPIs(BaseModel):
    total_workflows: int
    completed_workflows: int
    failed_workflows: int
    running_workflows: int
    completion_rate: float
    avg_completion_time_ms: float
    total_executions: int
    success_rate: float
    total_tokens_used: int

class SupplierScorecardItem(BaseModel):
    supplier_id: int
    supplier_name: str
    dealer_code: str
    contact_email: Optional[str] = None
    city: Optional[str] = None
    reliability_score: float
    avg_lead_time_days: int
    total_pos: int
    total_spend: float
    delayed_pos_count: int
    performance_rank: int

class InventoryInsightItem(BaseModel):
    sku: str
    product_name: str
    category: Optional[str] = None
    available_stock: int
    quantity_on_hand: int
    quantity_reserved: int
    reorder_threshold: int
    needs_reorder: bool
    predicted_shortage: bool
    recommended_reorder_qty: int

class AnalyticsAgentOutput(BaseModel):
    operational_health_score: float
    kpis: WorkflowKPIs
    supplier_scorecard: List[SupplierScorecardItem]
    inventory_insights: List[InventoryInsightItem]
    executive_summary: str
    recommendations: List[str]
