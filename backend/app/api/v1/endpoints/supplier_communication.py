"""
Supplier Communication API Endpoints
======================================
Provides REST access to the Supplier Communication Agent — triggering sends,
viewing status dashboards, and ingesting inbound supplier replies.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agents.supplier_communication.agent import supplier_communication_agent
from app.agents.supplier_communication.status_tracker import SupplierStatusTracker
from app.database.session import get_db
from app.models.agent_execution import AgentExecution
from app.models.purchase_order import PurchaseOrder
from app.models.supplier_reply import SupplierReply
from app.core.logging import logger

router = APIRouter()


# ── Request / Response Schemas ───────────────────────────────────────────────

class SupplierCommTriggerRequest(BaseModel):
    po_number: str = Field(..., description="Purchase Order number to process")
    approved: bool = Field(
        True,
        description=(
            "Whether the PO has been approved and the email should be sent. "
            "Pass False to record a waiting-for-approval state only."
        ),
    )
    workflow_log_id: Optional[int] = Field(
        None, description="Workflow log ID for event correlation"
    )


class SupplierReplyIngestRequest(BaseModel):
    supplier_id: int = Field(..., description="Dealer ID of the replying supplier")
    po_number: Optional[str] = Field(None, description="PO number this reply relates to")
    email_subject: Optional[str] = Field(None, description="Reply email subject")
    email_body: Optional[str] = Field(None, description="Reply email body text")
    estimated_delivery: Optional[datetime] = Field(
        None, description="Supplier's stated estimated delivery date"
    )
    tracking_number: Optional[str] = Field(None, description="Shipment tracking number")
    invoice_number: Optional[str] = Field(None, description="Invoice reference number")
    delivery_status: Optional[str] = Field(
        None,
        description="Parsed delivery status (confirmed, delayed, rejected, etc.)",
    )


class SupplierCommRunResponse(BaseModel):
    execution_id: Optional[int] = None
    agent_name: str
    success: bool
    po_number: Optional[str] = None
    supplier_email: Optional[str] = None
    email_sent: bool = False
    delivery_status: Optional[str] = None
    supplier_state: Optional[str] = None
    delay_detected: bool = False
    delay_days: int = 0
    alternative_supplier: Optional[Dict[str, Any]] = None
    tokens_used: int = 0
    error: Optional[str] = None


class SupplierReplyResponse(BaseModel):
    id: int
    supplier_id: int
    po_number: Optional[str] = None
    email_subject: Optional[str] = None
    status: str
    received_at: datetime
    estimated_delivery: Optional[datetime] = None
    tracking_number: Optional[str] = None
    invoice_number: Optional[str] = None
    delivery_status: Optional[str] = None

    class Config:
        from_attributes = True


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/trigger",
    response_model=SupplierCommRunResponse,
    status_code=status.HTTP_200_OK,
    summary="Trigger Supplier Communication Agent for a specific PO",
)
async def trigger_supplier_communication(
    payload: SupplierCommTriggerRequest,
    db: Session = Depends(get_db),
):
    """
    Execute the Supplier Communication Agent for a given Purchase Order.

    - **approved=True** → builds the LLM email and sends it via the configured adapter
    - **approved=False** → records a waiting-for-approval state, email is not sent
    """
    try:
        output = await supplier_communication_agent.execute(
            input_data={
                "po_number": payload.po_number,
                "approved": payload.approved,
                "workflow_log_id": payload.workflow_log_id,
            },
            db=db,
        )
    except Exception as exc:
        logger.error(f"[SupplierCommEndpoint] Agent execution failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": str(exc)},
        )

    # Retrieve the AgentExecution record written by ExecutionLogger
    last_exec = (
        db.query(AgentExecution)
        .filter(AgentExecution.agent_type == "supplier_communication")
        .order_by(AgentExecution.created_at.desc())
        .first()
    )

    data = output.data or {}
    return SupplierCommRunResponse(
        execution_id=last_exec.id if last_exec else None,
        agent_name=supplier_communication_agent.metadata.name,
        success=output.success,
        po_number=data.get("po_number"),
        supplier_email=data.get("supplier_email"),
        email_sent=bool(data.get("email_sent", payload.approved)),
        delivery_status=data.get("delivery_status"),
        supplier_state=data.get("supplier_state"),
        delay_detected=bool(data.get("delay_detected", False)),
        delay_days=int(data.get("delay_days", 0)),
        alternative_supplier=data.get("alternative_supplier"),
        tokens_used=output.tokens_used or 0,
        error=output.error,
    )


@router.get(
    "/dashboard",
    summary="Supplier communication status dashboard",
)
async def supplier_dashboard(db: Session = Depends(get_db)):
    """
    Returns an aggregated dashboard of all supplier communications:
    pending emails, awaiting-reply counts, delayed deliveries, and averages.
    """
    status_data = SupplierStatusTracker.dashboard_status(db)
    # SupplierReply objects are not JSON-serialisable; convert them
    raw_replies = status_data.pop("recent_supplier_replies", [])
    serialised_replies = [
        {
            "id": r.id,
            "supplier_id": r.supplier_id,
            "po_number": r.po_number,
            "email_subject": r.email_subject,
            "status": r.status,
            "received_at": r.received_at.isoformat() if r.received_at else None,
            "estimated_delivery": (
                r.estimated_delivery.isoformat() if r.estimated_delivery else None
            ),
            "tracking_number": r.tracking_number,
            "invoice_number": r.invoice_number,
            "delivery_status": r.delivery_status,
        }
        for r in raw_replies
    ]
    return {**status_data, "recent_supplier_replies": serialised_replies}


@router.get(
    "/messages",
    summary="List all outbound supplier communication messages",
)
async def list_supplier_messages(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all recorded outbound supplier emails (from agent executions)."""
    messages = SupplierStatusTracker.list_messages(db, limit=limit)
    # Make datetime fields JSON-safe
    result = []
    for msg in messages:
        serialised = {}
        for k, v in msg.items():
            if isinstance(v, datetime):
                serialised[k] = v.isoformat()
            else:
                serialised[k] = v
        result.append(serialised)
    return result


