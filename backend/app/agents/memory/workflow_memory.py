from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from statistics import mean
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.agents.memory.schemas import MemoryLessonItem, MemoryPatternItem, MemoryRecommendationItem
from app.agents.memory.similarity_engine import WorkflowProfile, rank_similar_workflows
from app.models.agent_execution import AgentExecution
from app.models.approval import Approval
from app.models.customer_response import CustomerResponse
from app.models.inventory import Inventory
from app.models.inventory_transaction import InventoryTransaction
from app.models.purchase_order import PurchaseOrder
from app.models.supplier_reply import SupplierReply
from app.models.workflow_log import WorkflowLog


def _as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _safe_datetime(value: Optional[datetime]) -> datetime:
    return value or datetime.utcnow()


def _workflow_profile(workflow: WorkflowLog, executions: List[AgentExecution]) -> MemoryPatternItem:
    successful = [execution for execution in executions if execution.success]
    failed = [execution for execution in executions if not execution.success or execution.status == "failed"]
    durations = [execution.execution_time_ms for execution in executions if execution.execution_time_ms is not None]

    approval_auto = 0
    approval_manual = 0
    inventory_shortages = 0
    supplier_delays = 0
    customer_requests = 0
    common_agents = []
    for execution in executions:
        common_agents.append(execution.agent_type)
        data = _as_dict(execution.output_data)
        if execution.agent_type == "approval":
            if data.get("auto_approved") is True:
                approval_auto += 1
            if data.get("requires_manual_review") is True:
                approval_manual += 1
        if execution.agent_type == "inventory" and str(data.get("status", "")).upper() in {"LOW_STOCK", "OUT_OF_STOCK"}:
            inventory_shortages += 1
        if execution.agent_type == "procurement" and data.get("po_number"):
            supplier_delays += 0
        if execution.agent_type == "customer_response":
            customer_requests += 1

    tokens = set(word.lower() for word in workflow.workflow_name.replace("_", " ").split())
    tokens.add(workflow.trigger_type.lower())
    tokens.add(workflow.status.lower())
    tokens.update(common_agents)

    return MemoryPatternItem(
        workflow_log_id=workflow.id,
        workflow_name=workflow.workflow_name,
        status=workflow.status,
        trigger_type=workflow.trigger_type,
        similarity_score=1.0,
        execution_count=len(executions),
        successful_executions=len(successful),
        failed_executions=len(failed),
        average_execution_time_ms=round(mean(durations), 2) if durations else 0.0,
        approval_auto_count=approval_auto,
        approval_manual_count=approval_manual,
        inventory_shortage_count=inventory_shortages,
        supplier_delay_count=supplier_delays,
        customer_request_count=customer_requests,
        common_agents=sorted(set(common_agents)),
        lessons=[],
        recommended_actions=[],
        last_seen=_safe_datetime(workflow.completed_at or workflow.started_at),
    )


def _workflow_profile_for_similarity(workflow: WorkflowLog, executions: List[AgentExecution]) -> WorkflowProfile:
    pattern = _workflow_profile(workflow, executions)
    signature = set(word.lower() for word in workflow.workflow_name.replace("_", " ").split())
    signature.add(workflow.trigger_type.lower())
    signature.add(workflow.status.lower())
    signature.update(pattern.common_agents)
    return WorkflowProfile(
        workflow_log_id=workflow.id,
        workflow_name=workflow.workflow_name,
        status=workflow.status,
        trigger_type=workflow.trigger_type,
        agent_types=set(pattern.common_agents),
        signature=signature,
        numeric={
            "execution_count": float(pattern.execution_count),
            "failed_executions": float(pattern.failed_executions),
            "average_execution_time_ms": float(pattern.average_execution_time_ms),
            "inventory_shortage_count": float(pattern.inventory_shortage_count),
            "supplier_delay_count": float(pattern.supplier_delay_count),
        },
        last_seen=pattern.last_seen,
    )


