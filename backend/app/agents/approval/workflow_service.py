"""
ApprovalWorkflowService
=======================
Persists approval decisions and transitions PO state.

Delegates the actual Approval ORM writes to the existing
procurement.ApprovalService to avoid duplicating logic.
Adds workflow event logging around every decision.
"""
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.approval.schemas import (
    DECISION_APPROVED,
    DECISION_REJECTED,
    DECISION_PENDING_MANUAL,
    ApprovalDecision,
    ValidationResult,
)
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.agents.procurement.approval_service import ApprovalService
from app.core.logging import logger
from app.models.approval import Approval
from app.models.purchase_order import PurchaseOrder


class ApprovalWorkflowService:
    """
    Writes the approval decision to the database and fires workflow log events.

    All state mutations go through the existing ApprovalService (procurement)
    so we do not duplicate ORM logic.
    """

    @staticmethod
    def apply_decision(
        db: Session,
        po: PurchaseOrder,
        decision: ApprovalDecision,
        validation: ValidationResult,
        *,
        approved_by_user_id: int = 1,
        comments: Optional[str] = None,
        workflow_log_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Applies the decision to the PO and creates / updates the Approval record.

        Returns a summary dict consumed by the agent as output_data.
        """
        effective_comments = comments or decision.reason

        if decision.decision == DECISION_APPROVED:
            # Ensure a pending record exists for approve_po() to update
            ApprovalWorkflowService._ensure_approval_record(
                db, po, approved_by_user_id, workflow_log_id
            )
            ApprovalService.approve_po(
                db=db,
                po=po,
                approved_by_user_id=approved_by_user_id,
                comments=effective_comments,
                workflow_log_id=workflow_log_id,
            )
            WorkflowEventLogger.log_event(
                db,
                workflow_log_id,
                "APPROVAL_DECISION",
                (
                    f"PO {po.po_number} APPROVED. "
                    f"Auto-approved: {decision.auto_approved}. "
                    f"Reason: {decision.reason}"
                ),
            )

        elif decision.decision == DECISION_REJECTED:
            ApprovalWorkflowService._ensure_approval_record(
                db, po, approved_by_user_id, workflow_log_id
            )
            ApprovalService.reject_po(
                db=db,
                po=po,
                rejected_by_user_id=approved_by_user_id,
                comments=effective_comments,
                workflow_log_id=workflow_log_id,
            )
            WorkflowEventLogger.log_event(
                db,
                workflow_log_id,
                "APPROVAL_DECISION",
                f"PO {po.po_number} REJECTED. Reason: {decision.reason}",
            )

        elif decision.decision == DECISION_PENDING_MANUAL:
            # Keep PO in pending_approval state; create approval record in pending
            ApprovalWorkflowService._ensure_approval_record(
                db, po, approved_by_user_id, workflow_log_id
            )
            WorkflowEventLogger.log_event(
                db,
                workflow_log_id,
                "APPROVAL_DECISION",
                (
                    f"PO {po.po_number} escalated to PENDING_MANUAL_REVIEW. "
                    f"Reason: {decision.reason}"
                ),
            )

        db.refresh(po)
        approval_record = (
            db.query(Approval)
            .filter(
                Approval.entity_type == "purchase_order",
                Approval.entity_id == po.id,
            )
            .order_by(Approval.created_at.desc())
            .first()
        )

        return {
            "po_number": po.po_number,
            "po_id": po.id,
            "decision": decision.decision,
            "reason": decision.reason,
            "auto_approved": decision.auto_approved,
            "requires_manual_review": decision.requires_manual_review,
            "po_status": po.status,
            "supplier_name": validation.supplier_name,
            "estimated_cost": validation.estimated_cost,
            "quantity": validation.quantity,
            "approval_id": approval_record.id if approval_record else None,
            "approved_by_user_id": approved_by_user_id,
            "decided_at": datetime.utcnow().isoformat(),
            "validation_warnings": validation.warnings,
        }

    @staticmethod
    def _ensure_approval_record(
        db: Session,
        po: PurchaseOrder,
        requested_by_user_id: int,
        workflow_log_id: Optional[int],
    ) -> Approval:
        """
        Creates an Approval record in 'pending' state if one doesn't exist already.
        """
        existing = (
            db.query(Approval)
            .filter(
                Approval.entity_type == "purchase_order",
                Approval.entity_id == po.id,
                Approval.status == "pending",
            )
            .first()
        )
        if existing:
            return existing

        return ApprovalService.create_approval_request(
            db=db,
            po=po,
            requested_by_user_id=requested_by_user_id,
            workflow_log_id=workflow_log_id,
        )

    @staticmethod
    def get_pending(db: Session, limit: int = 50):
        """Return all POs currently in pending_approval or pending_manual_review."""
        return (
            db.query(Approval)
            .filter(Approval.status == "pending")
            .order_by(Approval.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_history(db: Session, limit: int = 100):
        """Return all approval records ordered by creation date."""
        return (
            db.query(Approval)
            .order_by(Approval.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def dashboard_counts(db: Session) -> Dict[str, int]:
        """Aggregated counts for the dashboard."""
        pending = db.query(Approval).filter(Approval.status == "pending").count()
        approved = db.query(Approval).filter(Approval.status == "approved").count()
        rejected = db.query(Approval).filter(Approval.status == "rejected").count()
        # pending_manual_review: POs that are in pending_approval after being escalated
        from app.models.purchase_order import PurchaseOrder as PO
        manual = (
            db.query(PO)
            .filter(PO.status == "pending_approval")
            .count()
        )
        return {
            "pending": pending,
            "approved": approved,
            "rejected": rejected,
            "waiting_manual_review": manual,
            "total": pending + approved + rejected,
        }
