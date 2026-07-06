from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Tuple

from app.agents.executive_copilot.context_builder import ContextBundle, build_suggestions_from_context
from app.agents.executive_copilot.schemas import (
    ExecutiveCopilotResponse,
    ExecutiveCopilotSuggestion,
    ExecutiveCopilotSource,
)


def _format_sources(sources: List[ExecutiveCopilotSource]) -> List[Dict[str, Any]]:
    return [source.model_dump() for source in sources]


def _first_or_none(items: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    return items[0] if items else None


def build_response(question: str, bundle: ContextBundle) -> ExecutiveCopilotResponse:
    context = bundle.context
    sections = context.sections
    summary = context.summary
    intent = context.intent

    answer = _build_answer(question, intent, summary, sections)
    suggestions = [ExecutiveCopilotSuggestion(**item) for item in build_suggestions_from_context(context)]

    confidence = min(0.98, bundle.coverage_score)
    if intent in {"workflow_failure", "supplier_delay", "inventory_question", "procurement_decision", "approval_decision"}:
        confidence = min(0.99, confidence + 0.05)

    return ExecutiveCopilotResponse(
        conversation_id="",
        question=question,
        answer=answer,
        confidence=round(confidence, 2),
        intent=intent,
        sources=_format_sources(context.sources),
        suggestions=suggestions,
        summary=summary,
        timestamp=datetime.utcnow(),
    )


def _build_answer(question: str, intent: str, summary: Dict[str, Any], sections: Dict[str, Any]) -> str:
    if intent == "workflow_failure":
        failed_workflows = sections.get("failed_workflows", [])
        failed_executions = sections.get("failed_executions", [])
        if not failed_workflows and not failed_executions:
            return "I did not find any failed workflows or failed agent executions in the current window."
        lines = [
            f"I found {summary.get('failed_workflows', 0)} failed workflow(s) and {summary.get('failed_executions', 0)} failed execution(s).",
        ]
        if failed_workflows:
            top = failed_workflows[0]
            lines.append(
                f"The most recent failure was '{top['workflow_name']}' ({top['status']}) triggered by {top['trigger_type']}."
            )
        if failed_executions:
            top_exec = failed_executions[0]
            error = top_exec.get("error_message") or "an unspecified error"
            lines.append(f"The latest failed agent was {top_exec['agent_name']} because of {error}.")
        lines.append("Recommended action: inspect the failed execution logs, then retry or route the workflow to the appropriate recovery path.")
        return " ".join(lines)

    if intent == "procurement_decision":
        po_list = sections.get("procurement", {}).get("purchase_orders", [])
        if not po_list:
            return "I did not find recent procurement decisions in the current time window."
        top = po_list[0]
        return (
            f"Procurement is currently centered on {len(po_list)} recent purchase order(s). The latest PO {top['po_number']} is {top['status']} for {top['supplier_name'] or 'an unknown supplier'} at {top['total_amount']:.2f}. "
            f"These decisions are typically driven by stock shortages, supplier reliability, and expected delivery timing."
        )

    if intent == "approval_decision":
        approvals = summary.get("approval_decisions", {})
        total = approvals.get("total", 0)
        if total == 0:
            return "I could not find recent approval decisions in the current window."
        return (
            f"Recent approval activity shows {approvals.get('auto_approved', 0)} auto-approved and {approvals.get('manual_review', 0)} manual review case(s) across {total} approval execution(s). "
            f"This suggests the approval threshold is currently being applied as expected, with manual oversight reserved for higher-risk orders."
        )

    if intent == "supplier_delay":
        delayed = sections.get("delayed_purchase_orders", [])
        if not delayed:
            return "I did not find any delayed purchase orders or supplier delay signals in the current window."
        top = delayed[0]
        return (
            f"There are {len(delayed)} delayed purchase order(s). The most recent one is {top['po_number']} from {top.get('supplier_name') or 'an unknown supplier'}, currently marked {top['status']}. "
            f"Recommended action: contact the supplier, confirm the revised ETA, and re-route any customer commitments that depend on this stock."
        )

    if intent == "inventory_question":
        low_stock = sections.get("inventory", {}).get("low_stock", [])
        if not low_stock:
            return "Inventory is currently stable in the monitored window. I did not find any low-stock items that need immediate attention."
        top = low_stock[0]
        return (
            f"Inventory pressure is highest on {top['product_name']} (SKU {top['sku']}) with {top['available_stock']} unit(s) on hand versus a reorder threshold of {top['reorder_threshold']}. "
            f"Recommended action: reorder now and increase safety stock if demand is still trending upward."
        )

    if intent == "supplier_question":
        supplier_counts = sections.get("supplier", {}).get("supplier_counts", {})
        if not supplier_counts:
            return "I do not have enough supplier activity in the current window to compare suppliers yet."
        supplier_name = max(supplier_counts, key=supplier_counts.get)
        return (
            f"The most active supplier in the current window is {supplier_name}, with {supplier_counts[supplier_name]} purchase order(s). "
            f"Review delayed supplier counts and reply history before deciding whether to keep, re-rank, or replace the supplier."
        )

    if intent == "recommendations":
        recommendations = []
        if summary.get("failed_workflows", 0):
            recommendations.append("Review the failing workflow steps and add tighter exception handling where errors repeat.")
        if summary.get("inventory_pressure", 0):
            recommendations.append("Replenish low-stock inventory and protect fast-moving items with higher safety stock.")
        if summary.get("delayed_purchase_orders", 0):
            recommendations.append("Escalate delayed suppliers and update customer commitments tied to the delayed orders.")
        if summary.get("approval_decisions", {}).get("manual_review", 0):
            recommendations.append("Increase the approval threshold or streamline manual checks to reduce queue buildup.")
        if not recommendations:
            recommendations.append("Operational signals look stable. Keep monitoring workflows, suppliers, and inventory daily.")
        return " ".join(f"{index + 1}. {item}" for index, item in enumerate(recommendations[:4]))

    if intent == "workflow_question":
        return (
            f"Today the system tracked {summary.get('today', {}).get('workflow_count', 0)} workflow log(s) and {summary.get('today', {}).get('execution_count', 0)} agent execution(s). "
            f"{summary.get('today', {}).get('completed_workflows', 0)} completed successfully, {summary.get('today', {}).get('failed_workflows', 0)} failed, and {summary.get('today', {}).get('running_workflows', 0)} are still running."
        )

    # Default executive summary
    today = summary.get("today", {})
    return (
        f"Today's operations show {today.get('completed_workflows', 0)} completed workflow(s), {today.get('failed_workflows', 0)} failed workflow(s), and {today.get('low_stock_items', 0)} low-stock item(s). "
        f"There are {today.get('delayed_purchase_orders', 0)} delayed purchase order(s) and {today.get('customer_response_count', 0)} customer response(s) in the latest window. "
        f"Recommended next step: resolve the failed workflows, reorder low stock inventory, and follow up on delayed suppliers before the day closes."
    )
