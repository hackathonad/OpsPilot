from __future__ import annotations

from typing import List

from app.agents.analytics.schemas import KPIResult, InventoryTrendReport, SupplierPerformanceReport


def _dedupe(items: List[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def generate_recommendations(
    kpis: KPIResult,
    trends: InventoryTrendReport,
    supplier_performance: SupplierPerformanceReport,
) -> List[str]:
    recommendations: List[str] = []

    if trends.replenishment_candidates:
        top_candidates = ", ".join(item.product_name for item in trends.replenishment_candidates[:3])
        recommendations.append(
            f"Reorder inventory for {len(trends.replenishment_candidates)} product(s) now: {top_candidates}."
        )

    if trends.fast_moving_inventory and any(
        item.available_stock <= item.reorder_threshold for item in trends.fast_moving_inventory
    ):
        recommendations.append(
            "Increase safety stock for fast-moving items to prevent stockouts during demand spikes."
        )

    if supplier_performance.lowest_performers:
        worst_supplier = supplier_performance.lowest_performers[0]
        if worst_supplier.delay_percentage >= 20 or worst_supplier.performance_score < 55:
            recommendations.append(
                f"Replace or renegotiate with unreliable supplier {worst_supplier.supplier_name}; delay rate is {worst_supplier.delay_percentage:.1f}% and performance score is {worst_supplier.performance_score:.1f}."
            )

    if kpis.manual_approval_rate >= 35:
        recommendations.append(
            f"Increase approval threshold or streamline review steps because manual approvals account for {kpis.manual_approval_rate:.1f}% of approval executions."
        )

    if kpis.workflow_success_percentage < 95 or kpis.average_execution_time_ms > 1500:
        recommendations.append(
            "Optimize workflow bottlenecks by reviewing the slowest execution steps and failure points across completed workflows."
        )

    if trends.customer_pressure_signals.get("out_of_stock", 0) > 0:
        recommendations.append(
            "Prioritize the products driving out-of-stock customer responses to reduce support friction and lost sales."
        )

    if not recommendations:
        recommendations.append(
            "Operational signals are stable. Maintain current controls and continue monitoring workflows, inventory, and supplier performance daily."
        )

    return _dedupe(recommendations)[:5]
