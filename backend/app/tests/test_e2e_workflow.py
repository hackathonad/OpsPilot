"""
End-to-End Workflow Integration Test
=====================================
Tests the complete autonomous 7-agent chain:

  Customer Email → Customer Intelligence → Inventory → Procurement
                → Approval → Supplier Communication → Customer Response
                → Workflow Complete

Strategy
--------
The LLM layer (Groq / OpenRouter) is patched at the lowest level so the
test runs entirely offline and deterministically.  All other logic —
state machine transitions, DB writes, AgentExecution records, WorkflowLog
events — exercises the real production code path.

Test Matrix
-----------
Scenario A — LOW STOCK path (qty > available_stock → full 7-agent chain)
Scenario B — IN STOCK path (qty ≤ available_stock → CIA → Inventory → CustomerResponse)

Both scenarios verify:
    • WorkflowLog.status == "completed"
    • WorkflowLog.completed_at is not None
    • AgentExecution records exist for every expected agent
    • All AgentExecution records have status == "completed"
    • WorkflowLog.logs contains SUPERVISOR_STATE_CHANGED entries
    • WorkflowSummaryService.build_monitor_view() returns the expected chain
    • Dashboard stats reflect the completed workflow
"""
import asyncio
import unittest
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ── Models ────────────────────────────────────────────────────────────────────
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

# ── Services ──────────────────────────────────────────────────────────────────
from app.agents.supervisor.coordinator import WorkflowCoordinator
from app.agents.supervisor.summary_service import WorkflowSummaryService
from app.agents.supervisor.state_machine import WorkflowState


# ── Helpers ───────────────────────────────────────────────────────────────────

def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


def make_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)()


def _make_llm_mock():
    """Returns a mock LLM that emits valid CIA JSON for any prompt."""
    mock = MagicMock()
    mock.provider_name = "mock"
    cia_json = (
        '{"products": ["Wireless Keyboard"], "quantities": [20], '
        '"intents": ["Bulk Purchase"], "priority": "high", '
        '"summary": "Customer wants 20 wireless keyboards.", '
        '"recommended_action": "Check inventory"}'
    )
    resp = MagicMock()
    resp.text = cia_json
    mock.complete = AsyncMock(return_value=resp)
    return mock


def _seed_db(db, stock_qty: int):
    """Insert minimum required rows for a full workflow run."""
    db.add(User(
        id=1, email="admin@opspilot.ai", hashed_password="x",
        full_name="Admin", role="admin", is_active=True,
    ))
    db.add(Dealer(
        id=1, dealer_code="D001", name="Alpha Keyboards Ltd.",
        contact_email="alpha@keyboards.com",
        products_supplied="Wireless Keyboards",
        avg_lead_time_days=5, reliability_score=4.5, status="active",
    ))
    db.add(Dealer(
        id=2, dealer_code="D002", name="Beta Electronics",
        contact_email="beta@elec.com",
        products_supplied="Wireless Keyboards",
        avg_lead_time_days=3, reliability_score=4.8, status="active",
    ))
    db.add(Inventory(
        id=1,
        product_id="P100",
        product_name="Wireless Keyboard",
        sku="WK-100",
        quantity_on_hand=stock_qty,
        quantity_reserved=0,
        available_stock=stock_qty,
        reorder_threshold=10,
        needs_reorder=stock_qty < 10,
        unit_price=1000.0,
        primary_dealer_id=1,
        status="low_stock" if stock_qty < 10 else "available",
    ))
    # Response templates for all five situations (CustomerResponseAgent looks
    # them up by situation key)
    for situation, name in [
        ("restocking", "Restocking Notice"),
        ("reservation_confirmed", "Reservation Confirmed"),
        ("low_stock", "Low Stock Alert"),
        ("out_of_stock", "Out of Stock"),
        ("order_update", "Order Update"),
    ]:
        db.add(ResponseTemplate(
            situation=situation,
            name=name,
            subject_template=f"Update on your order",
            body_template=f"Dear {{customer_name}}, your order for {{product}} is being processed.",
            is_active=True,
        ))
    db.commit()


