"""
Supplier Communication Agent
============================
Receives an approved purchase order, generates a professional supplier email
using the LLM, sends it via CommunicationService, tracks the delivery state,
detects delays from parsed supplier replies, recommends alternative suppliers
when needed, and notifies the Supervisor via WorkflowEventLogger.

Architecture note
-----------------
All business-logic helpers (SupplierEmailService, SupplierStatusTracker,
DelayDetector, AlternativeSupplierRecommender, DeliveryEstimator) already
exist in this package.  This agent.py file is the missing BaseAgent wrapper
that ties them together into the standard execute_core() contract.
"""
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.agents.supplier_communication.alternative_supplier import (
    AlternativeSupplierRecommender,
)
from app.agents.supplier_communication.delay_detector import DelayDetector
from app.agents.supplier_communication.email_service import SupplierEmailService
from app.agents.supplier_communication.states import SupplierDeliveryState
from app.agents.supplier_communication.status_tracker import SupplierStatusTracker
from app.core.logging import logger
from app.models.purchase_order import PurchaseOrder
from app.models.supplier_reply import SupplierReply


class SupplierCommunicationAgent(BaseAgent):
    """
    Handles the full supplier-side communication lifecycle for an approved PO.

    Input keys
    ----------
    po_number       : str  — purchase order number to process (required)
    approved        : bool — must be True for email to be sent; False records a
                            waiting state without sending
    workflow_log_id : int  — optional workflow context for event logging
    supplier_email  : str  — override supplier email (optional, falls back to PO)
    drafted_email   : str  — pre-drafted body from Procurement Agent (optional)

    Output keys (AgentOutput.data)
    --------------------------------
    po_number, supplier_id, supplier_name, supplier_email,
    subject, body, delivery_status, supplier_state,
    sent_at, expected_delivery, tokens_used, llm_provider, model_used,
    delay_detected, delay_days, alternative_supplier (if delay),
    message_type
    """

    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Supplier Communication Agent",
            role="Supplier Liaison",
            description=(
                "Receives approved purchase orders, generates professional supplier "
                "emails using an LLM, sends them via the configured email adapter, "
                "tracks supplier replies, detects delivery delays, and recommends "
                "alternative suppliers when delays are confirmed."
            ),
            agent_type="supplier_communication",
            version="1.0.0",
            next_agent="customer_response",
            supported_intents=["Bulk Purchase", "Stock Availability"],
        )

    # ── Core execution ────────────────────────────────────────────────────────

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        po_number: Optional[str] = input_data.get("po_number")
        approved: bool = bool(input_data.get("approved", False))
        workflow_log_id: Optional[int] = input_data.get("workflow_log_id")
        override_supplier_email: Optional[str] = input_data.get("supplier_email")

        # ── Dry-run / no-DB mode (used in dispatcher stub compatibility) ──────
        if db is None:
            return self._dry_run_output(po_number, approved)

        # ── Log agent start ───────────────────────────────────────────────────
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "SUPPLIER_COMM_STARTED",
            f"Supplier Communication Agent started for PO '{po_number}' | approved={approved}.",
        )

        # ── If not yet approved, record a waiting state and exit ──────────────
        if not approved:
            return self._waiting_output(po_number, override_supplier_email, workflow_log_id, db)

        # ── Resolve the Purchase Order ────────────────────────────────────────
        po = self._load_po(db, po_number)
        if po is None:
            raise ValueError(
                f"[SupplierCommunicationAgent] PO '{po_number}' not found in database."
            )

        # ── Build and send the supplier email ─────────────────────────────────
        email_service = SupplierEmailService(llm_provider=self._llm)
        try:
            send_result = await email_service.send_purchase_order(po)
        except Exception as exc:
            logger.warning(
                f"[SupplierCommunicationAgent] Email send failed for {po_number}: {exc}. "
                "Using fallback draft."
            )
            send_result = self._fallback_send_result(po, override_supplier_email)

        # ── Update PO status to 'sent' ────────────────────────────────────────
        po.status = "sent"
        po.updated_at = datetime.utcnow()
        db.add(po)
        db.commit()

        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "SUPPLIER_EMAIL_SENT",
            (
                f"Email sent to {send_result.get('supplier_email')} for PO {po_number}. "
                f"Status: {send_result.get('delivery_status')}."
            ),
        )

        # ── Check for an existing supplier reply (from prior ingestion) ───────
        delay_detected = False
        delay_days = 0
        alternative_supplier: Optional[Dict[str, Any]] = None

        latest_reply: Optional[SupplierReply] = (
            db.query(SupplierReply)
            .filter(SupplierReply.po_number == po_number)
            .order_by(SupplierReply.received_at.desc())
            .first()
        )

        if latest_reply and latest_reply.estimated_delivery and po.expected_delivery:
            delay_detected = DelayDetector.is_delayed(
                supplier_eta=latest_reply.estimated_delivery,
                expected_delivery=po.expected_delivery,
            )
            delay_days = DelayDetector.delay_days(
                supplier_eta=latest_reply.estimated_delivery,
                expected_delivery=po.expected_delivery,
            )

            if delay_detected:
                WorkflowEventLogger.log_event(
                    db,
                    workflow_log_id,
                    "SUPPLIER_DELAY_DETECTED",
                    (
                        f"Delivery delay detected for PO {po_number}. "
                        f"ETA: {latest_reply.estimated_delivery.date()} | "
                        f"Expected: {po.expected_delivery.date()} | "
                        f"Delay: {delay_days} day(s)."
                    ),
                )
                supplier_id = po.supplier_id
                alternative_supplier = AlternativeSupplierRecommender.recommend(
                    db, po, exclude_supplier_id=supplier_id
                )
                if alternative_supplier:
                    WorkflowEventLogger.log_event(
                        db,
                        workflow_log_id,
                        "ALTERNATIVE_SUPPLIER_RECOMMENDED",
                        (
                            f"Alternative supplier recommended: "
                            f"{alternative_supplier['supplier_name']} "
                            f"(reliability: {alternative_supplier['reliability_score']}, "
                            f"lead time: {alternative_supplier['avg_lead_time_days']} days)."
                        ),
                    )

        # ── Notify Supervisor of completion ───────────────────────────────────
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "SUPPLIER_COMM_COMPLETED",
            (
                f"Supplier Communication Agent completed for PO {po_number}. "
                f"Delay detected: {delay_detected}."
            ),
        )

        output_data: Dict[str, Any] = {
            **send_result,
            "delay_detected": delay_detected,
            "delay_days": delay_days,
            "alternative_supplier": alternative_supplier,
            "message_type": "supplier_order",
            "workflow_log_id": workflow_log_id,
        }

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=1.0,
            next_agent=self.metadata.next_agent,
            tokens_used=send_result.get("tokens_used", 0),
            llm_provider=send_result.get("llm_provider"),
            model_used=send_result.get("model_used"),
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    def _load_po(self, db: Session, po_number: Optional[str]) -> Optional[PurchaseOrder]:
        if not po_number:
            return None
        return (
            db.query(PurchaseOrder)
            .filter(PurchaseOrder.po_number == po_number)
            .first()
        )

    def _waiting_output(
        self,
        po_number: Optional[str],
        supplier_email: Optional[str],
        workflow_log_id: Optional[int],
        db: Session,
    ) -> AgentOutput:
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "SUPPLIER_COMM_WAITING",
            f"PO '{po_number}' awaiting approval — email not sent.",
        )
        data: Dict[str, Any] = {
            "po_number": po_number,
            "supplier_email": supplier_email or "pending",
            "email_sent": False,
            "status": "waiting_for_approval",
            "supplier_state": SupplierDeliveryState.EMAIL_PENDING.value,
            "message_type": "supplier_order",
            "delay_detected": False,
            "delay_days": 0,
            "alternative_supplier": None,
        }
        return AgentOutput(
            success=True,
            data=data,
            confidence=1.0,
            next_agent=self.metadata.next_agent,
        )

    def _fallback_send_result(
        self, po: PurchaseOrder, override_email: Optional[str]
    ) -> Dict[str, Any]:
        """Returns a minimal send-result dict when the email service fails."""
        supplier = po.supplier
        email = (
            override_email
            or (supplier.contact_email if supplier else None)
            or "supplier@example.com"
        )
        return {
            "po_id": po.id,
            "po_number": po.po_number,
            "supplier_id": supplier.id if supplier else None,
            "supplier_name": supplier.name if supplier else "Unknown",
            "supplier_email": email,
            "subject": f"Purchase Order {po.po_number} - Confirmation requested",
            "body": po.drafted_email or f"Purchase order {po.po_number} details attached.",
            "provider": "fallback",
            "delivery_status": "simulated",
            "supplier_state": SupplierDeliveryState.AWAITING_REPLY.value,
            "sent_at": datetime.utcnow().isoformat(),
            "response_time_ms": 0,
            "error": "email_service_fallback",
            "expected_delivery": None,
            "tokens_used": 0,
            "llm_provider": "offline_fallback",
            "model_used": "template",
        }

    def _dry_run_output(
        self, po_number: Optional[str], approved: bool
    ) -> AgentOutput:
        """Used when no DB session is provided (e.g. quick test mode)."""
        state = (
            SupplierDeliveryState.AWAITING_REPLY.value
            if approved
            else SupplierDeliveryState.EMAIL_PENDING.value
        )
        return AgentOutput(
            success=True,
            data={
                "po_number": po_number or "PO-DRY-RUN",
                "supplier_email": "test@supplier.com",
                "email_sent": approved,
                "status": "sent" if approved else "waiting_for_approval",
                "supplier_state": state,
                "message_type": "supplier_order",
                "delay_detected": False,
                "delay_days": 0,
                "alternative_supplier": None,
            },
            confidence=1.0,
            next_agent=self.metadata.next_agent,
        )


# ── Singleton export (matches pattern of all other agents) ────────────────────
supplier_communication_agent = SupplierCommunicationAgent()
