from typing import List, Optional
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.models.dealer import Dealer
from app.schemas.dealer import DealerCreate, DealerUpdate
from app.repositories.base import BaseRepository


class DealerRepository(BaseRepository[Dealer, DealerCreate, DealerUpdate]):

    def get_by_dealer_code(self, db: Session, *, dealer_code: str) -> Optional[Dealer]:
        return db.query(self.model).filter(self.model.dealer_code == dealer_code).first()

    def get_with_inventory(self, db: Session, *, id: int) -> Optional[Dealer]:
        return (
            db.query(self.model)
            .options(joinedload(self.model.inventory_items))
            .filter(self.model.id == id)
            .first()
        )

    def get_all_with_inventory(self, db: Session) -> List[Dealer]:
        return (
            db.query(self.model)
            .options(joinedload(self.model.inventory_items))
            .all()
        )

    def get_stats(self, db: Session) -> dict:
        total = db.query(func.count(self.model.id)).scalar() or 0
        active = db.query(func.count(self.model.id)).filter(self.model.status == "active").scalar() or 0
        avg_reliability = db.query(func.avg(self.model.reliability_score)).scalar()
        avg_lead_time = db.query(func.avg(self.model.avg_lead_time_days)).scalar()
        return {
            "total_dealers": total,
            "active_dealers": active,
            "avg_reliability_score": round(float(avg_reliability or 0), 2),
            "avg_lead_time_days": round(float(avg_lead_time or 0), 1),
        }


dealer_repository = DealerRepository(Dealer)
