"""
Approval Agent
==============
Receives a Purchase Order from the Supervisor, validates it, applies
configurable business rules to reach APPROVED / REJECTED / PENDING_MANUAL_REVIEW,
persists the decision, and returns the next agent.

Input keys
----------
po_number            : str  — PO to evaluate (required)
workflow_log_id      : int  — workflow context for event logging (optional)
force_decision       : str  — override engine: 'approved'|'rejected'|'pending_manual_review'
approved_by_user_id  : int  — defaults to system user (1)
comments             : str  — optional approval / rejection comment

Output keys (AgentOutput.data)
-------------------------------
po_number, po_id, decision, reason, auto_approved,
requires_manual_review, po_status, supplier_name,
estimated_cost, quantity, approval_id, approved_by_user_id,
decided_at, validation_errors, validation_warnings
next_agent: 'supplier_communication' if approved, None otherwise
"""
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.approval.decision_engine import ApprovalDecisionEngine
from app.agents.approval.schemas import (
    DECISION_APPROVED,
    DECISION_PENDING_MANUAL,
    DECISION_REJECTED,
    ApprovalAgentInput,
    ApprovalDecision,
)
from app.agents.approval.validator import ApprovalValidator
from app.agents.approval.workflow_service import ApprovalWorkflowService
from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.core.logging import logger
from app.models.purchase_order import PurchaseOrder


class ApprovalAgent(BaseAgent):
    """
    Approval Agent — validates POs and applies configurable auto-approve /
    escalate / reject business rules before handing off to Supplier Communication.
    """

    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Approval Agent",
            role="Purchase Order Approver",
            description=(
                "Validates incoming Purchase Orders, applies configurable business rules "
                "to auto-approve small orders, escalate large orders for manual review, "
                "and reject invalid orders. Logs every decision and notifies the Supervisor."
            ),
            agent_type="approval",
            version="1.0.0",
            next_agent="supplier_communication",
            supported_intents=["Bulk Purchase", "Stock Availability"],
        )

    # ── Core execution ────────────────────────────────────────────────────────

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        # ── Parse input ───────────────────────────────────────────────────────
        try:
            payload = ApprovalAgentInput(**input_data)
        except Exception as exc:
            raise ValueError(f"Invalid input for Approval Agent: {exc}")

        workflow_log_id = payload.workflow_log_id

        # ── Dry-run mode (no DB) ──────────────────────────────────────────────
        if db is None:
            return self._dry_run_output(payload)

        # ── Log start ─────────────────────────────────────────────────────────
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "APPROVAL_AGENT_STARTED",
            f"Approval Agent evaluating PO '{payload.po_number}'.",
        )

        # ── Load PO ───────────────────────────────────────────────────────────
        po: Optional[PurchaseOrder] = (
            db.query(PurchaseOrder)
            .filter(PurchaseOrder.po_number == payload.po_number)
            .first()
        )

        # ── Validate ──────────────────────────────────────────────────────────
        validation = ApprovalValidator.validate(db, po)

        # ── Determine decision ────────────────────────────────────────────────
        if payload.force_decision:
            decision = self._build_forced_decision(payload)
        else:
            decision = ApprovalDecisionEngine.decide(validation)

        # ── Persist decision ──────────────────────────────────────────────────
        if po is not None:
            output_data = ApprovalWorkflowService.apply_decision(
                db=db,
                po=po,
                decision=decision,
                validation=validation,
                approved_by_user_id=payload.approved_by_user_id,
                comments=payload.comments,
                workflow_log_id=workflow_log_id,
            )
        else:
            # PO doesn't exist — decision is REJECTED by validator, no DB write
            output_data = {
                "po_number": payload.po_number,
                "po_id": None,
                "decision": decision.decision,
                "reason": decision.reason,
                "auto_approved": False,
                "requires_manual_review": False,
                "po_status": None,
                "supplier_name": None,
                "estimated_cost": 0.0,
                "quantity": 0,
                "approval_id": None,
                "approved_by_user_id": payload.approved_by_user_id,
                "decided_at": None,
                "validation_warnings": [],
            }

        output_data["validation_errors"] = validation.errors

        # ── Determine next agent ──────────────────────────────────────────────
        next_agent: Optional[str] = (
            self.metadata.next_agent
            if decision.decision == DECISION_APPROVED
            else None
        )

        # ── Supervisor notification ───────────────────────────────────────────
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "APPROVAL_AGENT_COMPLETED",
            (
                f"Approval Agent finished for PO '{payload.po_number}'. "
                f"Decision: {decision.decision.upper()}. "
                f"Next agent: {next_agent or 'none'}."
            ),
        )

        logger.info(
            f"[ApprovalAgent] PO '{payload.po_number}' → {decision.decision.upper()}. "
            f"Next: {next_agent}"
        )

        return AgentOutput(
            success=decision.decision != DECISION_REJECTED or not validation.valid is False,
            data=output_data,
            confidence=1.0,
            next_agent=next_agent,
            tokens_used=0,
            llm_provider="none",
            model_used="deterministic",
        )

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _build_forced_decision(payload: ApprovalAgentInput) -> ApprovalDecision:
        """Build a decision from a forced override (manual API action)."""
        forced = payload.force_decision.lower().strip()
        if forced == DECISION_APPROVED:
            return ApprovalDecision(
                decision=DECISION_APPROVED,
                reason=payload.comments or "Manually approved via API.",
                auto_approved=False,
                requires_manual_review=False,
            )
        if forced == DECISION_REJECTED:
            return ApprovalDecision(
                decision=DECISION_REJECTED,
                reason=payload.comments or "Manually rejected via API.",
                auto_approved=False,
                requires_manual_review=False,
            )
        # Default to pending manual if unrecognised
        return ApprovalDecision(
            decision=DECISION_PENDING_MANUAL,
            reason=payload.comments or "Escalated to manual review via API.",
            auto_approved=False,
            requires_manual_review=True,
        )

    @staticmethod
    def _dry_run_output(payload: ApprovalAgentInput) -> AgentOutput:
        """Minimal output when no DB session is provided."""
        return AgentOutput(
            success=True,
            data={
                "po_number": payload.po_number,
                "po_id": None,
                "decision": DECISION_APPROVED,
                "reason": "Dry-run auto-approval (no DB).",
                "auto_approved": True,
                "requires_manual_review": False,
                "po_status": "approved",
                "supplier_name": "Test Supplier",
                "estimated_cost": 0.0,
                "quantity": 0,
                "approval_id": None,
                "approved_by_user_id": payload.approved_by_user_id,
                "decided_at": None,
                "validation_errors": [],
                "validation_warnings": [],
            },
            confidence=1.0,
            next_agent="supplier_communication",
            tokens_used=0,
            llm_provider="none",
            model_used="deterministic",
        )


# ── Singleton export ──────────────────────────────────────────────────────────
approval_agent = ApprovalAgent()