def _run_workflow(db) -> Dict[str, Any]:
    """Run the full Supervisor workflow with a mocked LLM provider."""
    llm = _make_llm_mock()
    with patch("app.agents.base_agent.get_llm_provider", return_value=llm):
        with patch("app.llm.get_llm_provider", return_value=llm):
            coordinator = WorkflowCoordinator(db=db)
            return run(coordinator.run_customer_order_workflow({
                "body": (
                    "Hi, I'd like to order 20 units of Wireless Keyboard. "
                    "Please confirm availability and delivery timeline."
                ),
                "sender_name": "Alice Johnson",
                "sender_email": "alice@acme.com",
                "subject": "Bulk Order Request — Wireless Keyboards",
            }))


# ══════════════════════════════════════════════════════════════════════════════
# Scenario A — LOW STOCK (qty requested > available_stock → full 7-agent chain)
# ══════════════════════════════════════════════════════════════════════════════

class TestE2EFullChain(unittest.TestCase):
    """
    Full chain: CIA → Inventory → Procurement → Approval
                → Supplier Communication → Customer Response → COMPLETED.
    Stock=3, Request=20 → forces procurement path.
    """

    @classmethod
    def setUpClass(cls):
        """Run the workflow once; all test methods share the result."""
        cls.db = make_db()
        _seed_db(cls.db, stock_qty=3)
        cls.result = _run_workflow(cls.db)
        cls.wf_id = cls.result.get("workflow_log_id")
        cls.wf = cls.db.query(WorkflowLog).filter(
            WorkflowLog.id == cls.wf_id
        ).first()
        cls.executions = (
            cls.db.query(AgentExecution)
            .filter(AgentExecution.workflow_log_id == cls.wf_id)
            .order_by(AgentExecution.created_at.asc())
            .all()
        )
        cls.exec_types = [e.agent_type for e in cls.executions]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    # ── Top-level result ──────────────────────────────────────────────────────

    def test_01_workflow_returns_success_status(self):
        self.assertEqual(self.result.get("status"), "success",
                         f"Result was: {self.result}")

    def test_02_workflow_log_id_present(self):
        self.assertIsNotNone(self.wf_id)

    # ── WorkflowLog state ─────────────────────────────────────────────────────

    def test_03_workflow_log_status_completed(self):
        self.assertEqual(self.wf.status, WorkflowState.COMPLETED.value)

    def test_04_workflow_log_completed_at_set(self):
        self.assertIsNotNone(self.wf.completed_at)

    def test_05_workflow_log_has_events(self):
        self.assertGreater(len(self.wf.logs or []), 0)

    def test_06_workflow_log_has_state_changed_events(self):
        events = [e["event"] for e in (self.wf.logs or [])]
        self.assertIn("SUPERVISOR_STATE_CHANGED", events)

    def test_07_workflow_log_has_created_event(self):
        events = [e["event"] for e in (self.wf.logs or [])]
        self.assertIn("SUPERVISOR_WORKFLOW_CREATED", events)

    def test_08_workflow_log_no_unhandled_failures(self):
        failure_events = [
            e for e in (self.wf.logs or [])
            if "WORKFLOW_FAILED" in str(e.get("event", ""))
        ]
        self.assertEqual(failure_events, [])

    # ── AgentExecution records ────────────────────────────────────────────────

    def test_09_agent_executions_exist(self):
        self.assertGreater(len(self.executions), 0)

    def test_10_all_executions_completed(self):
        not_done = [e for e in self.executions if e.status != "completed"]
        self.assertEqual(not_done, [],
                         f"Non-completed: {[(e.agent_type, e.status) for e in not_done]}")

    def test_11_customer_intelligence_ran(self):
        self.assertIn("customer_intelligence", self.exec_types)

    def test_12_inventory_agent_ran(self):
        self.assertIn("inventory", self.exec_types)

    def test_13_procurement_agent_ran(self):
        self.assertIn("procurement", self.exec_types)

    def test_14_approval_agent_ran(self):
        self.assertIn("approval", self.exec_types)

    def test_15_supplier_communication_ran(self):
        self.assertIn("supplier_communication", self.exec_types)

    def test_16_customer_response_ran(self):
        self.assertIn("customer_response", self.exec_types)

    def test_17_all_executions_have_timing(self):
        missing = [e for e in self.executions if e.execution_time_ms is None]
        self.assertEqual(missing, [],
                         f"Missing timing: {[e.agent_type for e in missing]}")

    # ── Business state checks ─────────────────────────────────────────────────

    def test_18_purchase_order_auto_approved(self):
        # Cost=20 units × ₹1000 = ₹20k < ₹50k threshold → auto-approved
        # The Supplier Communication Agent may further advance status to 'sent'
        po = self.db.query(PurchaseOrder).filter(
            PurchaseOrder.status.in_(["approved", "sent"])
        ).first()
        self.assertIsNotNone(po, "Expected an auto-approved (or sent) PO in DB")

    def test_19_approval_record_exists_and_approved(self):
        approval = self.db.query(Approval).first()
        self.assertIsNotNone(approval)
        self.assertEqual(approval.status, "approved")

    def test_20_customer_email_processed(self):
        email = self.db.query(CustomerEmail).first()
        self.assertIsNotNone(email)
        self.assertEqual(email.status, "processed")

    # ── WorkflowSummaryService ────────────────────────────────────────────────

    def test_21_summary_state_completed(self):
        summary = WorkflowSummaryService.build_summary(self.db, self.wf)
        self.assertEqual(summary["current_state"], "completed")

    def test_22_summary_has_agent_executions(self):
        summary = WorkflowSummaryService.build_summary(self.db, self.wf)
        self.assertGreater(len(summary["agent_executions"]), 0)

    def test_23_summary_elapsed_time_nonneg(self):
        summary = WorkflowSummaryService.build_summary(self.db, self.wf)
        self.assertGreaterEqual(summary["elapsed_time_ms"], 0)

    def test_24_summary_retry_count_zero(self):
        summary = WorkflowSummaryService.build_summary(self.db, self.wf)
        self.assertEqual(summary["retry_count"], 0)

    # ── Workflow Monitor view ─────────────────────────────────────────────────

    @classmethod
    def _monitor(cls):
        if not hasattr(cls, "_monitor_cache"):
            cls._monitor_cache = WorkflowSummaryService.build_monitor_view(
                cls.db, cls.wf
            )
        return cls._monitor_cache

    def test_25_monitor_has_workflow_id(self):
        self.assertIn("workflow_id", self._monitor())

    def test_26_monitor_state_completed(self):
        self.assertEqual(self._monitor()["current_state"], "completed")

    def test_27_monitor_execution_chain_has_6_steps(self):
        chain = self._monitor()["execution_chain"]
        self.assertEqual(len(chain), 6)

    def test_28_monitor_chain_correct_order(self):
        types = [c["agent_type"] for c in self._monitor()["execution_chain"]]
        self.assertEqual(types, [
            "customer_intelligence", "inventory", "procurement",
            "approval", "supplier_communication", "customer_response",
        ])

    def test_29_monitor_cia_completed(self):
        step = next(c for c in self._monitor()["execution_chain"]
                    if c["agent_type"] == "customer_intelligence")
        self.assertEqual(step["status"], "completed")

    def test_30_monitor_procurement_completed(self):
        step = next(c for c in self._monitor()["execution_chain"]
                    if c["agent_type"] == "procurement")
        self.assertEqual(step["status"], "completed")

    def test_31_monitor_approval_completed(self):
        step = next(c for c in self._monitor()["execution_chain"]
                    if c["agent_type"] == "approval")
        self.assertEqual(step["status"], "completed")

    def test_32_monitor_supplier_comm_completed(self):
        step = next(c for c in self._monitor()["execution_chain"]
                    if c["agent_type"] == "supplier_communication")
        self.assertEqual(step["status"], "completed")

    def test_33_monitor_customer_response_completed(self):
        step = next(c for c in self._monitor()["execution_chain"]
                    if c["agent_type"] == "customer_response")
        self.assertEqual(step["status"], "completed")

    def test_34_monitor_has_event_log(self):
        self.assertGreater(len(self._monitor()["event_log"]), 0)

    def test_35_monitor_elapsed_nonneg(self):
        self.assertGreaterEqual(self._monitor()["elapsed_time_ms"], 0)

    def test_36_monitor_retry_count_zero(self):
        self.assertEqual(self._monitor()["retry_count"], 0)

    def test_37_monitor_failure_count_zero(self):
        self.assertEqual(self._monitor()["failure_count"], 0)

    def test_38_monitor_steps_are_sequential(self):
        steps = [c["step"] for c in self._monitor()["execution_chain"]]
        self.assertEqual(steps, list(range(1, 7)))

    def test_39_monitor_completed_steps_have_timing(self):
        done = [c for c in self._monitor()["execution_chain"]
                if c["status"] == "completed"]
        self.assertTrue(any(c["execution_time_ms"] is not None for c in done))

    # ── Dashboard stats ───────────────────────────────────────────────────────

    @classmethod
    def _dashboard(cls):
        if not hasattr(cls, "_dash_cache"):
            cls._dash_cache = WorkflowSummaryService.get_dashboard_stats(cls.db)
        return cls._dash_cache

    def test_40_dashboard_total_agents(self):
        self.assertGreaterEqual(self._dashboard()["workforce"]["total_agents"], 6)

    def test_41_dashboard_total_wf_incremented(self):
        self.assertGreaterEqual(self._dashboard()["workflows"]["total_all_time"], 1)

    def test_42_dashboard_completed_today_incremented(self):
        self.assertGreaterEqual(self._dashboard()["workflows"]["completed_today"], 1)

    def test_43_dashboard_no_running_workflows(self):
        self.assertEqual(self._dashboard()["workflows"]["running"], 0)

    def test_44_dashboard_performance_keys_present(self):
        perf = self._dashboard()["performance"]
        for key in ("avg_execution_time_ms", "avg_tokens_per_workflow", "total_tokens_used"):
            self.assertIn(key, perf)

    def test_45_dashboard_agent_health_not_empty(self):
        self.assertGreater(len(self._dashboard()["agent_health"]), 0)

    def test_46_dashboard_approval_in_agent_health(self):
        types = [h["agent_type"] for h in self._dashboard()["agent_health"]]
        self.assertIn("approval", types)

    def test_47_dashboard_procurement_success_rate_one(self):
        proc = next(
            (h for h in self._dashboard()["agent_health"]
             if h["agent_type"] == "procurement"), None
        )
        self.assertIsNotNone(proc)
        self.assertEqual(proc["success_rate"], 1.0)


