from typing import List
from sqlalchemy.orm import Session

from app.models.inventory_history import InventoryHistory
from app.schemas.inventory_history import InventoryHistoryCreate
from app.repositories.base import BaseRepository


class InventoryHistoryRepository(BaseRepository[InventoryHistory, InventoryHistoryCreate, InventoryHistoryCreate]):

    def get_by_inventory_id(
        self, db: Session, *, inventory_id: int, limit: int = 50
    ) -> List[InventoryHistory]:
        return (
            db.query(self.model)
            .filter(self.model.inventory_id == inventory_id)
            .order_by(self.model.created_at.desc())
            .limit(limit)
            .all()
        )


inventory_history_repository = InventoryHistoryRepository(InventoryHistory)
