from typing import Any, Generic, List, Optional, TypeVar
from sqlalchemy.orm import Session
from app.repositories.base import BaseRepository
from app.core.exceptions import NotFoundException

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")

class BaseService(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, repository: BaseRepository[ModelType, CreateSchemaType, UpdateSchemaType]):
        self.repository = repository

    def get_by_id(self, db: Session, id: Any) -> ModelType:
        item = self.repository.get(db, id)
        if not item:
            raise NotFoundException(f"Resource with ID {id} not found")
        return item

    def get_list(self, db: Session, *, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return self.repository.get_multi(db, skip=skip, limit=limit)

    def create_item(self, db: Session, *, obj_in: CreateSchemaType) -> ModelType:
        # TODO: Add business validation logic placeholder
        return self.repository.create(db, obj_in=obj_in)

    def update_item(self, db: Session, *, id: Any, obj_in: UpdateSchemaType) -> ModelType:
        db_obj = self.get_by_id(db, id)
        # TODO: Add update validation logic placeholder
        return self.repository.update(db, db_obj=db_obj, obj_in=obj_in)

    def delete_item(self, db: Session, *, id: Any) -> ModelType:
        db_obj = self.get_by_id(db, id)
        return self.repository.remove(db, id=id)
