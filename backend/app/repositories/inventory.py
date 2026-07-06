from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func

from app.models.inventory import Inventory
from app.models.dealer import Dealer
from app.schemas.inventory import InventoryCreate, InventoryUpdate
from app.repositories.base import BaseRepository


class InventoryRepository(BaseRepository[Inventory, InventoryCreate, InventoryUpdate]):

    def get_by_sku(self, db: Session, *, sku: str) -> Optional[Inventory]:
        return db.query(self.model).filter(self.model.sku == sku).first()

    def get_by_product_id(self, db: Session, *, product_id: str) -> Optional[Inventory]:
        return db.query(self.model).filter(self.model.product_id == product_id).first()

    def get_with_dealer(self, db: Session, *, id: int) -> Optional[Inventory]:
        return (
            db.query(self.model)
            .options(joinedload(self.model.dealer))
            .filter(self.model.id == id)
            .first()
        )

    def get_paginated(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 20,
        search: Optional[str] = None,
        category: Optional[str] = None,
        dealer_id: Optional[int] = None,
        status: Optional[str] = None,
        needs_reorder: Optional[bool] = None,
        sort_by: str = "product_name",
        sort_order: str = "asc",
    ) -> Tuple[List[Inventory], int]:
        query = db.query(self.model).options(joinedload(self.model.dealer))

        # Search by name, sku, product_id
        if search:
            term = f"%{search}%"
            query = query.filter(
                or_(
                    self.model.product_name.ilike(term),
                    self.model.sku.ilike(term),
                    self.model.product_id.ilike(term),
                    self.model.category.ilike(term),
                )
            )

        if category:
            query = query.filter(self.model.category == category)

        if dealer_id:
            query = query.filter(self.model.primary_dealer_id == dealer_id)

        if status:
            query = query.filter(self.model.status == status)

        if needs_reorder is not None:
            query = query.filter(self.model.needs_reorder == needs_reorder)

        total = query.count()

        # Sorting
        sort_col = getattr(self.model, sort_by, self.model.product_name)
        if sort_order == "desc":
            sort_col = sort_col.desc()
        else:
            sort_col = sort_col.asc()

        items = query.order_by(sort_col).offset(skip).limit(limit).all()
        return items, total

    def get_distinct_categories(self, db: Session) -> List[str]:
        rows = db.query(self.model.category).distinct().all()
        return [r[0] for r in rows if r[0]]

    def get_stats(self, db: Session) -> dict:
        total = db.query(func.count(self.model.id)).scalar()
        healthy = db.query(func.count(self.model.id)).filter(self.model.status == "healthy").scalar()
        low = db.query(func.count(self.model.id)).filter(self.model.status == "low_stock").scalar()
        critical = db.query(func.count(self.model.id)).filter(self.model.status == "critical").scalar()
        out = db.query(func.count(self.model.id)).filter(self.model.status == "out_of_stock").scalar()
        needs_reorder = db.query(func.count(self.model.id)).filter(self.model.needs_reorder == True).scalar()
        total_value = db.query(func.sum(self.model.available_stock * self.model.unit_price)).scalar() or 0.0
        week_ago = datetime.utcnow() - timedelta(days=7)
        recently_restocked = (
            db.query(func.count(self.model.id))
            .filter(self.model.last_restocked_date >= week_ago.date())
            .scalar()
        )
        return {
            "total_products": total or 0,
            "healthy_count": healthy or 0,
            "low_stock_count": low or 0,
            "critical_count": critical or 0,
            "out_of_stock_count": out or 0,
            "needs_reorder_count": needs_reorder or 0,
            "total_inventory_value": round(float(total_value), 2),
            "recently_restocked": recently_restocked or 0,
        }


inventory_repository = InventoryRepository(Inventory)
