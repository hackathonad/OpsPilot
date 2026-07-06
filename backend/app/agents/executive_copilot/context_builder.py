from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from app.agents.executive_copilot.query_engine import QueryResult
from app.agents.executive_copilot.schemas import ExecutiveCopilotContext, ExecutiveCopilotSource


@dataclass
class ContextBundle:
    context: ExecutiveCopilotContext
    coverage_score: float


def build_context(query_result: QueryResult, question: str) -> ContextBundle:
    sections = query_result.sections
    summary = query_result.summary
    sources = list(query_result.sources)

    context = ExecutiveCopilotContext(
        question=question,
        intent=query_result.intent,
        time_window_days=query_result.time_window_days,
        summary=summary,
        sections=sections,
        sources=sources,
    )

    coverage_score = min(0.98, 0.55 + len(sources) * 0.04 + len(sections.keys()) * 0.02)
    return ContextBundle(context=context, coverage_score=round(coverage_score, 2))


def build_suggestions_from_context(context: ExecutiveCopilotContext) -> List[Dict[str, Any]]:
    suggestions: List[Dict[str, Any]] = []

    low_stock = context.sections.get("inventory", {}).get("low_stock", [])
    if low_stock:
        top = low_stock[0]
        suggestions.append({
            "question": f"What should we reorder for {top['product_name']}?",
            "category": "inventory",
            "description": "Drill into stock pressure and replenish actions.",
        })

    failed = context.summary.get("failed_workflows", 0)
    if failed:
        suggestions.append({
            "question": "Why did the latest workflows fail?",
            "category": "workflow",
            "description": "Inspect execution errors and bottlenecks.",
        })

    delayed = context.summary.get("delayed_purchase_orders", 0)
    if delayed:
        suggestions.append({
            "question": "Which suppliers are delaying purchase orders?",
            "category": "supplier",
            "description": "Review late suppliers and shipment exceptions.",
        })

    approvals = context.summary.get("approval_decisions", {})
    if approvals.get("manual_review", 0) or approvals.get("auto_approved", 0):
        suggestions.append({
            "question": "Why were recent approvals auto-approved or escalated?",
            "category": "approval",
            "description": "Understand approval behavior and thresholds.",
        })

    suggestions.append({
        "question": "Summarize today's operations.",
        "category": "summary",
        "description": "Get a concise executive briefing.",
    })

    return suggestions[:5]