# ══════════════════════════════════════════════════════════════════════════════
# Scenario B — IN STOCK (stock=50, request=20 → no procurement)
# ══════════════════════════════════════════════════════════════════════════════

class TestE2EInStockPath(unittest.TestCase):
    """
    In-stock path: CIA → Inventory (reserve) → Customer Response → COMPLETED.
    Procurement, Approval, Supplier Communication must NOT be triggered.
    """

    @classmethod
    def setUpClass(cls):
        cls.db = make_db()
        _seed_db(cls.db, stock_qty=50)
        cls.result = _run_workflow(cls.db)
        cls.wf_id = cls.result.get("workflow_log_id")
        cls.wf = cls.db.query(WorkflowLog).filter(
            WorkflowLog.id == cls.wf_id
        ).first()
        cls.exec_types = [
            e.agent_type
            for e in cls.db.query(AgentExecution)
            .filter(AgentExecution.workflow_log_id == cls.wf_id)
            .all()
        ]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_workflow_success(self):
        self.assertEqual(self.result.get("status"), "success")

    def test_02_workflow_log_completed(self):
        self.assertEqual(self.wf.status, "completed")

    def test_03_no_procurement_triggered(self):
        self.assertNotIn("procurement", self.exec_types,
                         "Procurement should not run when stock is sufficient")

    def test_04_no_approval_triggered(self):
        self.assertNotIn("approval", self.exec_types,
                         "Approval should not run in the in-stock path")

    def test_05_no_supplier_comm_triggered(self):
        self.assertNotIn("supplier_communication", self.exec_types,
                         "Supplier Communication should not run in the in-stock path")

    def test_06_customer_response_did_execute(self):
        self.assertIn("customer_response", self.exec_types)

    def test_07_inventory_reserved_stock(self):
        inv = self.db.query(Inventory).filter(Inventory.id == 1).first()
        self.assertGreater(inv.quantity_reserved, 0)

    def test_08_monitor_procurement_step_pending(self):
        monitor = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        proc = next(c for c in monitor["execution_chain"]
                    if c["agent_type"] == "procurement")
        self.assertIn(proc["status"], ("pending", "skipped"))

    def test_09_monitor_approval_step_pending(self):
        monitor = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        appr = next(c for c in monitor["execution_chain"]
                    if c["agent_type"] == "approval")
        self.assertIn(appr["status"], ("pending", "skipped"))

    def test_10_workflow_log_no_approval_events(self):
        approval_events = [
            e for e in (self.wf.logs or [])
            if "APPROVAL" in str(e.get("event", "")).upper()
        ]
        self.assertEqual(approval_events, [])


