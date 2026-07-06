from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.procurement.schemas import ProcurementAgentInput
from app.agents.procurement.supplier_selection import SupplierSelectionService
from app.agents.procurement.purchase_order_service import PurchaseOrderService
from app.agents.procurement.approval_service import ApprovalService
from app.agents.inventory.stock_helpers import find_inventory_item
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.models.agent_execution import AgentExecution
from app.llm import LLMMessage
from app.core.config import settings
from app.core.logging import logger


class ProcurementAgent(BaseAgent):
    """
    Procurement Agent — deterministic supplier selection and PO generation,
    coupled with LLM email drafting and approval workflow initiation.
    """

    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Procurement Agent",
            role="Procurement Specialist",
            description=(
                "Deterministic agent that ranks suppliers, creates purchase orders, "
                "drafts professional email copy using an LLM, and submits approvals."
            ),
            agent_type="procurement",
            version="1.0.0",
            next_agent=None,  # Human-in-the-loop approvals step
            supported_intents=["Bulk Purchase", "Stock Availability"],
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        """
        Core execution logic:
        1. Resolve product, quantity, and workflow context.
        2. Perform supplier ranking and selection.
        3. Compose a professional email draft using the LLM.
        4. Generate the Purchase Order and associate it with line items.
        5. Submit an Approval request and transition state to pending_approval.
        """
        # Parse inputs
        try:
            payload = ProcurementAgentInput(**input_data)
        except Exception as e:
            raise ValueError(f"Invalid input for Procurement Agent: {e}")

        workflow_log_id = payload.workflow_log_id

        # Associate this agent execution with the parent WorkflowLog
        if db and workflow_log_id:
            try:
                latest_exec = (
                    db.query(AgentExecution)
                    .filter(
                        AgentExecution.agent_type == "procurement",
                        AgentExecution.status == "started",
                    )
                    .order_by(AgentExecution.created_at.desc())
                    .first()
                )
                if latest_exec:
                    latest_exec.workflow_log_id = workflow_log_id
                    db.add(latest_exec)
                    db.commit()
            except Exception as e:
                logger.error(f"[ProcurementAgent] Failed to link execution to workflow log: {e}")

        # Log start
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "PROCUREMENT_STARTED",
            f"Procurement workflow initiated for product '{payload.product}' (qty: {payload.requested_quantity}).",
        )

        if not db:
            # Dry run / testing context
            mock_data = {
                "po_number": "PO-TEST-0001",
                "supplier_name": "Test Supplier Co.",
                "supplier_email": "test@supplier.com",
                "requested_quantity": payload.requested_quantity,
                "estimated_cost": 1000.0,
                "expected_delivery": "2026-07-12T12:00:00",
                "priority": "medium",
                "status": "pending_approval",
                "drafted_email": "Dear Supplier,\n\nPlease supply the requested items...",
            }
            return AgentOutput(
                success=True,
                data=mock_data,
                confidence=1.0,
                next_agent=None,
            )

        # 1. Resolve matched inventory item
        item = find_inventory_item(db, payload.product)
        
        # 2. Select and rank supplier deterministically
        dealer = SupplierSelectionService.select_supplier(
            db=db,
            product_name=payload.product,
            sku=item.sku if item else None,
            primary_dealer_id=item.primary_dealer_id if item else None,
        )

        if not dealer:
            raise ValueError(f"No active supplier could be selected for product '{payload.product}'.")

        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "SUPPLIER_SELECTED",
            f"Supplier selected: {dealer.name} (Reliability: {dealer.reliability_score}, Lead Time: {dealer.avg_lead_time_days} days).",
        )

        # 3. Generate professional email draft using the LLM
        unit_price = item.unit_price if item else 100.0
        total_amount = payload.requested_quantity * unit_price
        
        prompt = (
            f"Write a formal procurement request email to the supplier contact.\n\n"
            f"Supplier: {dealer.name} ({dealer.contact_email or 'info@supplier.com'})\n"
            f"Product requested: {item.product_name if item else payload.product} (SKU: {item.sku if item else 'N/A'})\n"
            f"Quantity: {payload.requested_quantity} units\n"
            f"Total Price: {total_amount:.2f} INR\n"
            f"Delivery expected in: {dealer.avg_lead_time_days or 7} days\n\n"
            f"Please output ONLY the email body itself. Begin with 'Dear {dealer.name},' and sign off professionally. Do not include subject lines or greetings/filler outside the body."
        )

        messages = [
            LLMMessage(
                role="system",
                content="You are a professional Procurement Assistant for OpsPilot AI. You generate formal supplier emails.",
            ),
            LLMMessage(role="user", content=prompt),
        ]

        tokens_used = 0
        llm_prov = "offline_fallback"
        model_used = "default_template"
        
        try:
            logger.info(f"[ProcurementAgent] Querying LLM for email draft of product {payload.product}")
            llm_response = await self._llm.complete(
                messages=messages,
                model=settings.LLM_MODEL,
                temperature=0.3,
            )
            drafted_email = llm_response.content
            tokens_used = llm_response.tokens_used
            llm_prov = llm_response.provider
            model_used = llm_response.model
        except Exception as llm_error:
            logger.warning(f"[ProcurementAgent] LLM email generation failed: {llm_error}. Falling back to default template.")
            drafted_email = (
                f"Dear {dealer.name},\n\n"
                f"We are placing an order for {payload.requested_quantity} unit(s) of product "
                f"'{item.product_name if item else payload.product}' (SKU: {item.sku if item else 'N/A'}).\n"
                f"Total amount is {total_amount:.2f} INR. Expected delivery is {dealer.avg_lead_time_days or 7} days.\n\n"
                f"Regards,\nProcurement Team\nOpsPilot AI"
            )

        # 4. Generate Purchase Order (draft state)
        priority = "high" if payload.requested_quantity > 20 else "medium"
        po = PurchaseOrderService.create_po(
            db=db,
            dealer=dealer,
            inventory_id=item.id if item else 1,
            qty=payload.requested_quantity,
            unit_price=unit_price,
            priority=priority,
            drafted_email=drafted_email,
        )

        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "PURCHASE_ORDER_CREATED",
            f"Purchase Order {po.po_number} created in draft state. Total value: {po.total_amount:.2f} INR.",
        )

        # 5. Submit for Approval
        ApprovalService.create_approval_request(
            db=db,
            po=po,
            requested_by_user_id=1,
            workflow_log_id=workflow_log_id,
        )

        output_data = {
            "po_number": po.po_number,
            "supplier_name": dealer.name,
            "supplier_email": dealer.contact_email or "info@supplier.com",
            "requested_quantity": payload.requested_quantity,
            "estimated_cost": po.total_amount,
            "expected_delivery": po.expected_delivery.isoformat(),
            "priority": po.priority,
            "status": po.status,
            "drafted_email": po.drafted_email,
        }

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=1.0,
            next_agent=None,  # Awaiting manual human approvals
            tokens_used=tokens_used,
            llm_provider=llm_prov,
            model_used=model_used,
        )


# Export singleton
procurement_agent = ProcurementAgent()
