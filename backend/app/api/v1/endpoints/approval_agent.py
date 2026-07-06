"""
Approval Agent API Endpoints
=============================
Exposes the Approval Agent for direct triggering, dashboard data,
and manual approve / reject actions.

Routes
------
GET  /approval-agent/pending            — POs awaiting manual review
GET  /approval-agent/history            — full approval history
GET  /approval-agent/dashboard          — aggregated counts for the UI
POST /approval-agent/run                — trigger agent on a specific PO
POST /approval-agent/approve            — manually approve a PO (force_decision)
POST /approval-agent/reject             — manually reject a PO (force_decision)
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.approval.agent import approval_agent
from app.agents.approval.schemas import (
    DECISION_APPROVED,
    DECISION_REJECTED,
    DECISION_PENDING_MANUAL,
)
from app.agents.approval.workflow_service import ApprovalWorkflowService
from app.database.session import get_db
from app.models.agent_execution import AgentExecution
from app.models.approval import Approval
from app.core.logging import logger

router = APIRouter()


# ── Request / Response Schemas ────────────────────────────────────────────────

class ApprovalAgentRunRequest(BaseModel):
    po_number: str = Field(..., description="Purchase Order number to evaluate")
    workflow_log_id: Optional[int] = Field(
        None, description="Workflow log ID for event correlation"
    )
    approved_by_user_id: int = Field(
        default=1, description="User ID performing the evaluation"
    )


class ManualApprovalRequest(BaseModel):
    po_number: str = Field(..., description="Purchase Order number")
    comments: Optional[str] = Field(None, description="Approval / rejection comments")
    approved_by_user_id: int = Field(
        default=1, description="User ID performing the manual action"
    )
    workflow_log_id: Optional[int] = Field(None, description="Workflow log ID")


class ApprovalRunResponse(BaseModel):
    execution_id: Optional[int] = None
    agent_name: str
    success: bool
    po_number: Optional[str] = None
    decision: Optional[str] = None
    reason: Optional[str] = None
    auto_approved: bool = False
    requires_manual_review: bool = False
    po_status: Optional[str] = None
    supplier_name: Optional[str] = None
    estimated_cost: float = 0.0
    next_agent: Optional[str] = None
    error: Optional[str] = None


class ApprovalRecordResponse(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    status: str
    requested_by: int
    approved_by: Optional[int] = None
    comments: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DashboardResponse(BaseModel):
    pending: int
    approved: int
    rejected: int
    waiting_manual_review: int
    total: int


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/run",
    response_model=ApprovalRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Trigger the Approval Agent for a specific PO",
)
async def run_approval_agent(
    payload: ApprovalAgentRunRequest,
    db: Session = Depends(get_db),
):
    """
    Execute the Approval Agent on a Purchase Order.
    The agent validates the PO and applies configurable business rules to
    decide APPROVED / REJECTED / PENDING_MANUAL_REVIEW automatically.
    """
    try:
        output = await approval_agent.execute(
            input_data={
                "po_number": payload.po_number,
                "workflow_log_id": payload.workflow_log_id,
                "approved_by_user_id": payload.approved_by_user_id,
            },
            db=db,
        )
    except Exception as exc:
        logger.error(f"[ApprovalAgentEndpoint] Agent execution failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": str(exc)},
        )

    last_exec = (
        db.query(AgentExecution)
        .filter(AgentExecution.agent_type == "approval")
        .order_by(AgentExecution.created_at.desc())
        .first()
    )

    data = output.data or {}
    return ApprovalRunResponse(
        execution_id=last_exec.id if last_exec else None,
        agent_name=approval_agent.metadata.name,
        success=output.success,
        po_number=data.get("po_number"),
        decision=data.get("decision"),
        reason=data.get("reason"),
        auto_approved=bool(data.get("auto_approved", False)),
        requires_manual_review=bool(data.get("requires_manual_review", False)),
        po_status=data.get("po_status"),
        supplier_name=data.get("supplier_name"),
        estimated_cost=float(data.get("estimated_cost", 0.0)),
        next_agent=output.next_agent,
        error=output.error,
    )


@router.post(
    "/approve",
    response_model=ApprovalRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Manually approve a Purchase Order",
)
async def manually_approve(
    payload: ManualApprovalRequest,
    db: Session = Depends(get_db),
):
    """
    Force-approve a Purchase Order via the Approval Agent.
    This bypasses the automatic decision engine and marks the PO as approved.
    """
    try:
        output = await approval_agent.execute(
            input_data={
                "po_number": payload.po_number,
                "force_decision": DECISION_APPROVED,
                "comments": payload.comments,
                "approved_by_user_id": payload.approved_by_user_id,
                "workflow_log_id": payload.workflow_log_id,
            },
            db=db,
        )
    except Exception as exc:
        logger.error(f"[ApprovalAgentEndpoint] Manual approve failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": str(exc)},
        )

    data = output.data or {}
    return ApprovalRunResponse(
        agent_name=approval_agent.metadata.name,
        success=output.success,
        po_number=data.get("po_number"),
        decision=data.get("decision"),
        reason=data.get("reason"),
        auto_approved=bool(data.get("auto_approved", False)),
        requires_manual_review=False,
        po_status=data.get("po_status"),
        supplier_name=data.get("supplier_name"),
        estimated_cost=float(data.get("estimated_cost", 0.0)),
        next_agent=output.next_agent,
        error=output.error,
    )


@router.post(
    "/reject",
    response_model=ApprovalRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Manually reject a Purchase Order",
)
async def manually_reject(
    payload: ManualApprovalRequest,
    db: Session = Depends(get_db),
):
    """
    Force-reject a Purchase Order via the Approval Agent.
    This bypasses the automatic decision engine and marks the PO as rejected.
    """
    try:
        output = await approval_agent.execute(
            input_data={
                "po_number": payload.po_number,
                "force_decision": DECISION_REJECTED,
                "comments": payload.comments,
                "approved_by_user_id": payload.approved_by_user_id,
                "workflow_log_id": payload.workflow_log_id,
            },
            db=db,
        )
    except Exception as exc:
        logger.error(f"[ApprovalAgentEndpoint] Manual reject failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": str(exc)},
        )

    data = output.data or {}
    return ApprovalRunResponse(
        agent_name=approval_agent.metadata.name,
        success=output.success,
        po_number=data.get("po_number"),
        decision=data.get("decision"),
        reason=data.get("reason"),
        auto_approved=False,
        requires_manual_review=False,
        po_status=data.get("po_status"),
        supplier_name=data.get("supplier_name"),
        estimated_cost=float(data.get("estimated_cost", 0.0)),
        next_agent=output.next_agent,
        error=output.error,
    )


@router.get(
    "/pending",
    response_model=List[ApprovalRecordResponse],
    summary="List Purchase Orders awaiting manual approval",
)
async def get_pending_approvals(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Returns all Approval records currently in 'pending' status."""
    records = ApprovalWorkflowService.get_pending(db, limit=limit)
    return records


@router.get(
    "/history",
    response_model=List[ApprovalRecordResponse],
    summary="Full approval history",
)
async def get_approval_history(
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Returns all Approval records ordered by creation date (newest first)."""
    records = ApprovalWorkflowService.get_history(db, limit=limit)
    return records


@router.get(
    "/dashboard",
    response_model=DashboardResponse,
    summary="Approval dashboard aggregated counts",
)
async def approval_dashboard(db: Session = Depends(get_db)):
    """
    Returns counts for:
    - Pending approvals
    - Approved orders
    - Rejected orders
    - Orders waiting manual review
    """
    counts = ApprovalWorkflowService.dashboard_counts(db)
    return DashboardResponse(**counts)
