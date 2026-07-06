from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.analytics_log import AnalyticsLogCreate, AnalyticsLogUpdate, AnalyticsLogResponse
from app.services.analytics_log import analytics_log_service

router = APIRouter()

@router.get("/", response_model=List[AnalyticsLogResponse])
async def list_analytics_logs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieve logged analytics metrics.
    """
    return analytics_log_service.get_list(db, skip=skip, limit=limit)

@router.get("/{id}", response_model=AnalyticsLogResponse)
async def get_analytics_log(id: int, db: Session = Depends(get_db)):
    """
    Get a single logged metric record.
    """
    return analytics_log_service.get_by_id(db, id=id)

@router.post("/", response_model=AnalyticsLogResponse, status_code=status.HTTP_201_CREATED)
async def create_analytics_log(payload: AnalyticsLogCreate, db: Session = Depends(get_db)):
    """
    Log a new operational metric.
    """
    return analytics_log_service.create_item(db, obj_in=payload)

@router.put("/{id}", response_model=AnalyticsLogResponse)
async def update_analytics_log(id: int, payload: AnalyticsLogUpdate, db: Session = Depends(get_db)):
    """
    Update a logged metric (rarely used in logs, but provided for completeness).
    """
    return analytics_log_service.update_item(db, id=id, obj_in=payload)

@router.delete("/{id}", response_model=AnalyticsLogResponse)
async def delete_analytics_log(id: int, db: Session = Depends(get_db)):
    """
    Delete an analytics log entry.
    """
    return analytics_log_service.delete_item(db, id=id)
