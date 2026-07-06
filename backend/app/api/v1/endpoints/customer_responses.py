"""
Customer Responses API Endpoints
=================================
Provides CRUD and listing endpoints for the Customer Communications dashboard.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.database.session import get_db
from app.models.customer_response import CustomerResponse
from app.models.email_history import EmailHistory
from app.models.communication_log import CommunicationLog
from app.core.logging import logger

router = APIRouter()


# ── Pydantic response schemas ─────────────────────────────────────────────────

class EmailHistoryOut(BaseModel):
    id: int
    customer_response_id: Optional[int] = None
    to_address: str
    from_address: str
    subject: str
    provider: str
    delivery_status: str
    response_time_ms: Optional[int] = None
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CustomerResponseOut(BaseModel):
    id: int
    workflow_log_id: Optional[int] = None
    customer_email: str
    customer_name: Optional[str] = None
    situation: str
    subject: str
    body: str
    product: Optional[str] = None
    quantity: Optional[int] = None
    available_quantity: Optional[int] = None
    expected_delivery: Optional[str] = None
    status: str
    sent_at: Optional[datetime] = None
    created_at: datetime
    email_history: List[EmailHistoryOut] = []

    class Config:
        from_attributes = True


class CommunicationLogOut(BaseModel):
    id: int
    workflow_log_id: Optional[int] = None
    customer_response_id: Optional[int] = None
    event: str
    message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CommunicationsStatsOut(BaseModel):
    total_responses: int
    sent_count: int
    failed_count: int
    pending_count: int
    avg_response_time_ms: float
    by_situation: Dict[str, int]
    by_provider: Dict[str, int]


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/", response_model=List[CustomerResponseOut])
async def list_customer_responses(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    situation: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List all generated customer responses, newest first."""
    query = db.query(CustomerResponse).order_by(desc(CustomerResponse.created_at))
    if situation:
        query = query.filter(CustomerResponse.situation == situation)
    if status:
        query = query.filter(CustomerResponse.status == status)
    responses = query.offset(skip).limit(limit).all()
    return responses


@router.get("/stats", response_model=CommunicationsStatsOut)
async def get_communications_stats(db: Session = Depends(get_db)):
    """Aggregate statistics for the Communications dashboard."""
    total = db.query(CustomerResponse).count()
    sent = db.query(CustomerResponse).filter(CustomerResponse.status == "sent").count()
    failed = db.query(CustomerResponse).filter(CustomerResponse.status == "failed").count()
    pending = db.query(CustomerResponse).filter(CustomerResponse.status == "pending").count()

    # Average response time from EmailHistory
    avg_rt_result = db.query(func.avg(EmailHistory.response_time_ms)).scalar()
    avg_rt = float(avg_rt_result) if avg_rt_result else 0.0

    # Group by situation
    situation_rows = (
        db.query(CustomerResponse.situation, func.count(CustomerResponse.id))
        .group_by(CustomerResponse.situation)
        .all()
    )
    by_situation = {row[0]: row[1] for row in situation_rows}

    # Group by provider
    provider_rows = (
        db.query(EmailHistory.provider, func.count(EmailHistory.id))
        .group_by(EmailHistory.provider)
        .all()
    )
    by_provider = {row[0]: row[1] for row in provider_rows}

    return CommunicationsStatsOut(
        total_responses=total,
        sent_count=sent,
        failed_count=failed,
        pending_count=pending,
        avg_response_time_ms=avg_rt,
        by_situation=by_situation,
        by_provider=by_provider,
    )


@router.get("/{response_id}", response_model=CustomerResponseOut)
async def get_customer_response(response_id: int, db: Session = Depends(get_db)):
    """Get a single customer response with its email history."""
    record = db.query(CustomerResponse).filter(CustomerResponse.id == response_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer response ID {response_id} not found.",
        )
    return record


@router.get("/{response_id}/history", response_model=List[EmailHistoryOut])
async def get_email_history_for_response(
    response_id: int,
    db: Session = Depends(get_db),
):
    """Get all email send attempts for a specific customer response."""
    records = (
        db.query(EmailHistory)
        .filter(EmailHistory.customer_response_id == response_id)
        .order_by(EmailHistory.created_at.asc())
        .all()
    )
    return records


@router.get("/logs/workflow/{workflow_log_id}", response_model=List[CommunicationLogOut])
async def get_communication_logs_for_workflow(
    workflow_log_id: int,
    db: Session = Depends(get_db),
):
    """Get all communication agent event logs for a workflow run."""
    logs = (
        db.query(CommunicationLog)
        .filter(CommunicationLog.workflow_log_id == workflow_log_id)
        .order_by(CommunicationLog.created_at.asc())
        .all()
    )
    return logs


@router.get("/history/all", response_model=List[EmailHistoryOut])
async def list_all_email_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    provider: Optional[str] = Query(None),
    delivery_status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Full email history audit log."""
    query = db.query(EmailHistory).order_by(desc(EmailHistory.created_at))
    if provider:
        query = query.filter(EmailHistory.provider == provider)
    if delivery_status:
        query = query.filter(EmailHistory.delivery_status == delivery_status)
    return query.offset(skip).limit(limit).all()
