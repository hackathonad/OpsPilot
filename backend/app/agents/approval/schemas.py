"""
Approval Agent — Input / Output Schemas
"""
from typing import Optional
from pydantic import BaseModel, Field


# ── Decision constants ────────────────────────────────────────────────────────

DECISION_APPROVED = "approved"
DECISION_REJECTED = "rejected"
DECISION_PENDING_MANUAL = "pending_manual_review"

# ── Configurable thresholds (overridable via env/settings) ────────────────────

# POs below this amount are auto-approved without manual review
AUTO_APPROVE_THRESHOLD: float = 50_000.0

# POs above this amount always require manual review
MANUAL_REVIEW_THRESHOLD: float = 200_000.0

# Maximum allowed quantity for auto-approval
AUTO_APPROVE_MAX_QUANTITY: int = 100


class ApprovalAgentInput(BaseModel):
    """Input contract for the Approval Agent."""

    po_number: str = Field(..., description="Purchase Order number to evaluate")
    workflow_log_id: Optional[int] = Field(
        None, description="Workflow log ID for event correlation"
    )
    # Optional override — when set, bypasses the decision engine and forces a decision
    force_decision: Optional[str] = Field(
        None,
        description=(
            "Force a specific decision: 'approved' | 'rejected' | 'pending_manual_review'. "
            "Used by manual approval API endpoints."
        ),
    )
    approved_by_user_id: int = Field(
        default=1, description="User ID of the approver (defaults to system user)"
    )
    comments: Optional[str] = Field(
        None, description="Approval / rejection comments"
    )


class ValidationResult(BaseModel):
    """Outcome of ApprovalValidator.validate()."""

    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    supplier_name: Optional[str] = None
    supplier_active: bool = False
    quantity: int = 0
    estimated_cost: float = 0.0


class ApprovalDecision(BaseModel):
    """Outcome of ApprovalDecisionEngine.decide()."""

    decision: str  # DECISION_APPROVED | DECISION_REJECTED | DECISION_PENDING_MANUAL
    reason: str
    auto_approved: bool = False
    requires_manual_review: bool = False
