"""
CustomerResponseAgent
=====================
The final agent in every OpsPilot AI workflow pipeline.

Responsibilities:
1. Determine the customer situation from upstream agent outputs (DETERMINISTIC).
2. Select and render the correct email template via TemplateManager.
3. Polish the email body using the LLM via EmailComposer (safe fallback).
4. Persist the generated response in CustomerResponse table.
5. Send the email via CommunicationService (adapter pattern).
6. Log all events to CommunicationLog and WorkflowLog.
7. Record send attempt in EmailHistory.

Architecture principle:
    Business decisions  →  Deterministic code (TemplateManager)
    Email writing style →  LLM (EmailComposer, with fallback)
    Transport           →  Adapter pattern (CommunicationService)
"""
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.customer_response.schemas import (
    CustomerResponseInput,
    SITUATION_RESERVATION_CONFIRMED,
    SITUATION_LOW_STOCK,
    SITUATION_OUT_OF_STOCK,
    SITUATION_RESTOCKING,
    SITUATION_ORDER_UPDATE,
)
from app.agents.customer_response.template_manager import TemplateManager
from app.agents.customer_response.email_composer import EmailComposer
from app.agents.customer_response.communication_service import CommunicationService
from app.agents.customer_response.email_history_repository import EmailHistoryRepository
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.core.config import settings
from app.core.logging import logger


