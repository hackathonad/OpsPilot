"""
ApprovalValidator
=================
Validates a Purchase Order before the decision engine scores it.

Rules checked (in order):
  1. PO must exist in the database.
  2. PO must have at least one line item.
  3. Quantity must be > 0.
  4. Estimated cost (total_amount) must be > 0.
  5. Supplier (Dealer) must be linked to the PO.
  6. Supplier must have status == 'active'.
  7. Required PO fields: po_number, supplier_id must be present.

Returns a ValidationResult — never raises; errors are accumulated.
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.agents.approval.schemas import ValidationResult
from app.core.logging import logger
from app.models.purchase_order import PurchaseOrder


class ApprovalValidator:
    """Validates a PurchaseOrder for approval readiness."""

    @staticmethod
    def validate(db: Session, po: Optional[PurchaseOrder]) -> ValidationResult:
        errors: list[str] = []
        warnings: list[str] = []

        if po is None:
            return ValidationResult(
                valid=False,
                errors=["Purchase Order not found in database."],
            )

        # ── Required field checks ─────────────────────────────────────────────
        if not po.po_number:
            errors.append("PO number is missing.")

        if po.supplier_id is None:
            errors.append("Supplier ID is not set on the Purchase Order.")

        # ── Supplier existence and active status ──────────────────────────────
        supplier = po.supplier  # SQLAlchemy relationship (Dealer)
        supplier_name: Optional[str] = None
        supplier_active: bool = False

        if supplier is None:
            errors.append(
                f"Supplier with ID {po.supplier_id} does not exist in the system."
            )
        else:
            supplier_name = supplier.name
            if supplier.status != "active":
                errors.append(
                    f"Supplier '{supplier.name}' is not active (status: {supplier.status}). "
                    "Cannot approve PO for an inactive supplier."
                )
            else:
                supplier_active = True

            if not supplier.contact_email:
                warnings.append(
                    f"Supplier '{supplier.name}' has no contact email — "
                    "email delivery may fail."
                )

        # ── Line items check ──────────────────────────────────────────────────
        items = po.items or []
        if not items:
            errors.append("Purchase Order has no line items.")

        total_quantity = sum(item.quantity for item in items)
        if total_quantity <= 0:
            errors.append(
                f"Total order quantity must be greater than 0 (found: {total_quantity})."
            )

        # ── Cost check ────────────────────────────────────────────────────────
        estimated_cost = po.total_amount or 0.0
        if estimated_cost <= 0:
            errors.append(
                f"Estimated cost must be greater than 0 (found: {estimated_cost})."
            )

        # ── Status pre-condition ──────────────────────────────────────────────
        # Agent should only process POs in pending_approval or draft state
        if po.status not in ("pending_approval", "draft", "approved"):
            warnings.append(
                f"PO status is '{po.status}'. Expected 'pending_approval' or 'draft'."
            )

        is_valid = len(errors) == 0

        logger.info(
            f"[ApprovalValidator] PO {po.po_number}: valid={is_valid}, "
            f"errors={errors}, warnings={warnings}"
        )

        return ValidationResult(
            valid=is_valid,
            errors=errors,
            warnings=warnings,
            supplier_name=supplier_name,
            supplier_active=supplier_active,
            quantity=total_quantity,
            estimated_cost=estimated_cost,
        )
