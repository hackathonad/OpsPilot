from datetime import datetime, timedelta
from typing import Optional

from app.models.dealer import Dealer
from app.models.purchase_order import PurchaseOrder


class DeliveryEstimator:
    @staticmethod
    def expected_delivery_date(po: PurchaseOrder, supplier: Optional[Dealer] = None) -> datetime:
        if po.expected_delivery:
            return po.expected_delivery
        lead_days = supplier.avg_lead_time_days if supplier and supplier.avg_lead_time_days else 7
        base = po.created_at or datetime.utcnow()
        return base + timedelta(days=lead_days)

    @staticmethod
    def format_date(value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None
