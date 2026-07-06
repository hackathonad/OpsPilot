from typing import Dict, Optional

from sqlalchemy.orm import Session

from app.models.dealer import Dealer
from app.models.purchase_order import PurchaseOrder


class AlternativeSupplierRecommender:
    @staticmethod
    def recommend(
        db: Session,
        po: PurchaseOrder,
        *,
        exclude_supplier_id: Optional[int] = None,
    ) -> Optional[Dict]:
        product_name = None
        if po.items and po.items[0].inventory:
            product_name = po.items[0].inventory.product_name

        query = db.query(Dealer).filter(Dealer.status == "active")
        if exclude_supplier_id:
            query = query.filter(Dealer.id != exclude_supplier_id)

        candidates = query.all()
        if product_name:
            needle = product_name.lower()
            matched = [
                dealer for dealer in candidates
                if needle in (dealer.products_supplied or "").lower()
            ]
            if matched:
                candidates = matched

        if not candidates:
            return None

        selected = sorted(
            candidates,
            key=lambda dealer: (
                -(dealer.reliability_score or 0),
                dealer.avg_lead_time_days or 999,
                dealer.name,
            ),
        )[0]

        return {
            "supplier_id": selected.id,
            "supplier_name": selected.name,
            "supplier_email": selected.contact_email,
            "avg_lead_time_days": selected.avg_lead_time_days,
            "reliability_score": selected.reliability_score,
            "reason": "Best active alternative ranked by reliability and lead time.",
        }