class CustomerResponseAgent(BaseAgent):
    """
    Customer Response Agent — generates and sends personalised customer emails
    based on the outcome of the upstream Inventory and Procurement agents.
    """

    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Customer Response Agent",
            role="AI Customer Success Executive",
            description=(
                "Generates professional, personalised customer response emails based on "
                "workflow outcomes. Handles all customer-facing communication including "
                "availability confirmations, restock notices, procurement updates, and more."
            ),
            agent_type="customer_response",
            version="1.0.0",
            next_agent=None,   # Terminal agent — workflow completes after this
            supported_intents=[
                "Stock Availability", "Bulk Purchase", "Product Inquiry",
                "General Question", "Order Update",
            ],
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        """
        Core execution:
        1. Parse + validate input
        2. Render email template (deterministic)
        3. Polish body with LLM (optional, safe fallback)
        4. Persist CustomerResponse
        5. Send via CommunicationService
        6. Log EmailHistory
        7. Log workflow events
        8. Return structured output
        """
        # ── 1. Parse input ────────────────────────────────────────────────────
        try:
            payload = CustomerResponseInput(**input_data)
        except Exception as exc:
            raise ValueError(f"Invalid input for Customer Response Agent: {exc}")

        workflow_log_id = payload.workflow_log_id

        # ── Log start ─────────────────────────────────────────────────────────
        repo = EmailHistoryRepository
        repo.log_event(
            db,
            event="CUSTOMER_RESPONSE_STARTED",
            message=(
                f"CustomerResponseAgent started for customer='{payload.customer_email}', "
                f"situation='{payload.situation}', product='{payload.product}'."
            ),
            workflow_log_id=workflow_log_id,
        )
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "CUSTOMER_RESPONSE_STARTED",
            f"Generating customer response for {payload.customer_email} "
            f"(situation: {payload.situation}).",
        )

        # ── 2. Render template ────────────────────────────────────────────────
        subject, draft_body = TemplateManager.render(payload)

        repo.log_event(
            db,
            event="EMAIL_TEMPLATE_SELECTED",
            message=f"Template '{payload.situation}' rendered. Subject: {subject}",
            workflow_log_id=workflow_log_id,
        )

        # ── 3. Polish with LLM ────────────────────────────────────────────────
        composer = EmailComposer(llm_provider=self._llm)
        polished_body, tokens_used = await composer.compose(
            draft_body=draft_body,
            customer_name=payload.customer_name,
            situation=payload.situation,
            model=settings.LLM_MODEL,
            temperature=0.4,
        )

        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "EMAIL_GENERATED",
            f"Email body generated for {payload.customer_email}. Tokens used: {tokens_used}.",
        )
        repo.log_event(
            db,
            event="EMAIL_GENERATED",
            message=f"Email polished by LLM. Tokens used: {tokens_used}.",
            workflow_log_id=workflow_log_id,
        )

        # ── 4. Persist CustomerResponse ───────────────────────────────────────
        cr_record = None
        if db:
            cr_record = repo.create_response(
                db,
                workflow_log_id=workflow_log_id,
                customer_email=payload.customer_email,
                customer_name=payload.customer_name,
                situation=payload.situation,
                subject=subject,
                body=polished_body,
                product=payload.product,
                quantity=payload.quantity,
                available_quantity=payload.available_quantity,
                expected_delivery=payload.expected_delivery,
                status="pending",
            )

        cr_id = cr_record.id if cr_record else None

        # ── 5. Send via CommunicationService ──────────────────────────────────
        comm_service = CommunicationService()
        try:
            send_result = await comm_service.send(
                to=payload.customer_email,
                subject=subject,
                body=polished_body,
            )

            delivery_status = send_result.get("delivery_status", "simulated")
            provider_used = send_result.get("provider", "mock")
            response_time_ms = send_result.get("response_time_ms", 0)
            send_error = send_result.get("error")

            if delivery_status == "failed":
                raise RuntimeError(send_error or "Email delivery failed")

            # Mark response as sent
            if db and cr_record:
                repo.mark_sent(db, cr_record)

            WorkflowEventLogger.log_event(
                db,
                workflow_log_id,
                "EMAIL_SENT",
                f"Customer email dispatched to {payload.customer_email} "
                f"via {provider_used} ({delivery_status}) in {response_time_ms}ms.",
            )
            repo.log_event(
                db,
                event="EMAIL_SENT",
                message=f"Email sent via {provider_used}. Status: {delivery_status}.",
                workflow_log_id=workflow_log_id,
                customer_response_id=cr_id,
            )

        except Exception as send_exc:
            logger.error(f"[CustomerResponseAgent] Email send failed: {send_exc}")
            delivery_status = "failed"
            provider_used = comm_service.provider_name
            response_time_ms = 0
            send_error = str(send_exc)

            if db and cr_record:
                repo.mark_failed(db, cr_record)

            WorkflowEventLogger.log_event(
                db,
                workflow_log_id,
                "EMAIL_FAILED",
                f"Failed to send email to {payload.customer_email}: {send_error}",
            )
            repo.log_event(
                db,
                event="EMAIL_FAILED",
                message=f"Send failed: {send_error}",
                workflow_log_id=workflow_log_id,
                customer_response_id=cr_id,
            )

        # ── 6. Log EmailHistory ───────────────────────────────────────────────
        if db:
            repo.create_email_history(
                db,
                customer_response_id=cr_id,
                to_address=payload.customer_email,
                from_address="noreply@opspilot.ai",
                subject=subject,
                body=polished_body,
                provider=provider_used,
                delivery_status=delivery_status,
                response_time_ms=response_time_ms,
                error_message=send_error if delivery_status == "failed" else None,
            )

        # ── 7. Final workflow event ───────────────────────────────────────────
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "CUSTOMER_NOTIFIED",
            f"Customer '{payload.customer_name}' ({payload.customer_email}) notified. "
            f"Response ID: {cr_id}.",
        )

        logger.info(
            f"[CustomerResponseAgent] Completed → customer={payload.customer_email}, "
            f"situation={payload.situation}, status={delivery_status}, cr_id={cr_id}"
        )

        # ── 8. Return output ──────────────────────────────────────────────────
        return AgentOutput(
            success=True,
            data={
                "customer_response_id": cr_id,
                "customer_email": payload.customer_email,
                "customer_name": payload.customer_name,
                "subject": subject,
                "body": polished_body,
                "situation": payload.situation,
                "status": delivery_status if delivery_status != "failed" else "failed",
                "delivery_status": delivery_status,
                "provider": provider_used,
                "response_time_ms": response_time_ms,
            },
            confidence=1.0,
            next_agent=None,
            tokens_used=tokens_used,
            llm_provider=self._llm.provider_name,
            model_used=settings.LLM_MODEL,
        )


# ── Module-level singleton ────────────────────────────────────────────────────
customer_response_agent = CustomerResponseAgent()
