from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.agents.executive_copilot.schemas import ExecutiveCopilotSource
from app.models.agent_execution import AgentExecution
from app.models.customer_response import CustomerResponse
from app.models.inventory import Inventory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.supplier_reply import SupplierReply
from app.models.workflow_log import WorkflowLog


@dataclass
class QueryResult:
    intent: str
    time_window_days: int
    summary: Dict[str, Any]
    sections: Dict[str, Any]
    sources: List[ExecutiveCopilotSource]


class ExecutiveCopilotQueryEngine:
    INTENT_KEYWORDS: Dict[str, tuple[str, ...]] = {
        "workflow_failure": ("fail", "failure", "error", "retry", "broken"),
        "procurement_decision": ("procurement", "purchase order", "po ", "supplier selection", "why did we buy", "why did we procure"),
        "approval_decision": ("approval", "approve", "rejected", "manual review", "auto-approve"),
        "supplier_delay": ("delay", "late", "supplier", "overdue", "delivery"),
        "inventory_question": ("inventory", "stock", "reorder", "restock", "low stock", "out of stock", "sku"),
        "supplier_question": ("supplier", "dealer", "vendor", "reliability"),
        "workflow_question": ("workflow", "pipeline", "run", "execution", "today"),
        "recommendations": ("recommend", "should we", "action", "improve", "next step"),
    }

    def detect_intent(self, question: str) -> str:
        normalized = (question or "").lower()
        for intent, keywords in self.INTENT_KEYWORDS.items():
            if any(keyword in normalized for keyword in keywords):
                return intent
        return "today_summary"

    def collect(self, db: Optional[Session], question: str, limit: int = 5) -> QueryResult:
        if db is None:
            return QueryResult(
                intent=self.detect_intent(question),
                time_window_days=1,
                summary={},
                sections={},
                sources=[],
            )

        intent = self.detect_intent(question)
        time_window_days = 1 if intent == "today_summary" else 7
        cutoff = datetime.utcnow() - timedelta(days=time_window_days)
        today = datetime.utcnow().date()

        workflows = db.query(WorkflowLog).order_by(WorkflowLog.started_at.desc()).limit(limit).all()
        executions = (
            db.query(AgentExecution)
            .order_by(AgentExecution.created_at.desc())
            .limit(limit * 2)
            .all()
        )
        inventories = db.query(Inventory).order_by(Inventory.available_stock.asc()).limit(limit).all()
        purchase_orders = (
            db.query(PurchaseOrder)
            .order_by(PurchaseOrder.created_at.desc())
            .limit(limit * 2)
            .all()
        )
        customer_responses = (
            db.query(CustomerResponse)
            .order_by(CustomerResponse.created_at.desc())
            .limit(limit * 2)
            .all()
        )
        supplier_replies = (
            db.query(SupplierReply)
            .order_by(SupplierReply.received_at.desc())
            .limit(limit * 2)
            .all()
        )

        recent_workflows = [workflow for workflow in workflows if workflow.started_at and workflow.started_at >= cutoff]
        recent_executions = [execution for execution in executions if execution.created_at and execution.created_at >= cutoff]
        recent_pos = [po for po in purchase_orders if po.created_at and po.created_at >= cutoff]
        recent_responses = [response for response in customer_responses if response.created_at and response.created_at >= cutoff]
        recent_replies = [reply for reply in supplier_replies if reply.received_at and reply.received_at >= cutoff]

        low_stock_items = [item for item in inventories if item.available_stock <= item.reorder_threshold or item.needs_reorder]
        transaction_counts: Dict[int, int] = defaultdict(int)
        for transaction in db.query(InventoryTransaction).filter(InventoryTransaction.created_at >= cutoff).all():
            transaction_counts[transaction.inventory_id] += abs(transaction.quantity or 0)

        purchase_counts = {
            row[0]: int(row[1] or 0)
            for row in db.query(PurchaseOrderItem.inventory_id, func.count(PurchaseOrderItem.id))
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderItem.purchase_order_id)
            .filter(PurchaseOrder.created_at >= cutoff)
            .group_by(PurchaseOrderItem.inventory_id)
            .all()
        }

        latest_approval_records = [
            execution
            for execution in recent_executions
            if execution.agent_type == "approval"
        ]

        delayed_purchase_orders = []
        now = datetime.utcnow()
        for po in recent_pos:
            supplier_name = getattr(po.supplier, "name", None) if po.supplier else None
            delayed_reply = next((reply for reply in recent_replies if reply.po_number == po.po_number and (reply.delivery_status in {"delayed", "late"} or (reply.parsed_data or {}).get("delay_detected"))), None)
            is_delayed = bool(delayed_reply) or (po.expected_delivery and po.expected_delivery < now and po.status not in {"delivered", "cancelled"})
            if is_delayed:
                delayed_purchase_orders.append({
                    "po_number": po.po_number,
                    "supplier_name": supplier_name,
                    "status": po.status,
                    "expected_delivery": po.expected_delivery.isoformat() if po.expected_delivery else None,
                    "reason": delayed_reply.delivery_status if delayed_reply else "past_due",
                })

        failed_workflows = [workflow for workflow in recent_workflows if workflow.status == "failed"]
        failed_executions = [execution for execution in recent_executions if execution.status == "failed" or not execution.success]
        workflow_errors = [execution.error_message for execution in failed_executions if execution.error_message]

        approvals_summary = self._build_approval_summary(latest_approval_records)
        inventory_summary = self._build_inventory_summary(inventories, transaction_counts, purchase_counts)
        procurement_summary = self._build_procurement_summary(recent_pos)
        supplier_summary = self._build_supplier_summary(recent_pos, recent_replies)

        summary = {
            "today": self._build_today_summary(recent_workflows, recent_executions, low_stock_items, delayed_purchase_orders, recent_responses),
            "failed_workflows": len(failed_workflows),
            "failed_executions": len(failed_executions),
            "inventory_pressure": len(low_stock_items),
            "delayed_purchase_orders": len(delayed_purchase_orders),
            "approval_decisions": approvals_summary,
        }

        sections: Dict[str, Any] = {
            "recent_workflows": [self._workflow_payload(workflow) for workflow in recent_workflows],
            "failed_workflows": [self._workflow_payload(workflow) for workflow in failed_workflows],
            "failed_executions": [self._execution_payload(execution) for execution in failed_executions],
            "inventory": inventory_summary,
            "procurement": procurement_summary,
            "supplier": supplier_summary,
            "customer_responses": [self._customer_response_payload(response) for response in recent_responses],
            "supplier_replies": [self._supplier_reply_payload(reply) for reply in recent_replies],
            "delayed_purchase_orders": delayed_purchase_orders,
            "approval_executions": [self._execution_payload(execution) for execution in latest_approval_records],
        }

        sources = self._build_sources(summary, sections)
        return QueryResult(intent=intent, time_window_days=time_window_days, summary=summary, sections=sections, sources=sources)

    def get_suggestions(self, db: Optional[Session]) -> List[ExecutiveCopilotSource]:
        if db is None:
            return []
        result = self.collect(db, "What should I look at today?", limit=5)
        return result.sources[:5]

    def _build_today_summary(
        self,
        workflows: List[WorkflowLog],
        executions: List[AgentExecution],
        low_stock_items: List[Inventory],
        delayed_purchase_orders: List[Dict[str, Any]],
        responses: List[CustomerResponse],
    ) -> Dict[str, Any]:
        completed = sum(1 for workflow in workflows if workflow.status == "completed")
        failed = sum(1 for workflow in workflows if workflow.status == "failed")
        running = sum(1 for workflow in workflows if workflow.status == "running")
        return {
            "workflow_count": len(workflows),
            "completed_workflows": completed,
            "failed_workflows": failed,
            "running_workflows": running,
            "execution_count": len(executions),
            "low_stock_items": len(low_stock_items),
            "delayed_purchase_orders": len(delayed_purchase_orders),
            "customer_response_count": len(responses),
        }

    def _build_approval_summary(self, approvals: List[AgentExecution]) -> Dict[str, int]:
        auto_approved = 0
        manual_review = 0
        rejected = 0
        for execution in approvals:
            data = execution.output_data or {}
            if data.get("auto_approved") is True:
                auto_approved += 1
            if data.get("requires_manual_review") is True:
                manual_review += 1
            if data.get("decision") == "rejected":
                rejected += 1
        return {
            "auto_approved": auto_approved,
            "manual_review": manual_review,
            "rejected": rejected,
            "total": len(approvals),
        }

    def _build_inventory_summary(
        self,
        inventories: List[Inventory],
        transaction_counts: Dict[int, int],
        purchase_counts: Dict[int, int],
    ) -> Dict[str, Any]:
        items = []
        for item in inventories:
            movement = transaction_counts.get(item.id, 0)
            orders = purchase_counts.get(item.id, 0)
            items.append(
                {
                    "inventory_id": item.id,
                    "sku": item.sku,
                    "product_name": item.product_name,
                    "available_stock": item.available_stock,
                    "reorder_threshold": item.reorder_threshold,
                    "movement_volume": movement,
                    "order_frequency": orders,
                    "needs_reorder": bool(item.needs_reorder or item.available_stock <= item.reorder_threshold),
                }
            )
        fast_moving = sorted(items, key=lambda item: (-item["movement_volume"], -item["order_frequency"], item["product_name"]))[:5]
        slow_moving = sorted(items, key=lambda item: (item["movement_volume"], -item["available_stock"], item["product_name"]))[:5]
        low_stock = sorted([item for item in items if item["needs_reorder"]], key=lambda item: (item["available_stock"] - item["reorder_threshold"], -item["order_frequency"]))[:5]
        replenishment = low_stock[:5]
        return {
            "items": items,
            "fast_moving": fast_moving,
            "slow_moving": slow_moving,
            "low_stock": low_stock,
            "replenishment_candidates": replenishment,
        }

    def _build_procurement_summary(self, purchase_orders: List[PurchaseOrder]) -> Dict[str, Any]:
        items = []
        for po in purchase_orders:
            items.append(
                {
                    "po_number": po.po_number,
                    "status": po.status,
                    "supplier_name": po.supplier.name if po.supplier else None,
                    "total_amount": po.total_amount,
                    "priority": po.priority,
                    "expected_delivery": po.expected_delivery.isoformat() if po.expected_delivery else None,
                    "item_count": len(po.items),
                }
            )
        return {"purchase_orders": items}

    def _build_supplier_summary(self, purchase_orders: List[PurchaseOrder], replies: List[SupplierReply]) -> Dict[str, Any]:
        supplier_counts: Counter[str] = Counter()
        delayed_supplier_counts: Counter[str] = Counter()
        for po in purchase_orders:
            supplier_name = po.supplier.name if po.supplier else "Unknown"
            supplier_counts[supplier_name] += 1
            if po.expected_delivery and po.expected_delivery < datetime.utcnow() and po.status not in {"delivered", "cancelled"}:
                delayed_supplier_counts[supplier_name] += 1
        for reply in replies:
            supplier_name = reply.supplier.name if reply.supplier else "Unknown"
            if reply.delivery_status in {"delayed", "late"} or (reply.parsed_data or {}).get("delay_detected"):
                delayed_supplier_counts[supplier_name] += 1
        return {
            "supplier_counts": dict(supplier_counts),
            "delayed_supplier_counts": dict(delayed_supplier_counts),
            "recent_replies": [self._supplier_reply_payload(reply) for reply in replies],
        }

    def _build_sources(self, summary: Dict[str, Any], sections: Dict[str, Any]) -> List[ExecutiveCopilotSource]:
        sources: List[ExecutiveCopilotSource] = []

        for workflow in sections.get("failed_workflows", [])[:3]:
            sources.append(ExecutiveCopilotSource(
                source_type="workflow_log",
                source_id=workflow["id"],
                title=f"WorkflowLog #{workflow['id']} — {workflow['workflow_name']}",
                summary=f"Status: {workflow['status']} | Trigger: {workflow['trigger_type']}",
                metadata=workflow,
            ))

        for execution in sections.get("failed_executions", [])[:3]:
            sources.append(ExecutiveCopilotSource(
                source_type="agent_execution",
                source_id=execution["id"],
                title=f"AgentExecution #{execution['id']} — {execution['agent_name']}",
                summary=f"Status: {execution['status']} | Time: {execution['execution_time_ms']}ms",
                metadata=execution,
            ))

        for item in sections.get("inventory", {}).get("low_stock", [])[:3]:
            sources.append(ExecutiveCopilotSource(
                source_type="inventory",
                source_id=item["inventory_id"],
                title=f"Inventory #{item['inventory_id']} — {item['product_name']}",
                summary=f"Available stock {item['available_stock']} below threshold {item['reorder_threshold']}",
                metadata=item,
            ))

        for po in sections.get("procurement", {}).get("purchase_orders", [])[:3]:
            sources.append(ExecutiveCopilotSource(
                source_type="purchase_order",
                source_id=None,
                title=f"Purchase Order {po['po_number']}",
                summary=f"{po['supplier_name'] or 'Unknown supplier'} | {po['status']} | {po['total_amount']:.2f}",
                metadata=po,
            ))

        for reply in sections.get("supplier_replies", [])[:3]:
            sources.append(ExecutiveCopilotSource(
                source_type="supplier_reply",
                source_id=reply["id"],
                title=f"SupplierReply #{reply['id']} — PO {reply.get('po_number') or 'n/a'}",
                summary=f"Delivery status: {reply.get('delivery_status') or 'unknown'}",
                metadata=reply,
            ))

        for response in sections.get("customer_responses", [])[:3]:
            sources.append(ExecutiveCopilotSource(
                source_type="customer_response",
                source_id=response["id"],
                title=f"CustomerResponse #{response['id']} — {response['situation']}",
                summary=f"Product: {response.get('product') or 'n/a'} | Status: {response['status']}",
                metadata=response,
            ))

        if not sources:
            sources.append(ExecutiveCopilotSource(
                source_type="system",
                source_id=None,
                title="Operational snapshot",
                summary="No recent operational records were found in the selected time window.",
                metadata=summary,
            ))

        return sources[:10]

    def _workflow_payload(self, workflow: WorkflowLog) -> Dict[str, Any]:
        latest_execution = workflow.agent_executions[-1] if workflow.agent_executions else None
        return {
            "id": workflow.id,
            "workflow_name": workflow.workflow_name,
            "status": workflow.status,
            "trigger_type": workflow.trigger_type,
            "started_at": workflow.started_at.isoformat() if workflow.started_at else None,
            "completed_at": workflow.completed_at.isoformat() if workflow.completed_at else None,
            "last_agent": latest_execution.agent_name if latest_execution else None,
            "last_error": latest_execution.error_message if latest_execution else None,
        }

    def _execution_payload(self, execution: AgentExecution) -> Dict[str, Any]:
        return {
            "id": execution.id,
            "agent_name": execution.agent_name,
            "agent_type": execution.agent_type,
            "status": execution.status,
            "success": execution.success,
            "confidence_score": execution.confidence_score,
            "execution_time_ms": execution.execution_time_ms,
            "tokens_used": execution.tokens_used,
            "error_message": execution.error_message,
            "created_at": execution.created_at.isoformat() if execution.created_at else None,
            "output_data": execution.output_data,
            "input_data": execution.input_data,
        }

    def _customer_response_payload(self, response: CustomerResponse) -> Dict[str, Any]:
        return {
            "id": response.id,
            "customer_email": response.customer_email,
            "customer_name": response.customer_name,
            "situation": response.situation,
            "product": response.product,
            "status": response.status,
            "created_at": response.created_at.isoformat() if response.created_at else None,
        }

    def _supplier_reply_payload(self, reply: SupplierReply) -> Dict[str, Any]:
        return {
            "id": reply.id,
            "supplier_id": reply.supplier_id,
            "po_number": reply.po_number,
            "delivery_status": reply.delivery_status,
            "status": reply.status,
            "received_at": reply.received_at.isoformat() if reply.received_at else None,
            "parsed_data": reply.parsed_data,
        }


query_engine = ExecutiveCopilotQueryEngine()