@router.post(
    "/replies/ingest",
    response_model=SupplierReplyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest an inbound supplier reply",
)
async def ingest_supplier_reply(
    payload: SupplierReplyIngestRequest,
    db: Session = Depends(get_db),
):
    """
    Record an inbound supplier reply (e.g. from a webhook or manual entry).
    The reply is parsed and stored; subsequent Supplier Communication Agent
    executions will automatically pick it up for delay detection.
    """
    # Validate supplier exists
    from app.models.dealer import Dealer
    supplier = db.query(Dealer).filter(Dealer.id == payload.supplier_id).first()
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier with ID {payload.supplier_id} not found.",
        )

    reply = SupplierReply(
        supplier_id=payload.supplier_id,
        po_number=payload.po_number,
        email_subject=payload.email_subject,
        email_body=payload.email_body,
        estimated_delivery=payload.estimated_delivery,
        tracking_number=payload.tracking_number,
        invoice_number=payload.invoice_number,
        delivery_status=payload.delivery_status,
        received_at=datetime.utcnow(),
        status="unread",
        parsed_data={
            "po_number": payload.po_number,
            "estimated_delivery": (
                payload.estimated_delivery.isoformat() if payload.estimated_delivery else None
            ),
            "tracking_number": payload.tracking_number,
            "invoice_number": payload.invoice_number,
            "delivery_status": payload.delivery_status,
        },
    )
    db.add(reply)
    db.commit()
    db.refresh(reply)
    logger.info(
        f"[SupplierCommEndpoint] Supplier reply ingested — "
        f"Supplier ID: {payload.supplier_id} | PO: {payload.po_number}"
    )
    return reply


@router.get(
    "/replies",
    summary="List all ingested supplier replies",
)
async def list_supplier_replies(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all stored inbound supplier replies, newest first."""
    replies = SupplierStatusTracker.list_replies(db, limit=limit)
    return [
        {
            "id": r.id,
            "supplier_id": r.supplier_id,
            "po_number": r.po_number,
            "email_subject": r.email_subject,
            "status": r.status,
            "received_at": r.received_at.isoformat() if r.received_at else None,
            "estimated_delivery": (
                r.estimated_delivery.isoformat() if r.estimated_delivery else None
            ),
            "tracking_number": r.tracking_number,
            "invoice_number": r.invoice_number,
            "delivery_status": r.delivery_status,
        }
        for r in replies
    ]


@router.get(
    "/po/{po_number}",
    summary="Get the latest supplier communication status for a PO",
)
async def get_po_status(po_number: str, db: Session = Depends(get_db)):
    """Return the most recent outbound message and any inbound reply for a PO."""
    message = SupplierStatusTracker.latest_message_for_po(db, po_number)
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No supplier communication found for PO '{po_number}'.",
        )
    # Serialise datetime fields
    for k, v in message.items():
        if isinstance(v, datetime):
            message[k] = v.isoformat()

    # Attach most recent reply if present
    reply = (
        db.query(SupplierReply)
        .filter(SupplierReply.po_number == po_number)
        .order_by(SupplierReply.received_at.desc())
        .first()
    )
    message["latest_reply"] = (
        {
            "id": reply.id,
            "status": reply.status,
            "received_at": reply.received_at.isoformat() if reply.received_at else None,
            "estimated_delivery": (
                reply.estimated_delivery.isoformat() if reply.estimated_delivery else None
            ),
            "tracking_number": reply.tracking_number,
            "delivery_status": reply.delivery_status,
        }
        if reply
        else None
    )
    return message