def collect_workflow_patterns(
    db: Optional[Session],
    range_days: int = 90,
    limit: int = 10,
    current_workflow_log_id: Optional[int] = None,
) -> Dict[str, Any]:
    if db is None:
        return {
            "workflow_patterns": [],
            "frequent_failures": [],
            "frequent_successes": [],
            "current_workflow": None,
            "confidence_improvement": 0.0,
            "retrained_at": None,
            "summary": {},
        }

    cutoff = datetime.utcnow() - timedelta(days=range_days)
    workflows = (
        db.query(WorkflowLog)
        .filter(WorkflowLog.started_at >= cutoff)
        .order_by(WorkflowLog.started_at.desc())
        .all()
    )
    if not workflows:
        return {
            "workflow_patterns": [],
            "frequent_failures": [],
            "frequent_successes": [],
            "current_workflow": None,
            "confidence_improvement": 0.0,
            "retrained_at": None,
            "summary": {},
        }

    workflow_rows: List[MemoryPatternItem] = []
    similarity_rows: List[WorkflowProfile] = []
    execution_history = (
        db.query(AgentExecution)
        .filter(AgentExecution.created_at >= cutoff)
        .order_by(AgentExecution.created_at.asc())
        .all()
    )
    executions_by_workflow: Dict[int, List[AgentExecution]] = defaultdict(list)
    for execution in execution_history:
        if execution.workflow_log_id:
            executions_by_workflow[execution.workflow_log_id].append(execution)

    for workflow in workflows:
        pattern = _workflow_profile(workflow, executions_by_workflow.get(workflow.id, []))
        workflow_rows.append(pattern)
        similarity_rows.append(_workflow_profile_for_similarity(workflow, executions_by_workflow.get(workflow.id, [])))

    current_workflow = next((workflow for workflow in workflows if workflow.id == current_workflow_log_id), workflows[0])
    current_profile = _workflow_profile_for_similarity(current_workflow, executions_by_workflow.get(current_workflow.id, []))
    ranked = rank_similar_workflows(
        current_profile,
        [profile for profile in similarity_rows if profile.workflow_log_id != current_profile.workflow_log_id],
    )

    similarity_map = {item["workflow_log_id"]: item["similarity_score"] for item in ranked}
    for pattern in workflow_rows:
        pattern.similarity_score = round(float(similarity_map.get(pattern.workflow_log_id, 1.0 if pattern.workflow_log_id == current_profile.workflow_log_id else 0.0)), 4)

    frequent_failures = sorted(
        [pattern for pattern in workflow_rows if pattern.failed_executions > 0 or pattern.status == "failed"],
        key=lambda item: (-item.failed_executions, item.average_execution_time_ms, item.workflow_name),
    )[:limit]
    frequent_successes = sorted(
        [pattern for pattern in workflow_rows if pattern.successful_executions > 0 and pattern.status == "completed"],
        key=lambda item: (-item.successful_executions, item.average_execution_time_ms, item.workflow_name),
    )[:limit]

    recent_confidence = [
        execution.confidence_score
        for execution in execution_history[-limit:]
        if execution.confidence_score is not None
    ]
    historical_confidence = [
        execution.confidence_score
        for execution in execution_history[:-limit]
        if execution.confidence_score is not None
    ]
    confidence_improvement = round(
        (mean(recent_confidence) - mean(historical_confidence)) if recent_confidence and historical_confidence else 0.0,
        4,
    )

    summary = {
        "total_workflows": len(workflows),
        "completed_workflows": sum(1 for workflow in workflows if workflow.status == "completed"),
        "failed_workflows": sum(1 for workflow in workflows if workflow.status == "failed"),
        "running_workflows": sum(1 for workflow in workflows if workflow.status == "running"),
        "avg_execution_time_ms": round(
            mean([pattern.average_execution_time_ms for pattern in workflow_rows]) if workflow_rows else 0.0,
            2,
        ),
        "confidence_improvement": confidence_improvement,
        "current_workflow_name": current_workflow.workflow_name,
    }

    return {
        "workflow_patterns": workflow_rows[:limit],
        "frequent_failures": frequent_failures,
        "frequent_successes": frequent_successes,
        "current_workflow": next((pattern for pattern in workflow_rows if pattern.workflow_log_id == current_workflow.id), None),
        "confidence_improvement": confidence_improvement,
        "retrained_at": datetime.utcnow(),
        "summary": summary,
        "ranked_workflows": ranked[:limit],
    }


