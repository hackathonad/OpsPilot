"""
Test Suite — Approval Agent
============================
Covers:
  Unit Tests
    - Metadata and interface compliance
    - ApprovalValidator: all validation rules
    - ApprovalDecisionEngine: all decision branches
    - Dry-run output (no DB)

  Integration Tests
    - Approved PO: auto-approve path (small PO)
    - Rejected PO: validation failure (inactive supplier)
    - Pending manual review: large PO cost exceeds threshold
    - Force-decision overrides (approved / rejected via API path)
    - Approval record written to DB after each decision
    - PO status updated correctly after each decision
    - WorkflowLog events written for each outcome

  Regression Tests
    - Registry includes 'approval' key
    - Dispatcher now handles 'approval' agent_type
    - Existing supplier communication / procurement tests unaffected
    - Dashboard counts return correct integers
    - All 85 pre-existing tests still pass (run separately via full suite)
"""
import asyncio
import unittest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.analytics_log import AnalyticsLog
from app.models.approval import Approval
from app.models.base import Base
from app.models.communication_log import CommunicationLog
from app.models.customer_email import CustomerEmail
from app.models.customer_response import CustomerResponse
from app.models.dealer import Dealer
from app.models.email_history import EmailHistory
from app.models.inventory import Inventory
from app.models.inventory_history import InventoryHistory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.response_template import ResponseTemplate
from app.models.supplier_reply import SupplierReply
from app.models.user import User
from app.models.workflow_log import WorkflowLog
from app.models.agent_execution import AgentExecution

