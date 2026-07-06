from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.supplier_communication.states import SupplierDeliveryState
from app.models.agent_execution import AgentExecution
from app.models.supplier_reply import SupplierReply


class SupplierStatusTracker:
    @staticmethod
    def list_messages(db: Session, limit: int = 50) -> List[Dict]:
        executions = (
            db.query(AgentExecution)
            .filter(AgentExecution.agent_type == "supplier_communication")
            .order_by(AgentExecution.created_at.desc())
            .limit(limit)
            .all()
        )
        messages = []
        for execution in executions:
            output = execution.output_data or {}
            if output.get("message_type") == "supplier_reply":
                continue
            messages.append({
                "execution_id": execution.id,
                "workflow_log_id": execution.workflow_log_id,
                "status": execution.status,
                "success": execution.success,
                "created_at": execution.created_at,
                **output,
            })
        return messages

    @staticmethod
    def list_replies(db: Session, limit: int = 50) -> List[SupplierReply]:
        return (
            db.query(SupplierReply)
            .order_by(SupplierReply.received_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def latest_message_for_po(db: Session, po_number: str) -> Optional[Dict]:
        execution = (
            db.query(AgentExecution)
            .filter(AgentExecution.agent_type == "supplier_communication")
            .order_by(AgentExecution.created_at.desc())
            .all()
        )
        for item in execution:
            output = item.output_data or {}
            if output.get("po_number") == po_number and output.get("message_type") != "supplier_reply":
                return {"execution_id": item.id, "created_at": item.created_at, **output}
        return None

    @staticmethod
    def dashboard_status(db: Session) -> Dict:
        messages = SupplierStatusTracker.list_messages(db, limit=500)
        pending = sum(
            1 for msg in messages
            if msg.get("supplier_state") == SupplierDeliveryState.EMAIL_PENDING.value
        )
        awaiting = sum(
            1 for msg in messages
            if msg.get("supplier_state") == SupplierDeliveryState.AWAITING_REPLY.value
        )
        delayed = db.query(SupplierReply).filter(
            SupplierReply.delivery_status == SupplierDeliveryState.DELAYED.value
        ).count()

        avg_seconds = 0.0
        pairs = []
        for reply in db.query(SupplierReply).filter(SupplierReply.po_number.isnot(None)).all():
            message = SupplierStatusTracker.latest_message_for_po(db, reply.po_number)
            if message and message.get("sent_at") and reply.received_at:
                try:
                    sent_at = datetime.fromisoformat(str(message["sent_at"]))
                    pairs.append((reply.received_at - sent_at).total_seconds())
                except ValueError:
                    pass
        if pairs:
            avg_seconds = sum(pairs) / len(pairs)

        return {
            "pending_emails": pending,
            "awaiting_replies": awaiting,
            "delayed_deliveries": delayed,
            "recent_supplier_replies": SupplierStatusTracker.list_replies(db, limit=10),
            "average_supplier_response_time_seconds": avg_seconds,
            "total_messages": len(messages),
            "total_replies": db.query(func.count(SupplierReply.id)).scalar() or 0,
        }