def collect_supplier_memory(db: Optional[Session], range_days: int = 90) -> Dict[str, Any]:
    if db is None:
        return {"supplier_delays": [], "supplier_performance": []}

    cutoff = datetime.utcnow() - timedelta(days=range_days)
    purchase_orders = db.query(PurchaseOrder).filter(PurchaseOrder.created_at >= cutoff).all()
    replies = db.query(SupplierReply).filter(SupplierReply.received_at >= cutoff).all()

    supplier_delay_counts: Counter[str] = Counter()
    supplier_fulfilled_counts: Counter[str] = Counter()
    supplier_names: Dict[int, str] = {}
    supplier_ids_by_po: Dict[str, int] = {}

    for po in purchase_orders:
        if po.supplier:
            supplier_names[po.supplier.id] = po.supplier.name
            supplier_ids_by_po[po.po_number or str(po.id)] = po.supplier.id
            if po.status in {"delivered", "confirmed"}:
                supplier_fulfilled_counts[po.supplier.name] += 1
            if po.expected_delivery and po.expected_delivery < datetime.utcnow() and po.status not in {"delivered", "cancelled"}:
                supplier_delay_counts[po.supplier.name] += 1

    for reply in replies:
        supplier_name = reply.supplier.name if reply.supplier else f"Supplier {reply.supplier_id}"
        if reply.delivery_status in {"delayed", "late"} or (reply.parsed_data or {}).get("delay_detected"):
            supplier_delay_counts[supplier_name] += 1

    supplier_rows = []
    all_names = sorted(set(list(supplier_delay_counts.keys()) + list(supplier_fulfilled_counts.keys())))
    for supplier_name in all_names:
        fulfilled = supplier_fulfilled_counts[supplier_name]
        delayed = supplier_delay_counts[supplier_name]
        total = fulfilled + delayed
        supplier_rows.append(
            {
                "supplier_name": supplier_name,
                "fulfilled_purchase_orders": int(fulfilled),
                "delayed_purchase_orders": int(delayed),
                "delay_rate": round((delayed / total) if total else 0.0, 4),
            }
        )

    supplier_rows.sort(key=lambda item: (-item["delay_rate"], item["supplier_name"]))
    return {"supplier_delays": dict(supplier_delay_counts), "supplier_performance": supplier_rows}


def collect_approval_outcomes(db: Optional[Session], range_days: int = 90) -> Dict[str, Any]:
    if db is None:
        return {"auto_approved": 0, "manual_review": 0, "rejected": 0}

    cutoff = datetime.utcnow() - timedelta(days=range_days)
    executions = db.query(AgentExecution).filter(AgentExecution.created_at >= cutoff, AgentExecution.agent_type == "approval").all()
    approvals = db.query(Approval).filter(Approval.created_at >= cutoff).all()

    auto_approved = 0
    manual_review = 0
    rejected = 0

    for execution in executions:
        data = _as_dict(execution.output_data)
        if data.get("auto_approved") is True:
            auto_approved += 1
        if data.get("requires_manual_review") is True:
            manual_review += 1
        if data.get("decision") == "rejected":
            rejected += 1

    for approval in approvals:
        if approval.status == "approved":
            auto_approved += 1
        elif approval.status == "rejected":
            rejected += 1
        elif approval.status == "pending":
            manual_review += 1

    return {
        "auto_approved": auto_approved,
        "manual_review": manual_review,
        "rejected": rejected,
        "total": auto_approved + manual_review + rejected,
    }


def collect_inventory_shortages(db: Optional[Session], range_days: int = 90) -> List[Dict[str, Any]]:
    if db is None:
        return []

    cutoff = datetime.utcnow() - timedelta(days=range_days)
    inventories = db.query(Inventory).all()
    transactions = db.query(InventoryTransaction).filter(InventoryTransaction.created_at >= cutoff).all()
    transaction_counts: Counter[int] = Counter()
    for transaction in transactions:
        transaction_counts[transaction.inventory_id] += abs(transaction.quantity or 0)

    results = []
    for item in inventories:
        if item.needs_reorder or item.available_stock <= item.reorder_threshold:
            results.append(
                {
                    "inventory_id": item.id,
                    "sku": item.sku,
                    "product_name": item.product_name,
                    "category": item.category,
                    "available_stock": item.available_stock,
                    "reorder_threshold": item.reorder_threshold,
                    "needs_reorder": bool(item.needs_reorder or item.available_stock <= item.reorder_threshold),
                    "movement_volume": int(transaction_counts.get(item.id, 0)),
                }
            )

    results.sort(key=lambda item: (item["available_stock"] - item["reorder_threshold"], -item["movement_volume"], item["product_name"]))
    return results


def collect_customer_request_patterns(db: Optional[Session], range_days: int = 90) -> Dict[str, Any]:
    if db is None:
        return {"situations": {}, "top_products": []}

    cutoff = datetime.utcnow() - timedelta(days=range_days)
    responses = db.query(CustomerResponse).filter(CustomerResponse.created_at >= cutoff).all()
    situations = Counter(response.situation for response in responses)
    products = Counter(response.product for response in responses if response.product)

    return {
        "situations": dict(situations),
        "top_products": [
            {"product": product, "count": count}
            for product, count in products.most_common(5)
        ],
    }


