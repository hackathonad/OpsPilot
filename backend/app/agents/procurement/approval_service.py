from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from app.models.purchase_order import PurchaseOrder
from app.models.approval import Approval
from app.models.agent_execution import AgentExecution
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.core.logging import logger

class ApprovalService:
    """Manages the purchase order approval workflow state machine."""
    
    @staticmethod
    def create_approval_request(
        db: Session,
        po: PurchaseOrder,
        requested_by_user_id: int = 1,
        workflow_log_id: Optional[int] = None
    ) -> Approval:
        """
        Submits a Purchase Order for approval and sets state to pending_approval.
        """
        # Set PO status
        po.status = "pending_approval"
        po.updated_at = datetime.utcnow()
        db.add(po)
        
        # Create approval record
        approval = Approval(
            entity_type="purchase_order",
            entity_id=po.id,
            status="pending",
            requested_by=requested_by_user_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(approval)
        db.commit()
        db.refresh(approval)
        
        # Log event
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "APPROVAL_REQUESTED",
            f"Approval requested for Purchase Order {po.po_number}. Total amount: {po.total_amount}."
        )
        
        logger.info(f"[ApprovalService] Approval request created for PO {po.po_number} (Approval ID: {approval.id})")
        return approval

    @staticmethod
    def approve_po(
        db: Session,
        po: PurchaseOrder,
        approved_by_user_id: int = 1,
        comments: Optional[str] = None,
        workflow_log_id: Optional[int] = None
    ) -> None:
        """
        Approve the purchase order and transition to 'approved' status.
        Triggers Supplier Communication Agent simulation.
        """
        po.status = "approved"
        po.updated_at = datetime.utcnow()
        db.add(po)
        
        # Update approval record
        approval = db.query(Approval).filter(
            Approval.entity_type == "purchase_order",
            Approval.entity_id == po.id,
            Approval.status == "pending"
        ).first()
        
        if approval:
            approval.status = "approved"
            approval.approved_by = approved_by_user_id
            approval.comments = comments
            approval.updated_at = datetime.utcnow()
            db.add(approval)
            
        db.commit()
        
        # Log event
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "APPROVAL_APPROVED",
            f"Purchase Order {po.po_number} approved by owner. Comments: {comments or 'None'}"
        )
        
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "APPROVAL_READY_FOR_SUPERVISOR",
            f"Purchase Order {po.po_number} approved and ready for Supervisor-orchestrated supplier communication."
        )
        logger.info(f"[ApprovalService] Purchase order {po.po_number} APPROVED.")

    @staticmethod
    def reject_po(
        db: Session,
        po: PurchaseOrder,
        rejected_by_user_id: int = 1,
        comments: Optional[str] = None,
        workflow_log_id: Optional[int] = None
    ) -> None:
        """
        Reject the purchase order and transition to 'rejected' status.
        """
        po.status = "rejected"
        po.updated_at = datetime.utcnow()
        db.add(po)
        
        # Update approval record
        approval = db.query(Approval).filter(
            Approval.entity_type == "purchase_order",
            Approval.entity_id == po.id,
            Approval.status == "pending"
        ).first()
        
        if approval:
            approval.status = "rejected"
            approval.approved_by = rejected_by_user_id
            approval.comments = comments
            approval.updated_at = datetime.utcnow()
            db.add(approval)
            
        db.commit()
        
        # Log event
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "APPROVAL_REJECTED",
            f"Purchase Order {po.po_number} REJECTED by owner. Comments: {comments or 'None'}"
        )
        logger.info(f"[ApprovalService] Purchase order {po.po_number} REJECTED.")

    @staticmethod
    def cancel_po(db: Session, po: PurchaseOrder) -> None:
        """
        Cancel the purchase order.
        """
        po.status = "cancelled"
        po.updated_at = datetime.utcnow()
        db.add(po)
        db.commit()
        logger.info(f"[ApprovalService] Purchase order {po.po_number} CANCELLED.")