# ══════════════════════════════════════════════════════════════════════════════
# Dashboard with no data
# ══════════════════════════════════════════════════════════════════════════════

class TestDashboardEmpty(unittest.TestCase):
    """Dashboard must return well-formed zero-values when no workflows have run."""

    def setUp(self):
        self.db = make_db()
        self.db.add(User(id=1, email="a@b.com", hashed_password="x",
                         full_name="A", role="admin", is_active=True))
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_structure_present(self):
        d = WorkflowSummaryService.get_dashboard_stats(self.db)
        for key in ("workforce", "workflows", "performance", "agent_health"):
            self.assertIn(key, d)

    def test_totals_zero(self):
        d = WorkflowSummaryService.get_dashboard_stats(self.db)
        wf = d["workflows"]
        self.assertEqual(wf["total_all_time"], 0)
        self.assertEqual(wf["running"], 0)
        self.assertEqual(wf["completed_today"], 0)
        self.assertEqual(wf["failed_today"], 0)

    def test_agent_health_empty_list(self):
        d = WorkflowSummaryService.get_dashboard_stats(self.db)
        self.assertIsInstance(d["agent_health"], list)

    def test_total_agents_matches_display_names(self):
        d = WorkflowSummaryService.get_dashboard_stats(self.db)
        self.assertEqual(d["workforce"]["total_agents"],
                         len(WorkflowSummaryService.AGENT_DISPLAY_NAMES))


