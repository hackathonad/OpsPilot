from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.inventory.schemas import InventoryAgentInput, InventoryAgentOutput
from app.agents.inventory.stock_helpers import (
    find_inventory_item,
    calculate_available_stock,
)
from app.agents.inventory.decision_engine import InventoryDecisionEngine
from app.agents.inventory.reservation_service import ReservationService
from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.models.agent_execution import AgentExecution
from app.core.logging import logger


class InventoryAgent(BaseAgent):
    """
    Inventory Agent — executes deterministic inventory logic to check stock
    availability and process reservations.
    """

    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Inventory Agent",
            role="Inventory & Reservation Manager",
            description=(
                "Deterministic agent that verifies stock levels, calculates available quantity, "
                "performs stock reservations, and routes to procurement if items are low or out of stock."
            ),
            agent_type="inventory",
            version="1.0.0",
            next_agent="Procurement Agent",
            supported_intents=["Stock Availability", "Product Inquiry", "Bulk Purchase"],
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        """
        Core execution logic:
        1. Parse input payload.
        2. Resolve associated workflow log.
        3. Match product in database.
        4. Apply deterministic business logic rules to evaluate stock availability.
        5. Execute reservation and log transaction details (if DB provided and stock available).
        6. Route workflow to the next agent.
        """
        # Parse inputs
        try:
            payload = InventoryAgentInput(**input_data)
        except Exception as e:
            raise ValueError(f"Invalid input for Inventory Agent: {e}")

        # Extract singular product mention and quantity
        product_query = payload.product
        qty = payload.requested_quantity

        # Fallback to lists if singular fields are not set
        if not product_query and payload.products:
            product_query = payload.products[0]
        if qty is None and payload.quantities:
            qty = payload.quantities[0]

        # Default quantity to 1 if not resolved
        if qty is None:
            qty = 1

        if not product_query:
            raise ValueError("No product name or SKU specified for inventory check.")

        workflow_log_id = payload.workflow_log_id

        # Associate this agent execution with the parent WorkflowLog
        if db and workflow_log_id:
            try:
                # Find the latest started execution record for this agent to associate it
                latest_exec = (
                    db.query(AgentExecution)
                    .filter(
                        AgentExecution.agent_type == "inventory",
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
                logger.error(f"[InventoryAgent] Failed to link execution to workflow log: {e}")

        # Start logging execution steps
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "agent_started",
            f"Inventory Agent started. Checking stock for '{product_query}' (quantity requested: {qty}).",
        )

        if not db:
            # Running in dry run mode (no database context)
            WorkflowEventLogger.log_event(
                db,
                workflow_log_id,
                "dry_run",
                "Running in dry run mode without database connection.",
            )
            mock_data = {
                "product": product_query,
                "requested_quantity": qty,
                "available_quantity": 10,
                "reserved_quantity": qty if qty <= 10 else 0,
                "status": "AVAILABLE" if qty <= 10 else "OUT_OF_STOCK",
                "requires_procurement": qty > 10,
                "recommended_next_agent": "Supervisor Agent" if qty <= 10 else "Procurement Agent",
            }
            return AgentOutput(
                success=True,
                data=mock_data,
                confidence=1.0,
                next_agent=mock_data["recommended_next_agent"],
            )

        # 3. Match product in database
        item = find_inventory_item(db, product_query)

        if not item:
            message = f"Product '{product_query}' could not be matched with any inventory item."
            WorkflowEventLogger.log_event(db, workflow_log_id, "stock_check_failed", message)
            
            output_data = {
                "product": product_query,
                "requested_quantity": qty,
                "available_quantity": 0,
                "reserved_quantity": 0,
                "status": "OUT_OF_STOCK",
                "requires_procurement": True,
                "recommended_next_agent": "Procurement Agent",
            }
            return AgentOutput(
                success=True,
                data=output_data,
                confidence=1.0,
                next_agent="Procurement Agent",
            )

        # 4. Evaluate stock with deterministic business logic
        available_stock = calculate_available_stock(item)
        status, reserved_qty, requires_procurement, recommended_next = (
            InventoryDecisionEngine.evaluate_stock(item, qty)
        )

        # Log decision inputs/outputs
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "stock_evaluated",
            f"Item matched: {item.product_name} (SKU: {item.sku}). "
            f"Available: {available_stock}, Requested: {qty}, Threshold: {item.reorder_threshold or 10}. "
            f"Decision status: {status}, Requires Procurement: {requires_procurement}.",
        )

        # 5. Reserve stock if needed
        if reserved_qty > 0:
            try:
                ReservationService.reserve_stock(
                    db=db,
                    item=item,
                    qty=reserved_qty,
                    reference_id=str(workflow_log_id) if workflow_log_id else None,
                    reference_type="workflow" if workflow_log_id else "manual",
                    performed_by="Inventory Agent",
                )
                WorkflowEventLogger.log_event(
                    db,
                    workflow_log_id,
                    "stock_reserved",
                    f"Successfully reserved {reserved_qty} unit(s) of SKU {item.sku}.",
                )
            except Exception as e:
                logger.error(f"[InventoryAgent] Failed to reserve stock: {e}")
                WorkflowEventLogger.log_event(
                    db,
                    workflow_log_id,
                    "reservation_error",
                    f"Failed to reserve stock: {str(e)}",
                )
                # Keep executing but degrade gracefully
                reserved_qty = 0
                status = "OUT_OF_STOCK"
                requires_procurement = True
                recommended_next = "Procurement Agent"

        output_data = {
            "product": item.product_name,
            "requested_quantity": qty,
            "available_quantity": available_stock,
            "reserved_quantity": reserved_qty,
            "status": status,
            "requires_procurement": requires_procurement,
            "recommended_next_agent": recommended_next,
        }

        # Update metadata description with dynamic results (optional, clean)
        WorkflowEventLogger.log_event(
            db,
            workflow_log_id,
            "agent_completed",
            f"Inventory Agent execution completed with status {status}. Routing to: {recommended_next}.",
        )

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=1.0,
            next_agent=recommended_next,
        )


# Export singleton
inventory_agent = InventoryAgent()