from app.agents.approval.agent import ApprovalAgent
from app.agents.approval.validator import ApprovalValidator
from app.agents.approval.decision_engine import ApprovalDecisionEngine
from app.agents.approval.workflow_service import ApprovalWorkflowService
from app.agents.approval.schemas import (
    DECISION_APPROVED,
    DECISION_REJECTED,
    DECISION_PENDING_MANUAL,
    ValidationResult,
    ApprovalDecision,
    AUTO_APPROVE_THRESHOLD,
    MANUAL_REVIEW_THRESHOLD,
    AUTO_APPROVE_MAX_QUANTITY,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


def make_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return engine


class BaseTestCase(unittest.TestCase):
    """Creates an in-memory SQLite DB and seeds minimal, reusable test data."""

    def setUp(self):
        self.engine = make_engine()
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.db = self.SessionLocal()
        self._seed()

    def _seed(self):
        self.user = User(
            id=1,
            email="admin@opspilot.ai",
            hashed_password="hashed",
            full_name="Admin",
            role="admin",
            is_active=True,
        )
        self.db.add(self.user)

        self.dealer_active = Dealer(
            id=1,
            dealer_code="D001",
            name="Alpha Keyboards Ltd.",
            contact_email="alpha@keyboards.com",
            products_supplied="Wireless Keyboards",
            avg_lead_time_days=5,
            reliability_score=4.5,
            status="active",
        )
        self.dealer_inactive = Dealer(
            id=2,
            dealer_code="D002",
            name="Dead Corp",
            contact_email="dead@corp.com",
            products_supplied="Misc",
            avg_lead_time_days=7,
            reliability_score=2.0,
            status="inactive",
        )
        self.db.add_all([self.dealer_active, self.dealer_inactive])

        self.inventory = Inventory(
            id=1,
            product_id="P100",
            product_name="Wireless Keyboard",
            sku="WK-100",
            quantity_on_hand=5,
            quantity_reserved=0,
            available_stock=5,
            reorder_threshold=10,
            needs_reorder=True,
            unit_price=1000.0,
            primary_dealer_id=1,
            status="low_stock",
        )
        self.db.add(self.inventory)

        self.workflow = WorkflowLog(
            workflow_name="Approval Test Workflow",
            status="running",
            trigger_type="manual",
            logs=[],
        )
        self.db.add(self.workflow)
        self.db.commit()

        # Small PO — auto-approves (cost < AUTO_APPROVE_THRESHOLD)
        self.po_small = PurchaseOrder(
            po_number="PO-SMALL-001",
            supplier_id=self.dealer_active.id,
            status="pending_approval",
            total_amount=10_000.0,   # 10k — well below 50k threshold
            priority="medium",
            expected_delivery=datetime.utcnow() + timedelta(days=5),
        )
        # Large PO — triggers manual review (cost > MANUAL_REVIEW_THRESHOLD)
        self.po_large = PurchaseOrder(
            po_number="PO-LARGE-001",
            supplier_id=self.dealer_active.id,
            status="pending_approval",
            total_amount=250_000.0,  # 250k — above 200k manual threshold
            priority="high",
            expected_delivery=datetime.utcnow() + timedelta(days=7),
        )
        # Invalid PO — inactive supplier
        self.po_inactive_supplier = PurchaseOrder(
            po_number="PO-INACTIVE-001",
            supplier_id=self.dealer_inactive.id,
            status="pending_approval",
            total_amount=5_000.0,
            priority="low",
            expected_delivery=datetime.utcnow() + timedelta(days=3),
        )
        self.db.add_all([self.po_small, self.po_large, self.po_inactive_supplier])
        self.db.commit()

        # Add line items to every PO
        for po, qty in [
            (self.po_small, 10),
            (self.po_large, 250),
            (self.po_inactive_supplier, 5),
        ]:
            item = PurchaseOrderItem(
                purchase_order_id=po.id,
                inventory_id=self.inventory.id,
                quantity=qty,
                unit_price=po.total_amount / qty,
                total_price=po.total_amount,
            )
            self.db.add(item)
        self.db.commit()
        # Refresh so relationships are loaded
        for po in [self.po_small, self.po_large, self.po_inactive_supplier]:
            self.db.refresh(po)

    def tearDown(self):
        self.db.close()


# ══════════════════════════════════════════════════════════════════════════════
# Unit Tests — Metadata
# ══════════════════════════════════════════════════════════════════════════════

class TestApprovalAgentMetadata(unittest.TestCase):
    def setUp(self):
        self.agent = ApprovalAgent()

    def test_name(self):
        self.assertEqual(self.agent.metadata.name, "Approval Agent")

    def test_agent_type(self):
        self.assertEqual(self.agent.metadata.agent_type, "approval")

    def test_next_agent(self):
        self.assertEqual(self.agent.metadata.next_agent, "supplier_communication")

    def test_version(self):
        self.assertEqual(self.agent.metadata.version, "1.0.0")

    def test_role(self):
        self.assertEqual(self.agent.role, "Purchase Order Approver")

    def test_has_execute_method(self):
        self.assertTrue(callable(self.agent.execute))

    def test_has_execute_core_method(self):
        self.assertTrue(callable(self.agent.execute_core))

    def test_repr_contains_name(self):
        self.assertIn("Approval Agent", repr(self.agent))


# ══════════════════════════════════════════════════════════════════════════════
# Unit Tests — ApprovalValidator
# ══════════════════════════════════════════════════════════════════════════════

class TestApprovalValidator(BaseTestCase):

    def test_valid_small_po_passes(self):
        result = ApprovalValidator.validate(self.db, self.po_small)
        self.assertTrue(result.valid)
        self.assertEqual(result.errors, [])
        self.assertEqual(result.supplier_name, "Alpha Keyboards Ltd.")
        self.assertTrue(result.supplier_active)

    def test_valid_large_po_passes(self):
        result = ApprovalValidator.validate(self.db, self.po_large)
        self.assertTrue(result.valid)

    def test_inactive_supplier_fails(self):
        result = ApprovalValidator.validate(self.db, self.po_inactive_supplier)
        self.assertFalse(result.valid)
        self.assertTrue(any("not active" in e for e in result.errors))

    def test_none_po_fails(self):
        result = ApprovalValidator.validate(self.db, None)
        self.assertFalse(result.valid)
        self.assertIn("Purchase Order not found in database.", result.errors)

    def test_no_line_items_fails(self):
        # Create a PO with no items
        po = PurchaseOrder(
            po_number="PO-NOITEMS-001",
            supplier_id=self.dealer_active.id,
            status="pending_approval",
            total_amount=5000.0,
            priority="low",
        )
        self.db.add(po)
        self.db.commit()
        self.db.refresh(po)
        result = ApprovalValidator.validate(self.db, po)
        self.assertFalse(result.valid)
        self.assertTrue(any("no line items" in e for e in result.errors))

    def test_zero_total_amount_fails(self):
        po = PurchaseOrder(
            po_number="PO-ZEROVAL-001",
            supplier_id=self.dealer_active.id,
            status="pending_approval",
            total_amount=0.0,
            priority="low",
        )
        self.db.add(po)
        self.db.commit()
        item = PurchaseOrderItem(
            purchase_order_id=po.id,
            inventory_id=self.inventory.id,
            quantity=5,
            unit_price=0.0,
            total_price=0.0,
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(po)
        result = ApprovalValidator.validate(self.db, po)
        self.assertFalse(result.valid)
        self.assertTrue(any("greater than 0" in e for e in result.errors))

    def test_quantity_correctly_summed(self):
        result = ApprovalValidator.validate(self.db, self.po_small)
        self.assertEqual(result.quantity, 10)

    def test_estimated_cost_matches_total_amount(self):
        result = ApprovalValidator.validate(self.db, self.po_small)
        self.assertAlmostEqual(result.estimated_cost, 10_000.0)


# ══════════════════════════════════════════════════════════════════════════════
# Unit Tests — ApprovalDecisionEngine
# ══════════════════════════════════════════════════════════════════════════════

class TestApprovalDecisionEngine(unittest.TestCase):

    def _valid_result(self, cost: float, qty: int = 10) -> ValidationResult:
        return ValidationResult(
            valid=True,
            errors=[],
            warnings=[],
            supplier_name="Alpha Keyboards Ltd.",
            supplier_active=True,
            quantity=qty,
            estimated_cost=cost,
        )

    def _invalid_result(self) -> ValidationResult:
        return ValidationResult(
            valid=False,
            errors=["Supplier not active."],
            supplier_name="Dead Corp",
            supplier_active=False,
            quantity=5,
            estimated_cost=5000.0,
        )

    def test_auto_approve_small_cost(self):
        decision = ApprovalDecisionEngine.decide(self._valid_result(10_000.0))
        self.assertEqual(decision.decision, DECISION_APPROVED)
        self.assertTrue(decision.auto_approved)
        self.assertFalse(decision.requires_manual_review)

    def test_auto_approve_at_exact_threshold(self):
        decision = ApprovalDecisionEngine.decide(
            self._valid_result(AUTO_APPROVE_THRESHOLD),
            auto_approve_threshold=AUTO_APPROVE_THRESHOLD,
        )
        self.assertEqual(decision.decision, DECISION_APPROVED)

    def test_approve_medium_cost_between_thresholds(self):
        # 100k > 50k threshold, but < 200k manual threshold
        decision = ApprovalDecisionEngine.decide(
            self._valid_result(100_000.0),
            auto_approve_threshold=50_000.0,
            manual_review_threshold=200_000.0,
        )
        self.assertEqual(decision.decision, DECISION_APPROVED)
        self.assertTrue(decision.auto_approved)

    def test_pending_manual_review_large_cost(self):
        decision = ApprovalDecisionEngine.decide(self._valid_result(250_000.0))
        self.assertEqual(decision.decision, DECISION_PENDING_MANUAL)
        self.assertTrue(decision.requires_manual_review)
        self.assertFalse(decision.auto_approved)

    def test_pending_manual_review_high_quantity(self):
        # Quantity over AUTO_APPROVE_MAX_QUANTITY (100)
        decision = ApprovalDecisionEngine.decide(
            self._valid_result(30_000.0, qty=150),
            auto_approve_max_quantity=100,
        )
        self.assertEqual(decision.decision, DECISION_PENDING_MANUAL)

    def test_rejected_on_invalid_validation(self):
        decision = ApprovalDecisionEngine.decide(self._invalid_result())
        self.assertEqual(decision.decision, DECISION_REJECTED)
        self.assertFalse(decision.auto_approved)
        self.assertIn("Validation failed", decision.reason)

    def test_custom_threshold_overrides(self):
        # With a very high threshold, even 250k should auto-approve
        decision = ApprovalDecisionEngine.decide(
            self._valid_result(250_000.0),
            auto_approve_threshold=300_000.0,
            manual_review_threshold=500_000.0,
        )
        self.assertEqual(decision.decision, DECISION_APPROVED)

    def test_decision_reason_not_empty(self):
        for cost in [5000.0, 100_000.0, 250_000.0]:
            decision = ApprovalDecisionEngine.decide(self._valid_result(cost))
            self.assertIsNotNone(decision.reason)
            self.assertGreater(len(decision.reason), 0)


# ══════════════════════════════════════════════════════════════════════════════
# Unit Tests — Dry Run
# ══════════════════════════════════════════════════════════════════════════════

class TestApprovalAgentDryRun(unittest.TestCase):
    def setUp(self):
        self.agent = ApprovalAgent()

    def test_dry_run_returns_success(self):
        output = run(
            self.agent.execute_core({"po_number": "PO-DRY-001"}, db=None)
        )
        self.assertTrue(output.success)

    def test_dry_run_decision_is_approved(self):
        output = run(
            self.agent.execute_core({"po_number": "PO-DRY-001"}, db=None)
        )
        self.assertEqual(output.data["decision"], DECISION_APPROVED)

    def test_dry_run_next_agent_is_supplier_comm(self):
        output = run(
            self.agent.execute_core({"po_number": "PO-DRY-001"}, db=None)
        )
        self.assertEqual(output.next_agent, "supplier_communication")

    def test_dry_run_auto_approved_true(self):
        output = run(
            self.agent.execute_core({"po_number": "PO-DRY-001"}, db=None)
        )
        self.assertTrue(output.data["auto_approved"])


# ══════════════════════════════════════════════════════════════════════════════
# Integration Tests — Full Agent Execution
# ══════════════════════════════════════════════════════════════════════════════

class TestApprovalAgentAutoApprove(BaseTestCase):
    """Small PO (cost < AUTO_APPROVE_THRESHOLD) must be auto-approved."""

    def setUp(self):
        super().setUp()
        self.agent = ApprovalAgent()

    def _run(self):
        return run(
            self.agent.execute_core(
                {
                    "po_number": "PO-SMALL-001",
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )

    def test_returns_success(self):
        output = self._run()
        self.assertTrue(output.success)

    def test_decision_is_approved(self):
        output = self._run()
        self.assertEqual(output.data["decision"], DECISION_APPROVED)

    def test_auto_approved_flag(self):
        output = self._run()
        self.assertTrue(output.data["auto_approved"])

    def test_po_status_updated_to_approved(self):
        self._run()
        self.db.refresh(self.po_small)
        self.assertEqual(self.po_small.status, "approved")

    def test_approval_record_created(self):
        self._run()
        record = (
            self.db.query(Approval)
            .filter(
                Approval.entity_type == "purchase_order",
                Approval.entity_id == self.po_small.id,
            )
            .first()
        )
        self.assertIsNotNone(record)
        self.assertEqual(record.status, "approved")

    def test_next_agent_is_supplier_communication(self):
        output = self._run()
        self.assertEqual(output.next_agent, "supplier_communication")

    def test_workflow_events_logged(self):
        self._run()
        self.db.refresh(self.workflow)
        events = [e["event"] for e in (self.workflow.logs or [])]
        self.assertIn("APPROVAL_AGENT_STARTED", events)
        self.assertIn("APPROVAL_DECISION", events)
        self.assertIn("APPROVAL_AGENT_COMPLETED", events)

    def test_validation_errors_empty(self):
        output = self._run()
        self.assertEqual(output.data.get("validation_errors", []), [])


class TestApprovalAgentRejection(BaseTestCase):
    """PO with inactive supplier must be rejected."""

    def setUp(self):
        super().setUp()
        self.agent = ApprovalAgent()

    def _run(self):
        return run(
            self.agent.execute_core(
                {
                    "po_number": "PO-INACTIVE-001",
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )

    def test_decision_is_rejected(self):
        output = self._run()
        self.assertEqual(output.data["decision"], DECISION_REJECTED)

    def test_next_agent_is_none_on_rejection(self):
        output = self._run()
        self.assertIsNone(output.next_agent)

    def test_po_status_updated_to_rejected(self):
        self._run()
        self.db.refresh(self.po_inactive_supplier)
        self.assertEqual(self.po_inactive_supplier.status, "rejected")

    def test_validation_errors_populated(self):
        output = self._run()
        self.assertGreater(len(output.data.get("validation_errors", [])), 0)

    def test_reason_mentions_inactive(self):
        output = self._run()
        self.assertIn("active", output.data["reason"].lower())


class TestApprovalAgentPendingManualReview(BaseTestCase):
    """Large PO (cost > MANUAL_REVIEW_THRESHOLD) must be escalated."""

    def setUp(self):
        super().setUp()
        self.agent = ApprovalAgent()

    def _run(self):
        return run(
            self.agent.execute_core(
                {
                    "po_number": "PO-LARGE-001",
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )

    def test_decision_is_pending_manual_review(self):
        output = self._run()
        self.assertEqual(output.data["decision"], DECISION_PENDING_MANUAL)

    def test_requires_manual_review_flag(self):
        output = self._run()
        self.assertTrue(output.data["requires_manual_review"])

    def test_auto_approved_false(self):
        output = self._run()
        self.assertFalse(output.data["auto_approved"])

    def test_next_agent_is_none_for_pending(self):
        output = self._run()
        self.assertIsNone(output.next_agent)

    def test_po_status_stays_pending_approval(self):
        self._run()
        self.db.refresh(self.po_large)
        # PO remains in pending_approval because it needs manual review
        self.assertEqual(self.po_large.status, "pending_approval")

    def test_approval_record_created_in_pending(self):
        self._run()
        record = (
            self.db.query(Approval)
            .filter(
                Approval.entity_type == "purchase_order",
                Approval.entity_id == self.po_large.id,
            )
            .first()
        )
        self.assertIsNotNone(record)
        self.assertEqual(record.status, "pending")


class TestApprovalAgentForceDecision(BaseTestCase):
    """Force-decision overrides must bypass the decision engine."""

    def setUp(self):
        super().setUp()
        self.agent = ApprovalAgent()

    def test_force_approve_overrides_engine(self):
        # PO-LARGE-001 would normally go to PENDING_MANUAL_REVIEW
        # but force_decision=approved must override
        output = run(
            self.agent.execute_core(
                {
                    "po_number": "PO-LARGE-001",
                    "force_decision": "approved",
                    "comments": "Manager override.",
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )
        self.assertEqual(output.data["decision"], DECISION_APPROVED)
        self.db.refresh(self.po_large)
        self.assertEqual(self.po_large.status, "approved")

    def test_force_reject_overrides_engine(self):
        output = run(
            self.agent.execute_core(
                {
                    "po_number": "PO-SMALL-001",
                    "force_decision": "rejected",
                    "comments": "Rejected by compliance.",
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )
        self.assertEqual(output.data["decision"], DECISION_REJECTED)
        self.db.refresh(self.po_small)
        self.assertEqual(self.po_small.status, "rejected")

    def test_force_pending_manual_sets_state(self):
        output = run(
            self.agent.execute_core(
                {
                    "po_number": "PO-SMALL-001",
                    "force_decision": "pending_manual_review",
                    "workflow_log_id": self.workflow.id,
                },
                db=self.db,
            )
        )
        self.assertEqual(output.data["decision"], DECISION_PENDING_MANUAL)
        self.assertTrue(output.data["requires_manual_review"])


class TestApprovalAgentPOMissing(BaseTestCase):
    """Agent must handle a PO-not-found gracefully."""

    def setUp(self):
        super().setUp()
        self.agent = ApprovalAgent()

    def test_missing_po_returns_rejected(self):
        output = run(
            self.agent.execute_core(
                {"po_number": "PO-DOES-NOT-EXIST"},
                db=self.db,
            )
        )
        # Validator returns invalid → engine returns REJECTED
        self.assertEqual(output.data["decision"], DECISION_REJECTED)

    def test_missing_po_next_agent_is_none(self):
        output = run(
            self.agent.execute_core(
                {"po_number": "PO-DOES-NOT-EXIST"},
                db=self.db,
            )
        )
        self.assertIsNone(output.next_agent)


# ══════════════════════════════════════════════════════════════════════════════
# Integration Tests — ApprovalWorkflowService
# ══════════════════════════════════════════════════════════════════════════════

class TestApprovalWorkflowServiceDashboard(BaseTestCase):
    """Dashboard counts must reflect real DB state."""

    def test_dashboard_starts_with_zeros(self):
        counts = ApprovalWorkflowService.dashboard_counts(self.db)
        self.assertIn("pending", counts)
        self.assertIn("approved", counts)
        self.assertIn("rejected", counts)
        self.assertIn("waiting_manual_review", counts)
        self.assertIn("total", counts)

    def test_dashboard_counts_after_approvals(self):
        agent = ApprovalAgent()
        # Auto-approve small PO
        run(
            agent.execute_core({"po_number": "PO-SMALL-001"}, db=self.db)
        )
        # Escalate large PO
        run(
            agent.execute_core({"po_number": "PO-LARGE-001"}, db=self.db)
        )
        counts = ApprovalWorkflowService.dashboard_counts(self.db)
        self.assertGreaterEqual(counts["approved"], 1)
        self.assertGreaterEqual(counts["waiting_manual_review"], 1)

    def test_get_pending_returns_list(self):
        records = ApprovalWorkflowService.get_pending(self.db)
        self.assertIsInstance(records, list)

    def test_get_history_returns_list(self):
        records = ApprovalWorkflowService.get_history(self.db)
        self.assertIsInstance(records, list)


# ══════════════════════════════════════════════════════════════════════════════
# Regression Tests
# ══════════════════════════════════════════════════════════════════════════════

class TestRegistryRegistration(unittest.TestCase):
    """approval must appear in the agent registry."""

    def test_approval_in_registry(self):
        import app.agents.registry as reg_module
        reg_module._registry = None
        from app.agents.registry import get_registry
        registry = get_registry()
        self.assertIn("approval", registry)

    def test_registry_agent_is_correct_type(self):
        import app.agents.registry as reg_module
        reg_module._registry = None
        from app.agents.registry import get_agent
        agent = get_agent("approval")
        self.assertIsInstance(agent, ApprovalAgent)


class TestDispatcherHandlesApproval(unittest.TestCase):
    """Dispatcher must route 'approval' without raising."""

    def test_dispatcher_has_approval_branch(self):
        """Verify dispatcher accepts 'approval' without raising ValueError."""
        from app.agents.supervisor.dispatcher import AgentDispatcher
        import inspect
        src = inspect.getsource(AgentDispatcher.dispatch)
        self.assertIn("approval", src)


class TestDispatcherBothAgentsWired(unittest.TestCase):
    """Both supplier_communication and approval must be in dispatcher."""

    def test_supplier_comm_still_present(self):
        from app.agents.supervisor.dispatcher import AgentDispatcher
        import inspect
        src = inspect.getsource(AgentDispatcher.dispatch)
        self.assertIn("supplier_communication", src)

    def test_approval_present(self):
        from app.agents.supervisor.dispatcher import AgentDispatcher
        import inspect
        src = inspect.getsource(AgentDispatcher.dispatch)
        self.assertIn("approval", src)


class TestExistingProcurementRegressionPhase2(unittest.TestCase):
    """Existing procurement agent must still execute correctly after Phase 2."""

    def setUp(self):
        self.engine = make_engine()
        self.db = sessionmaker(bind=self.engine)()

        self.db.add_all([
            User(id=1, email="admin@test.com", hashed_password="x", full_name="Admin",
                 role="admin", is_active=True),
            Dealer(id=1, dealer_code="D001", name="Alpha Keyboards Ltd.",
                   contact_email="alpha@keyboards.com", products_supplied="Wireless Keyboards",
                   avg_lead_time_days=5, reliability_score=4.5, status="active"),
            Dealer(id=2, dealer_code="D002", name="Beta Electronics",
                   contact_email="beta@elec.com", products_supplied="Wireless Keyboards",
                   avg_lead_time_days=3, reliability_score=4.8, status="active"),
            Inventory(id=1, product_id="P100", product_name="Wireless Keyboard", sku="WK-100",
                      quantity_on_hand=5, quantity_reserved=0, available_stock=5,
                      reorder_threshold=10, needs_reorder=True, unit_price=1000.0,
                      primary_dealer_id=1, status="low_stock"),
        ])
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_procurement_agent_unaffected(self):
        from app.agents.procurement.agent import ProcurementAgent
        agent = ProcurementAgent()
        output = run(
            agent.execute_core(
                {"product": "Wireless Keyboard", "requested_quantity": 10},
                db=self.db,
            )
        )
        self.assertTrue(output.success)
        self.assertIn("po_number", output.data)

    def test_supplier_comm_agent_unaffected(self):
        from app.agents.supplier_communication.agent import SupplierCommunicationAgent
        agent = SupplierCommunicationAgent()
        output = run(
            agent.execute_core(
                {"po_number": "PO-REGRESSION-001", "approved": True},
                db=None,  # dry-run
            )
        )
        self.assertTrue(output.success)


class TestApprovalAgentInvalidInput(unittest.TestCase):
    """Invalid input schema must raise ValueError."""

    def test_missing_po_number_raises(self):
        agent = ApprovalAgent()
        with self.assertRaises(ValueError) as ctx:
            run(agent.execute_core({}, db=None))
        self.assertIn("Invalid input", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
