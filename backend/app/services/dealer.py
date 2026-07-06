from typing import List
from sqlalchemy.orm import Session

from app.models.dealer import Dealer
from app.schemas.dealer import DealerCreate, DealerUpdate, DealerStats
from app.repositories.dealer import dealer_repository
from app.services.base import BaseService
from app.core.exceptions import NotFoundException


class DealerService(BaseService[Dealer, DealerCreate, DealerUpdate]):

    def get_with_inventory(self, db: Session, *, id: int) -> Dealer:
        dealer = dealer_repository.get_with_inventory(db, id=id)
        if not dealer:
            raise NotFoundException(f"Dealer with ID {id} not found")
        return dealer

    def get_all_with_inventory(self, db: Session) -> List[Dealer]:
        return dealer_repository.get_all_with_inventory(db)

    def get_stats(self, db: Session) -> DealerStats:
        raw = dealer_repository.get_stats(db)
        return DealerStats(**raw)


dealer_service = DealerService(dealer_repository)