def build_workflow_memory_snapshot(
    db: Optional[Session],
    *,
    range_days: int = 90,
    limit: int = 10,
    current_workflow_log_id: Optional[int] = None,
    analytics_snapshot: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    workflow_data = collect_workflow_patterns(db, range_days=range_days, limit=limit, current_workflow_log_id=current_workflow_log_id)
    supplier_data = collect_supplier_memory(db, range_days=range_days)
    approval_data = collect_approval_outcomes(db, range_days=range_days)
    inventory_data = collect_inventory_shortages(db, range_days=range_days)
    customer_data = collect_customer_request_patterns(db, range_days=range_days)

    workflow_patterns = workflow_data["workflow_patterns"]
    frequent_failures = workflow_data["frequent_failures"]
    frequent_successes = workflow_data["frequent_successes"]
    current_workflow = workflow_data["current_workflow"]

    lessons: List[MemoryLessonItem] = []
    recommendations: List[MemoryRecommendationItem] = []

    if frequent_failures:
        top_failure = frequent_failures[0]
        lessons.append(
            MemoryLessonItem(
                category="workflow_failure",
                title=f"{top_failure.workflow_name} failure pattern",
                lesson=(
                    f"{top_failure.workflow_name} fails most often when it reaches {top_failure.failed_executions} failed executions and shows average latency of {top_failure.average_execution_time_ms:.1f} ms."
                ),
                evidence_count=top_failure.failed_executions,
                confidence=min(0.99, 0.55 + top_failure.failed_executions * 0.08),
                examples=[top_failure.workflow_name],
            )
        )
        recommendations.append(
            MemoryRecommendationItem(
                title="Reduce repeat workflow failures",
                recommendation=f"Add a recovery step for {top_failure.workflow_name} before the failure point and tighten exception handling.",
                rationale="Historical runs show the same workflow failing repeatedly.",
                priority="high",
                confidence=min(0.99, 0.65 + top_failure.failed_executions * 0.05),
                source_pattern=top_failure.workflow_name,
            )
        )

    if frequent_successes:
        top_success = frequent_successes[0]
        lessons.append(
            MemoryLessonItem(
                category="workflow_success",
                title=f"{top_success.workflow_name} success pattern",
                lesson=(
                    f"{top_success.workflow_name} is reliable when it completes with {top_success.successful_executions} successful execution(s) and low average latency."
                ),
                evidence_count=top_success.successful_executions,
                confidence=min(0.99, 0.6 + top_success.successful_executions * 0.05),
                examples=[top_success.workflow_name],
            )
        )

    if inventory_data:
        top_inventory = inventory_data[0]
        lessons.append(
            MemoryLessonItem(
                category="inventory_shortage",
                title=f"{top_inventory['product_name']} shortage pressure",
                lesson=(
                    f"{top_inventory['product_name']} routinely falls below the reorder threshold of {top_inventory['reorder_threshold']}."
                ),
                evidence_count=len(inventory_data),
                confidence=0.84,
                examples=[top_inventory["sku"]],
            )
        )
        recommendations.append(
            MemoryRecommendationItem(
                title="Reorder inventory earlier",
                recommendation=f"Increase safety stock for {top_inventory['product_name']} and reorder before it drops below {top_inventory['reorder_threshold']}.",
                rationale="The inventory item appears repeatedly in shortage results.",
                priority="high",
                confidence=0.88,
                source_pattern=top_inventory["sku"],
            )
        )

    if supplier_data["supplier_performance"]:
        worst_supplier = supplier_data["supplier_performance"][0]
        lessons.append(
            MemoryLessonItem(
                category="supplier_delay",
                title=f"{worst_supplier['supplier_name']} delay behavior",
                lesson=(
                    f"{worst_supplier['supplier_name']} shows a {worst_supplier['delay_rate'] * 100:.1f}% delay rate across recent purchase orders."
                ),
                evidence_count=worst_supplier["delayed_purchase_orders"],
                confidence=0.86,
                examples=[worst_supplier["supplier_name"]],
            )
        )
        if worst_supplier["delay_rate"] >= 0.2:
            recommendations.append(
                MemoryRecommendationItem(
                    title="Re-rank unreliable supplier",
                    recommendation=f"Review or replace {worst_supplier['supplier_name']} for urgent purchase orders.",
                    rationale="Supplier delay rate is materially higher than acceptable levels.",
                    priority="high",
                    confidence=0.9,
                    source_pattern=worst_supplier["supplier_name"],
                )
            )

    if approval_data["manual_review"] > approval_data["auto_approved"]:
        lessons.append(
            MemoryLessonItem(
                category="approval_outcome",
                title="Manual approvals dominate",
                lesson=(
                    "Approval outcomes skew toward manual review, which suggests the approval threshold may be too conservative for the current order mix."
                ),
                evidence_count=approval_data["manual_review"],
                confidence=0.79,
                examples=["approval_executions"],
            )
        )
        recommendations.append(
            MemoryRecommendationItem(
                title="Adjust approval threshold",
                recommendation="Raise the auto-approval ceiling for low-risk purchase orders and keep manual review for large or unusual orders.",
                rationale="Historical approval outcomes show more manual reviews than automatic approvals.",
                priority="medium",
                confidence=0.77,
                source_pattern="approval_executions",
            )
        )

    if customer_data["situations"]:
        top_situation = max(customer_data["situations"], key=customer_data["situations"].get)
        lessons.append(
            MemoryLessonItem(
                category="customer_pattern",
                title=f"Customer requests frequently mention {top_situation}",
                lesson=(
                    f"Customer responses most often cluster around the '{top_situation}' situation, which should be reflected in workflow routing and messaging."
                ),
                evidence_count=customer_data["situations"][top_situation],
                confidence=0.8,
                examples=[top_situation],
            )
        )

    if analytics_snapshot:
        kpis = analytics_snapshot.get("kpis", {})
        trends = analytics_snapshot.get("trends", {})
        if kpis.get("workflow_success_percentage", 0) < 90:
            recommendations.append(
                MemoryRecommendationItem(
                    title="Improve workflow resilience",
                    recommendation="Use the analytics snapshot to target the slowest and most failure-prone workflow steps first.",
                    rationale="Recent analytics show workflow success still has headroom for improvement.",
                    priority="medium",
                    confidence=0.73,
                    source_pattern="analytics_snapshot",
                )
            )
        if trends.get("low_stock_products"):
            recommendations.append(
                MemoryRecommendationItem(
                    title="Protect low-stock products",
                    recommendation="Feed low-stock analytics into the memory layer so future workflows check replenishment earlier.",
                    rationale="Analytics snapshot confirms low-stock pressure exists.",
                    priority="high",
                    confidence=0.85,
                    source_pattern="analytics_snapshot",
                )
            )

    confidence_improvement = workflow_data["confidence_improvement"]
    if confidence_improvement > 0:
        lessons.append(
            MemoryLessonItem(
                category="confidence_improvement",
                title="Model confidence is improving",
                lesson=(
                    f"Recent execution confidence improved by {confidence_improvement:.4f} compared with the earlier historical baseline."
                ),
                evidence_count=max(1, len(workflow_patterns)),
                confidence=min(0.99, 0.7 + confidence_improvement),
                examples=["AgentExecution confidence scores"],
            )
        )

    if not lessons:
        lessons.append(
            MemoryLessonItem(
                category="baseline",
                title="No strong pattern yet",
                lesson="The current dataset is too small to form a strong new lesson, so the agent should keep collecting executions.",
                evidence_count=0,
                confidence=0.5,
                examples=[],
            )
        )

    if not recommendations:
        recommendations.append(
            MemoryRecommendationItem(
                title="Continue monitoring",
                recommendation="Keep collecting workflow executions so the memory layer can learn stronger patterns.",
                rationale="No high-signal pattern stood out in the current window.",
                priority="low",
                confidence=0.55,
                source_pattern="baseline",
            )
        )

    lessons.sort(key=lambda item: (-item.confidence, item.title))
    recommendations.sort(key=lambda item: ({"high": 0, "medium": 1, "low": 2}.get(item.priority, 3), -item.confidence, item.title))

    return {
        "workflow_patterns": workflow_patterns,
        "frequent_failures": frequent_failures,
        "frequent_successes": frequent_successes,
        "lessons_learned": lessons,
        "learned_recommendations": recommendations,
        "confidence_improvement": confidence_improvement,
        "current_workflow": current_workflow,
        "retrained_at": workflow_data["retrained_at"],
        "summary": workflow_data["summary"],
        "ranked_workflows": workflow_data.get("ranked_workflows", []),
        "supplier_memory": supplier_data,
        "approval_memory": approval_data,
        "inventory_memory": inventory_data,
        "customer_memory": customer_data,
    }
