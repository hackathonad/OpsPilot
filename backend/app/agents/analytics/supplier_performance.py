from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.agents.analytics.schemas import SupplierPerformanceItem, SupplierPerformanceReport
from app.models.dealer import Dealer
from app.models.purchase_order import PurchaseOrder
from app.models.supplier_reply import SupplierReply


def _is_delayed_purchase_order(po: PurchaseOrder, replies: list[SupplierReply], now: datetime) -> bool:
    if po.status not in {"delivered", "confirmed", "cancelled"} and po.expected_delivery and po.expected_delivery < now:
        return True

    for reply in replies:
        if reply.delivery_status in {"delayed", "late"}:
            return True
        if reply.parsed_data and reply.parsed_data.get("delay_detected") is True:
            return True
    return False


def calculate_supplier_performance(
    db: Optional[Session], range_days: int = 30, limit: int = 10
) -> SupplierPerformanceReport:
    if db is None:
        return SupplierPerformanceReport()

    cutoff = datetime.utcnow() - timedelta(days=range_days)
    now = datetime.utcnow()
    suppliers = db.query(Dealer).all()
    metrics: list[SupplierPerformanceItem] = []

    total_fulfilled_purchase_orders = 0
    total_purchase_orders = 0
    reliability_scores = []
    delay_percentages = []

    for supplier in suppliers:
        purchase_orders = (
            db.query(PurchaseOrder)
            .filter(PurchaseOrder.supplier_id == supplier.id)
            .filter(PurchaseOrder.created_at >= cutoff)
            .all()
        )
        total_pos = len(purchase_orders)
        fulfilled_pos = [po for po in purchase_orders if po.status in {"delivered", "confirmed"}]
        delayed_pos = 0
        delivery_times = []

        for po in purchase_orders:
            replies = db.query(SupplierReply).filter(SupplierReply.po_number == po.po_number).all()
            if _is_delayed_purchase_order(po, replies, now):
                delayed_pos += 1

            if po.status in {"delivered", "confirmed"} and po.created_at and po.expected_delivery:
                delivery_times.append(max(0.0, (po.expected_delivery - po.created_at).total_seconds() / 86400))

        average_delivery_time_days = (
            round(sum(delivery_times) / len(delivery_times), 2)
            if delivery_times
            else float(supplier.avg_lead_time_days or 0)
        )
        delay_percentage = round((delayed_pos / total_pos) * 100, 2) if total_pos else 0.0
        reliability_score = float(supplier.reliability_score or 0.0)
        performance_score = round(
            max(
                0.0,
                min(
                    100.0,
                    (reliability_score * 18.0)
                    + (100.0 - delay_percentage) * 0.35
                    + max(0.0, 12.0 - average_delivery_time_days) * 1.5,
                ),
            ),
            2,
        )

        item = SupplierPerformanceItem(
            supplier_id=supplier.id,
            supplier_name=supplier.name,
            dealer_code=supplier.dealer_code,
            reliability_score=round(reliability_score, 2),
            average_delivery_time_days=average_delivery_time_days,
            delay_percentage=delay_percentage,
            fulfilled_purchase_orders=len(fulfilled_pos),
            total_purchase_orders=total_pos,
            supplier_reply_count=len(
                [
                    reply
                    for po in purchase_orders
                    for reply in db.query(SupplierReply).filter(SupplierReply.po_number == po.po_number).all()
                ]
            ),
            performance_score=performance_score,
            performance_rank=0,
        )

        metrics.append(item)
        total_fulfilled_purchase_orders += len(fulfilled_pos)
        total_purchase_orders += total_pos
        reliability_scores.append(item.reliability_score)
        delay_percentages.append(item.delay_percentage)

    metrics.sort(key=lambda item: (-item.performance_score, item.delay_percentage, item.average_delivery_time_days, item.supplier_name))
    for index, item in enumerate(metrics, start=1):
        item.performance_rank = index

    top_performers = metrics[:limit]
    lowest_performers = list(reversed(metrics[-limit:])) if metrics else []
    lowest_performers.sort(key=lambda item: (item.performance_score, -item.delay_percentage, item.average_delivery_time_days, item.supplier_name))

    average_reliability_score = round(sum(reliability_scores) / len(reliability_scores), 2) if reliability_scores else 0.0
    average_delay_percentage = round(sum(delay_percentages) / len(delay_percentages), 2) if delay_percentages else 0.0

    return SupplierPerformanceReport(
        suppliers=metrics,
        top_performers=top_performers,
        lowest_performers=lowest_performers[:limit],
        average_reliability_score=average_reliability_score,
        average_delay_percentage=average_delay_percentage,
        total_fulfilled_purchase_orders=total_fulfilled_purchase_orders,
        total_purchase_orders=total_purchase_orders,
    )
