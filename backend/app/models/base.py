# Import Base from database session to ensure metadata registry is shared
from app.database.session import Base

# This file will act as the single source of truth for SQLAlchemy base class
__all__ = ["Base"]