# ══════════════════════════════════════════════════════════════════════════════
# Monitor view with no executions yet
# ══════════════════════════════════════════════════════════════════════════════

class TestMonitorViewEmptyWorkflow(unittest.TestCase):
    """Monitor view must gracefully handle a workflow with no executions."""

    def setUp(self):
        self.db = make_db()
        self.db.add(User(id=1, email="a@b.com", hashed_password="x",
                         full_name="A", role="admin", is_active=True))
        self.wf = WorkflowLog(
            workflow_name="Test Workflow",
            status="running",
            trigger_type="manual",
            logs=[],
        )
        self.db.add(self.wf)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_returns_dict(self):
        result = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        self.assertIsInstance(result, dict)

    def test_chain_has_six_steps(self):
        result = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        self.assertEqual(len(result["execution_chain"]), 6)

    def test_all_steps_pending(self):
        result = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        for step in result["execution_chain"]:
            self.assertIn(step["status"], ("pending", "skipped", "running"))

    def test_current_agent_none(self):
        result = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        self.assertIsNone(result["current_agent"])

    def test_retry_count_zero(self):
        result = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        self.assertEqual(result["retry_count"], 0)

    def test_has_started_at(self):
        result = WorkflowSummaryService.build_monitor_view(self.db, self.wf)
        self.assertIsNotNone(result["started_at"])


# ══════════════════════════════════════════════════════════════════════════════
# Agent Chain Invariants
# ══════════════════════════════════════════════════════════════════════════════

class TestAgentChainInvariants(unittest.TestCase):
    """AGENT_CHAIN and AGENT_DISPLAY_NAMES must remain consistent."""

    def test_chain_has_six_steps(self):
        self.assertEqual(len(WorkflowSummaryService.AGENT_CHAIN), 6)

    def test_chain_order(self):
        self.assertEqual(WorkflowSummaryService.AGENT_CHAIN, [
            "customer_intelligence", "inventory", "procurement",
            "approval", "supplier_communication", "customer_response",
        ])

    def test_all_chain_agents_in_display_names(self):
        names = WorkflowSummaryService.AGENT_DISPLAY_NAMES
        for agent_type in WorkflowSummaryService.AGENT_CHAIN:
            self.assertIn(agent_type, names)

    def test_supervisor_in_display_names(self):
        self.assertIn("supervisor", WorkflowSummaryService.AGENT_DISPLAY_NAMES)

    def test_approval_in_display_names(self):
        self.assertIn("approval", WorkflowSummaryService.AGENT_DISPLAY_NAMES)

    def test_supplier_comm_in_display_names(self):
        self.assertIn("supplier_communication",
                      WorkflowSummaryService.AGENT_DISPLAY_NAMES)


if __name__ == "__main__":
    unittest.main()
