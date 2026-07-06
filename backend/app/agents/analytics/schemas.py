from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AnalyticsAgentInput(BaseModel):
    range_days: int = Field(30, ge=1, le=365, description="Rolling analysis window in days")
    limit: int = Field(10, ge=1, le=50, description="Maximum number of items per ranked list")
    supplier_limit: int = Field(
        5, ge=1, le=25, description="Maximum number of suppliers to surface in reports"
    )
    workflow_log_id: Optional[int] = Field(
        default=None, description="Optional workflow correlation identifier"
    )

    model_config = ConfigDict(extra="ignore")


class KPIResult(BaseModel):
    total_workflows: int
    successful_workflows: int
    failed_workflows: int
    average_execution_time_ms: float
    average_tokens_used: float
    auto_approval_rate: float
    manual_approval_rate: float
    workflow_success_percentage: float
    total_executions: int
    approval_executions: int


class InventoryTrendItem(BaseModel):
    inventory_id: int
    sku: str
    product_name: str
    category: Optional[str] = None
    available_stock: int
    reorder_threshold: int
    movement_volume: int
    order_frequency: int
    ordered_quantity: int
    recommended_reorder_qty: int
    trend_label: str


class InventoryTrendReport(BaseModel):
    low_stock_products: List[InventoryTrendItem] = Field(default_factory=list)
    fast_moving_inventory: List[InventoryTrendItem] = Field(default_factory=list)
    slow_moving_inventory: List[InventoryTrendItem] = Field(default_factory=list)
    frequently_ordered_products: List[InventoryTrendItem] = Field(default_factory=list)
    replenishment_candidates: List[InventoryTrendItem] = Field(default_factory=list)
    customer_pressure_signals: Dict[str, int] = Field(default_factory=dict)


class SupplierPerformanceItem(BaseModel):
    supplier_id: int
    supplier_name: str
    dealer_code: str
    reliability_score: float
    average_delivery_time_days: float
    delay_percentage: float
    fulfilled_purchase_orders: int
    total_purchase_orders: int
    supplier_reply_count: int
    performance_score: float
    performance_rank: int


class SupplierPerformanceReport(BaseModel):
    suppliers: List[SupplierPerformanceItem] = Field(default_factory=list)
    top_performers: List[SupplierPerformanceItem] = Field(default_factory=list)
    lowest_performers: List[SupplierPerformanceItem] = Field(default_factory=list)
    average_reliability_score: float = 0.0
    average_delay_percentage: float = 0.0
    total_fulfilled_purchase_orders: int = 0
    total_purchase_orders: int = 0


class AnalyticsReport(BaseModel):
    operational_health_score: float
    executive_summary: str
    daily_operations_report: str
    supplier_report: str
    inventory_report: str


class AnalyticsAgentOutput(BaseModel):
    operational_health_score: float
    executive_summary: str
    daily_operations_report: str
    supplier_report: str
    inventory_report: str
    kpis: KPIResult
    trends: InventoryTrendReport
    supplier_performance: SupplierPerformanceReport
    recommendations: List[str]
