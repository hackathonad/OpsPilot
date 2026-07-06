"""
EmailHistoryRepository
======================
Handles all database persistence for:
    - CustomerResponse records
    - EmailHistory (send attempt log)
    - CommunicationLog (agent event trace)
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.customer_response import CustomerResponse
from app.models.email_history import EmailHistory
from app.models.communication_log import CommunicationLog
from app.core.logging import logger


class EmailHistoryRepository:
    """
    Repository pattern — all DB operations for the Customer Response Agent.
    The agent never imports SQLAlchemy models directly; it uses this class.
    """

    # ── CustomerResponse ──────────────────────────────────────────────────────

    @staticmethod
    def create_response(
        db: Session,
        *,
        workflow_log_id: Optional[int],
        customer_email: str,
        customer_name: str,
        situation: str,
        subject: str,
        body: str,
        product: Optional[str] = None,
        quantity: Optional[int] = None,
        available_quantity: Optional[int] = None,
        expected_delivery: Optional[str] = None,
        status: str = "pending",
    ) -> CustomerResponse:
        """Persist a generated customer response and return the ORM object."""
        record = CustomerResponse(
            workflow_log_id=workflow_log_id,
            customer_email=customer_email,
            customer_name=customer_name,
            situation=situation,
            subject=subject,
            body=body,
            product=product,
            quantity=quantity,
            available_quantity=available_quantity,
            expected_delivery=expected_delivery,
            status=status,
            created_at=datetime.utcnow(),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        logger.info(
            f"[EmailHistoryRepository] CustomerResponse #{record.id} created "
            f"(situation={situation}, to={customer_email})"
        )
        return record

    @staticmethod
    def mark_sent(db: Session, response: CustomerResponse) -> None:
        response.status = "sent"
        response.sent_at = datetime.utcnow()
        db.add(response)
        db.commit()

    @staticmethod
    def mark_failed(db: Session, response: CustomerResponse) -> None:
        response.status = "failed"
        db.add(response)
        db.commit()

    @staticmethod
    def list_responses(
        db: Session,
        skip: int = 0,
        limit: int = 50,
        situation: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[CustomerResponse]:
        query = db.query(CustomerResponse).order_by(CustomerResponse.created_at.desc())
        if situation:
            query = query.filter(CustomerResponse.situation == situation)
        if status:
            query = query.filter(CustomerResponse.status == status)
        return query.offset(skip).limit(limit).all()

    @staticmethod
    def get_response(db: Session, response_id: int) -> Optional[CustomerResponse]:
        return db.query(CustomerResponse).filter(CustomerResponse.id == response_id).first()

    @staticmethod
    def count_responses(db: Session) -> int:
        return db.query(CustomerResponse).count()

    # ── EmailHistory ──────────────────────────────────────────────────────────

    @staticmethod
    def create_email_history(
        db: Session,
        *,
        customer_response_id: Optional[int],
        to_address: str,
        from_address: str,
        subject: str,
        body: str,
        provider: str,
        delivery_status: str,
        response_time_ms: int,
        error_message: Optional[str] = None,
    ) -> EmailHistory:
        record = EmailHistory(
            customer_response_id=customer_response_id,
            to_address=to_address,
            from_address=from_address,
            subject=subject,
            body=body,
            provider=provider,
            delivery_status=delivery_status,
            response_time_ms=response_time_ms,
            error_message=error_message,
            created_at=datetime.utcnow(),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def list_email_history(
        db: Session,
        customer_response_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[EmailHistory]:
        query = db.query(EmailHistory).order_by(EmailHistory.created_at.desc())
        if customer_response_id:
            query = query.filter(EmailHistory.customer_response_id == customer_response_id)
        return query.offset(skip).limit(limit).all()

    # ── CommunicationLog ──────────────────────────────────────────────────────

    @staticmethod
    def log_event(
        db: Session,
        event: str,
        message: str,
        workflow_log_id: Optional[int] = None,
        customer_response_id: Optional[int] = None,
    ) -> None:
        """Append a fine-grained event to communication_logs."""
        if not db:
            logger.debug(f"[CommunicationLog] {event}: {message}")
            return
        try:
            entry = CommunicationLog(
                workflow_log_id=workflow_log_id,
                customer_response_id=customer_response_id,
                event=event,
                message=message,
                created_at=datetime.utcnow(),
            )
            db.add(entry)
            db.commit()
        except Exception as exc:
            logger.error(f"[CommunicationLog] Failed to log event: {exc}")
            db.rollback()

    @staticmethod
    def list_logs(
        db: Session,
        workflow_log_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[CommunicationLog]:
        query = db.query(CommunicationLog).order_by(CommunicationLog.created_at.asc())
        if workflow_log_id:
            query = query.filter(CommunicationLog.workflow_log_id == workflow_log_id)
        return query.offset(skip).limit(limit).all()
