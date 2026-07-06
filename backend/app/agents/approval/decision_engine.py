"""
ApprovalDecisionEngine
======================
Pure, stateless business rules that convert a validated PO into a decision.

Decision matrix
───────────────
APPROVED            — validation passed AND cost ≤ AUTO_APPROVE_THRESHOLD
                       AND quantity ≤ AUTO_APPROVE_MAX_QUANTITY
PENDING_MANUAL_REVIEW — validation passed AND cost > MANUAL_REVIEW_THRESHOLD
                         OR quantity > AUTO_APPROVE_MAX_QUANTITY
APPROVED (escalated) — validation passed AND AUTO_APPROVE_THRESHOLD < cost ≤ MANUAL_REVIEW_THRESHOLD
REJECTED            — validation failed

All thresholds are imported from schemas so tests can patch them cheaply.
"""
from app.agents.approval.schemas import (
    DECISION_APPROVED,
    DECISION_REJECTED,
    DECISION_PENDING_MANUAL,
    AUTO_APPROVE_THRESHOLD,
    AUTO_APPROVE_MAX_QUANTITY,
    MANUAL_REVIEW_THRESHOLD,
    ApprovalDecision,
    ValidationResult,
)
from app.core.logging import logger


class ApprovalDecisionEngine:
    """
    Converts a ValidationResult into an ApprovalDecision.
    Entirely deterministic — no DB access, no I/O.
    """

    @staticmethod
    def decide(
        validation: ValidationResult,
        *,
        auto_approve_threshold: float = AUTO_APPROVE_THRESHOLD,
        manual_review_threshold: float = MANUAL_REVIEW_THRESHOLD,
        auto_approve_max_quantity: int = AUTO_APPROVE_MAX_QUANTITY,
    ) -> ApprovalDecision:
        """
        Parameters
        ----------
        validation             : output from ApprovalValidator.validate()
        auto_approve_threshold : max cost for automatic approval (default 50 000)
        manual_review_threshold: cost above which manual review is mandatory (default 200 000)
        auto_approve_max_quantity: max units for automatic approval (default 100)

        Returns
        -------
        ApprovalDecision with decision, reason, auto_approved, requires_manual_review
        """

        # ── Validation failure → always REJECTED ─────────────────────────────
        if not validation.valid:
            reason = "Validation failed: " + "; ".join(validation.errors)
            logger.info(f"[ApprovalDecisionEngine] REJECTED — {reason}")
            return ApprovalDecision(
                decision=DECISION_REJECTED,
                reason=reason,
                auto_approved=False,
                requires_manual_review=False,
            )

        cost = validation.estimated_cost
        qty = validation.quantity

        # ── Large order → escalate to manual review ───────────────────────────
        if cost > manual_review_threshold or qty > auto_approve_max_quantity:
            reason = (
                f"Order requires manual review — cost {cost:.2f} INR "
                f"exceeds threshold {manual_review_threshold:.2f} INR "
                if cost > manual_review_threshold
                else f"Order requires manual review — quantity {qty} "
                f"exceeds auto-approve limit {auto_approve_max_quantity}."
            )
            logger.info(f"[ApprovalDecisionEngine] PENDING_MANUAL_REVIEW — {reason}")
            return ApprovalDecision(
                decision=DECISION_PENDING_MANUAL,
                reason=reason,
                auto_approved=False,
                requires_manual_review=True,
            )

        # ── Small-to-medium order → auto-approve ─────────────────────────────
        if cost <= auto_approve_threshold:
            reason = (
                f"Auto-approved — cost {cost:.2f} INR is within the "
                f"auto-approve threshold of {auto_approve_threshold:.2f} INR."
            )
            logger.info(f"[ApprovalDecisionEngine] APPROVED (auto) — {reason}")
            return ApprovalDecision(
                decision=DECISION_APPROVED,
                reason=reason,
                auto_approved=True,
                requires_manual_review=False,
            )

        # ── Medium order (between thresholds) → auto-approve with warning ─────
        reason = (
            f"Approved — cost {cost:.2f} INR is between the auto-approve threshold "
            f"({auto_approve_threshold:.2f} INR) and the manual review threshold "
            f"({manual_review_threshold:.2f} INR)."
        )
        logger.info(f"[ApprovalDecisionEngine] APPROVED (medium) — {reason}")
        return ApprovalDecision(
            decision=DECISION_APPROVED,
            reason=reason,
            auto_approved=True,
            requires_manual_review=False,
        )
