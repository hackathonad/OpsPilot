from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.base_agent import AgentOutput
from app.agents.customer_response.schemas import (
    SITUATION_LOW_STOCK,
    SITUATION_OUT_OF_STOCK,
    SITUATION_RESERVATION_CONFIRMED,
    SITUATION_RESTOCKING,
    SITUATION_ORDER_UPDATE,
)
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.agents.supervisor.dispatcher import AgentDispatcher
from app.agents.supervisor.failure_manager import FailureManager
from app.agents.supervisor.retry_manager import RetryManager
from app.agents.supervisor.state_machine import WorkflowState, WorkflowStateMachine
from app.agents.supervisor.summary_service import WorkflowSummaryService
from app.core.logging import logger
from app.models.agent_execution import AgentExecution
from app.models.customer_email import CustomerEmail
from app.models.workflow_log import WorkflowLog


class WorkflowCoordinator:
    def __init__(
        self,
        db: Session,
        retry_manager: Optional[RetryManager] = None,
    ):
        self.db = db
        self.retry_manager = retry_manager or RetryManager()

    async def run_customer_order_workflow(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        workflow_log = self._create_workflow(payload)
        dispatcher = AgentDispatcher(self.db, workflow_log.id)
        self._link_supervisor_execution(workflow_log.id)

        try:
            self._transition(workflow_log, WorkflowState.RUNNING, "Workflow accepted by Supervisor.")

            cia_output = await self._dispatch_with_retry(
                dispatcher,
                "customer_intelligence",
                {
                    "body": payload["body"],
                    "sender_name": payload.get("sender_name"),
                    "sender_email": payload.get("sender_email"),
                    "subject": payload.get("subject"),
                    "email_id": workflow_log.customer_email_id,
                },
                workflow_log,
            )
            if not cia_output.success:
                raise RuntimeError(cia_output.error or "Customer Intelligence Agent failed")

            cia_data = cia_output.data
            products = cia_data.get("products", [])
            quantities = cia_data.get("quantities", [])
            self._update_customer_email(workflow_log.customer_email_id, cia_data)
            self._record_decision(
                workflow_log,
                "Customer Intelligence completed. Routing decision prepared.",
                current_agent="Customer Intelligence Agent",
            )

            if not products:
                await self._send_customer_response(
                    dispatcher,
                    workflow_log,
                    payload,
                    inventory_data={},
                    procurement_data=None,
                    situation=SITUATION_ORDER_UPDATE,
                    expected_delivery="Our team will follow up shortly",
                )
                return self._complete(workflow_log)

            inv_output = await self._dispatch_with_retry(
                dispatcher,
                "inventory",
                {
                    "products": products,
                    "quantities": quantities,
                    "workflow_log_id": workflow_log.id,
                    "customer_name": payload.get("sender_name"),
                    "email": payload.get("sender_email"),
                },
                workflow_log,
            )
            if not inv_output.success:
                raise RuntimeError(inv_output.error or "Inventory Agent failed")

            inv_data = inv_output.data
            self._record_decision(
                workflow_log,
                "Inventory completed. Supervisor evaluating procurement requirement.",
                current_agent="Inventory Agent",
            )

            procurement_data = None
            supplier_data = None
            if inv_data.get("requires_procurement", False):
                proc_output = await self._dispatch_with_retry(
                    dispatcher,
                    "procurement",
                    {
                        "product": inv_data.get("product"),
                        "requested_quantity": inv_data.get("requested_quantity"),
                        "workflow_log_id": workflow_log.id,
                        "email": payload.get("sender_email"),
                        "customer_name": payload.get("sender_name"),
                    },
                    workflow_log,
                )
                if not proc_output.success:
                    raise RuntimeError(proc_output.error or "Procurement Agent failed")

                procurement_data = proc_output.data
                self._record_decision(
                    workflow_log,
                    "Procurement completed. Routing to Approval Agent.",
                    current_agent="Procurement Agent",
                )
                self._transition(
                    workflow_log,
                    WorkflowState.WAITING,
                    "Purchase order created — awaiting Approval Agent decision.",
                )

                # ── Approval Agent ────────────────────────────────────────────
                approval_output = await self._dispatch_with_retry(
                    dispatcher,
                    "approval",
                    {
                        "po_number": procurement_data.get("po_number"),
                        "workflow_log_id": workflow_log.id,
                    },
                    workflow_log,
                )
                approval_data = approval_output.data
                approval_decision = approval_data.get("decision", "rejected")

                self._record_decision(
                    workflow_log,
                    f"Approval Agent decision: {approval_decision.upper()}.",
                    current_agent="Approval Agent",
                )
                self._transition(
                    workflow_log,
                    WorkflowState.RUNNING,
                    f"Approval decision received: {approval_decision}.",
                )

                if approval_decision == "approved":
                    # ── Supplier Communication Agent ──────────────────────────
                    supplier_output = await self._dispatch_with_retry(
                        dispatcher,
                        "supplier_communication",
                        {
                            "po_number": procurement_data.get("po_number"),
                            "supplier_email": procurement_data.get("supplier_email"),
                            "drafted_email": procurement_data.get("drafted_email"),
                            "approved": True,
                        },
                        workflow_log,
                    )
                    supplier_data = supplier_output.data
                    # Workflow is already RUNNING — just record the decision milestone
                    self._record_decision(
                        workflow_log,
                        "Supplier Communication Agent completed — proceeding to customer notification.",
                        current_agent="Supplier Communication Agent",
                    )
                elif approval_decision == "pending_manual_review":
                    supplier_data = {
                        "status": "pending_manual_review",
                        "notes": "PO escalated to manual review — supplier email not yet sent.",
                    }
                    self._transition(
                        workflow_log,
                        WorkflowState.WAITING,
                        "PO awaiting manual approval — customer will be notified of delay.",
                    )
                    self._transition(
                        workflow_log,
                        WorkflowState.RUNNING,
                        "Proceeding to customer response while manual approval is pending.",
                    )
                else:
                    # REJECTED — no supplier communication; inform customer
                    supplier_data = {
                        "status": "rejected",
                        "notes": f"PO rejected by Approval Agent: {approval_data.get('reason')}",
                    }


            situation = self._resolve_customer_situation(inv_data, procurement_data)
            expected_delivery = self._resolve_expected_delivery(situation, procurement_data)
            await self._send_customer_response(
                dispatcher,
                workflow_log,
                payload,
                inventory_data=inv_data,
                procurement_data=procurement_data,
                situation=situation,
                expected_delivery=expected_delivery,
            )
            self._record_decision(
                workflow_log,
                "Customer Response completed. Supervisor closing workflow.",
                current_agent="Customer Response Agent",
            )
            result = self._complete(workflow_log)
            result["supplier_communication"] = supplier_data
            return result

        except Exception as exc:
            logger.error(f"[WorkflowCoordinator] Workflow #{workflow_log.id} failed: {exc}")
            FailureManager.record_failure(
                self.db,
                workflow_log,
                current_agent=self._latest_agent_name(workflow_log.id),
                error=exc,
                retry_count=self._retry_count(workflow_log),
            )
            summary = WorkflowSummaryService.build_summary(self.db, workflow_log)
            return {
                "status": "failed",
                "workflow_log_id": workflow_log.id,
                "error": str(exc),
                "summary": summary,
            }

    def _create_workflow(self, payload: Dict[str, Any]) -> WorkflowLog:
        email_record = CustomerEmail(
            sender=payload.get("sender_email") or "customer@example.com",
            recipient="inbox@opspilot.ai",
            subject=payload.get("subject") or "Order Request",
            body=payload["body"],
            status="unread",
            priority="medium",
        )
        self.db.add(email_record)
        self.db.commit()
        self.db.refresh(email_record)

        workflow_log = WorkflowLog(
            workflow_name="Customer Order Intake Workflow",
            status=WorkflowState.CREATED.value,
            trigger_type="email",
            customer_email_id=email_record.id,
            logs=[],
        )
        self.db.add(workflow_log)
        self.db.commit()
        self.db.refresh(workflow_log)

        WorkflowEventLogger.log_event(
            self.db,
            workflow_log.id,
            "SUPERVISOR_WORKFLOW_CREATED",
            f"Workflow created for incoming email from {email_record.sender}.",
        )
        return workflow_log

    def _link_supervisor_execution(self, workflow_log_id: int) -> None:
        execution = (
            self.db.query(AgentExecution)
            .filter(
                AgentExecution.agent_type == "supervisor",
                AgentExecution.status == "started",
            )
            .order_by(AgentExecution.created_at.desc())
            .first()
        )
        if execution:
            execution.workflow_log_id = workflow_log_id
            self.db.add(execution)
            self.db.commit()

    def _transition(
        self,
        workflow_log: WorkflowLog,
        target: WorkflowState,
        message: str,
    ) -> None:
        current = WorkflowState(workflow_log.status)
        workflow_log.status = WorkflowStateMachine.transition(current, target).value
        self.db.add(workflow_log)
        self.db.commit()
        WorkflowEventLogger.log_event(
            self.db,
            workflow_log.id,
            "SUPERVISOR_STATE_CHANGED",
            f"CurrentState={workflow_log.status}. {message}",
        )

    async def _dispatch_with_retry(
        self,
        dispatcher: AgentDispatcher,
        agent_type: str,
        input_data: Dict[str, Any],
        workflow_log: WorkflowLog,
    ) -> AgentOutput:
        def on_retry(retry_count: int, exc: Exception) -> None:
            if workflow_log.status != WorkflowState.RETRYING.value:
                self._transition(
                    workflow_log,
                    WorkflowState.RETRYING,
                    f"Retrying agent_type={agent_type} after failure: {exc}",
                )
            WorkflowEventLogger.log_event(
                self.db,
                workflow_log.id,
                "SUPERVISOR_RETRY",
                f"Agent={agent_type}. RetryCount={retry_count}. Error={exc}",
            )

        async def operation() -> AgentOutput:
            if workflow_log.status == WorkflowState.RETRYING.value:
                self._transition(
                    workflow_log,
                    WorkflowState.RUNNING,
                    f"Retry attempt for agent_type={agent_type} is running.",
                )
            return await dispatcher.dispatch(agent_type, input_data)

        return await self.retry_manager.run(agent_type, operation, on_retry=on_retry)

    def _update_customer_email(self, email_id: Optional[int], cia_data: Dict[str, Any]) -> None:
        if not email_id:
            return
        email_record = self.db.query(CustomerEmail).filter(CustomerEmail.id == email_id).first()
        if not email_record:
            return
        email_record.priority = cia_data.get("priority", "medium")
        email_record.status = "processed"
        self.db.add(email_record)
        self.db.commit()

    async def _send_customer_response(
        self,
        dispatcher: AgentDispatcher,
        workflow_log: WorkflowLog,
        payload: Dict[str, Any],
        *,
        inventory_data: Dict[str, Any],
        procurement_data: Optional[Dict[str, Any]],
        situation: str,
        expected_delivery: str,
    ) -> AgentOutput:
        response_output = await self._dispatch_with_retry(
            dispatcher,
            "customer_response",
            {
                "customer_name": payload.get("sender_name") or "Unknown Customer",
                "customer_email": payload.get("sender_email") or "customer@example.com",
                "product": inventory_data.get("product"),
                "quantity": inventory_data.get("requested_quantity"),
                "available_quantity": inventory_data.get("available_quantity"),
                "expected_delivery": expected_delivery,
                "situation": situation,
                "inventory_data": inventory_data,
                "procurement_data": procurement_data,
                "workflow_log_id": workflow_log.id,
            },
            workflow_log,
        )
        if not response_output.success:
            raise RuntimeError(response_output.error or "Customer Response Agent failed")
        return response_output

    def _resolve_customer_situation(
        self,
        inventory_data: Dict[str, Any],
        procurement_data: Optional[Dict[str, Any]],
    ) -> str:
        if procurement_data:
            return SITUATION_RESTOCKING
        status = inventory_data.get("status")
        if status == "AVAILABLE":
            return SITUATION_RESERVATION_CONFIRMED
        if status == "LOW_STOCK":
            return SITUATION_LOW_STOCK
        if status == "OUT_OF_STOCK":
            return SITUATION_OUT_OF_STOCK
        return SITUATION_ORDER_UPDATE

    def _resolve_expected_delivery(
        self,
        situation: str,
        procurement_data: Optional[Dict[str, Any]],
    ) -> str:
        if situation == SITUATION_RESTOCKING and procurement_data:
            expected = procurement_data.get("expected_delivery")
            return expected[:10] if expected else "5-7 business days"
        if situation == SITUATION_OUT_OF_STOCK:
            return "7-10 business days"
        if situation == SITUATION_LOW_STOCK:
            return "3-5 business days"
        return "2-3 business days"

    def _record_decision(
        self,
        workflow_log: WorkflowLog,
        message: str,
        *,
        current_agent: str,
    ) -> None:
        WorkflowEventLogger.log_event(
            self.db,
            workflow_log.id,
            "SUPERVISOR_DECISION",
            f"CurrentState={workflow_log.status}. CurrentAgent={current_agent}. {message}",
        )

    def _complete(self, workflow_log: WorkflowLog) -> Dict[str, Any]:
        self._transition(
            workflow_log,
            WorkflowState.COMPLETED,
            "Workflow completed by Supervisor.",
        )
        workflow_log.completed_at = datetime.utcnow()
        self.db.add(workflow_log)
        self.db.commit()
        summary = WorkflowSummaryService.build_summary(self.db, workflow_log)
        return {
            "status": "success",
            "workflow_log_id": workflow_log.id,
            "summary": summary,
        }

    def _latest_agent_name(self, workflow_log_id: int) -> Optional[str]:
        latest = (
            self.db.query(AgentExecution)
            .filter(AgentExecution.workflow_log_id == workflow_log_id)
            .order_by(AgentExecution.created_at.desc())
            .first()
        )
        return latest.agent_name if latest else None

    def _retry_count(self, workflow_log: WorkflowLog) -> int:
        return sum(
            1 for entry in (workflow_log.logs or [])
            if entry.get("event") == "SUPERVISOR_RETRY"
        )
