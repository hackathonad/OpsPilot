from __future__ import annotations

from typing import List

from app.agents.analytics.schemas import KPIResult, InventoryTrendReport, SupplierPerformanceReport


def _clamp_score(value: float) -> float:
    return round(max(0.0, min(100.0, value)), 1)


def build_report(
    kpis: KPIResult,
    trends: InventoryTrendReport,
    supplier_performance: SupplierPerformanceReport,
    recommendations: List[str],
) -> dict:
    low_stock_count = len(trends.low_stock_products)
    replenishment_count = len(trends.replenishment_candidates)
    fast_moving_count = len(trends.fast_moving_inventory)
    slow_moving_count = len(trends.slow_moving_inventory)
    customer_out_of_stock = trends.customer_pressure_signals.get("out_of_stock", 0)
    customer_low_stock = trends.customer_pressure_signals.get("low_stock", 0)

    low_stock_ratio = (low_stock_count / max(1, len(trends.low_stock_products) + len(trends.replenishment_candidates)))
    supplier_delay_penalty = supplier_performance.average_delay_percentage * 0.32
    manual_approval_penalty = kpis.manual_approval_rate * 0.18
    workflow_penalty = (100.0 - kpis.workflow_success_percentage) * 0.45
    execution_penalty = max(0.0, kpis.average_execution_time_ms - 1000.0) / 1000.0 * 2.0

    health_score = _clamp_score(
        100.0
        - workflow_penalty
        - (low_stock_ratio * 18.0)
        - supplier_delay_penalty
        - manual_approval_penalty
        - execution_penalty
    )

    top_supplier = supplier_performance.top_performers[0] if supplier_performance.top_performers else None
    weakest_supplier = supplier_performance.lowest_performers[0] if supplier_performance.lowest_performers else None

    executive_summary = (
        f"OpsPilot completed {kpis.successful_workflows} of {kpis.total_workflows} workflows successfully over the selected window. "
        f"Workflow success stands at {kpis.workflow_success_percentage:.1f}% with an average execution time of {kpis.average_execution_time_ms:.1f} ms. "
        f"Inventory pressure is visible across {low_stock_count} low-stock products and {replenishment_count} replenishment candidates, while customer demand signals show {customer_low_stock + customer_out_of_stock} stock-related responses. "
        f"Supplier reliability averages {supplier_performance.average_reliability_score:.1f}/5.0 and delay rate averages {supplier_performance.average_delay_percentage:.1f}%.")

    daily_operations_report = (
        f"Daily operations review: {kpis.total_executions} agent executions were recorded, averaging {kpis.average_tokens_used:.1f} tokens each. "
        f"Auto approvals account for {kpis.auto_approval_rate:.1f}% of approval executions, while manual reviews account for {kpis.manual_approval_rate:.1f}%. "
        f"Fast-moving inventory items: {fast_moving_count}; slow-moving inventory items: {slow_moving_count}."
    )

    supplier_report = (
        f"Supplier report: {supplier_performance.total_fulfilled_purchase_orders} fulfilled purchase orders were observed out of {supplier_performance.total_purchase_orders}. "
        f"Top supplier: {top_supplier.supplier_name if top_supplier else 'N/A'}; lowest performer: {weakest_supplier.supplier_name if weakest_supplier else 'N/A'}. "
        f"Average delivery time across fulfilled orders is {top_supplier.average_delivery_time_days if top_supplier else 0.0:.1f} days for the top performer baseline and overall delay pressure is {supplier_performance.average_delay_percentage:.1f}%."
    )

    inventory_report = (
        f"Inventory report: {low_stock_count} products are below their reorder threshold, and {replenishment_count} items are flagged for replenishment. "
        f"Fast-moving products should be protected with additional safety stock, while slow-moving items may be candidates for reduced holding costs."
    )

    return {
        "operational_health_score": health_score,
        "executive_summary": executive_summary,
        "daily_operations_report": daily_operations_report,
        "supplier_report": supplier_report,
        "inventory_report": inventory_report,
    }
