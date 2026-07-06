from __future__ import annotations

import json
from typing import Optional

from sqlalchemy.orm import Session

from app.agents.analytics.schemas import KPIResult
from app.models.agent_execution import AgentExecution
from app.models.workflow_log import WorkflowLog


def _as_dict(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}
    return {}


def calculate_kpis(db: Optional[Session]) -> KPIResult:
    if db is None:
        return KPIResult(
            total_workflows=0,
            successful_workflows=0,
            failed_workflows=0,
            average_execution_time_ms=0.0,
            average_tokens_used=0.0,
            auto_approval_rate=0.0,
            manual_approval_rate=0.0,
            workflow_success_percentage=0.0,
            total_executions=0,
            approval_executions=0,
        )

    workflows = db.query(WorkflowLog).all()
    executions = db.query(AgentExecution).all()

    total_workflows = len(workflows)
    successful_workflows = sum(1 for workflow in workflows if workflow.status == "completed")
    failed_workflows = sum(1 for workflow in workflows if workflow.status == "failed")

    timed_executions = [execution.execution_time_ms for execution in executions if execution.execution_time_ms is not None]
    token_executions = [execution.tokens_used for execution in executions if execution.tokens_used is not None]

    average_execution_time_ms = (
        round(sum(timed_executions) / len(timed_executions), 2) if timed_executions else 0.0
    )
    average_tokens_used = (
        round(sum(token_executions) / len(token_executions), 2) if token_executions else 0.0
    )

    approval_executions = [execution for execution in executions if execution.agent_type == "approval"]
    auto_approved = 0
    manual_review = 0
    for execution in approval_executions:
        output_data = _as_dict(execution.output_data)
        if output_data.get("auto_approved") is True:
            auto_approved += 1
        if output_data.get("requires_manual_review") is True:
            manual_review += 1

    approval_total = len(approval_executions)
    auto_approval_rate = round((auto_approved / approval_total) * 100, 2) if approval_total else 0.0
    manual_approval_rate = round((manual_review / approval_total) * 100, 2) if approval_total else 0.0
    workflow_success_percentage = (
        round((successful_workflows / total_workflows) * 100, 2) if total_workflows else 0.0
    )

    return KPIResult(
        total_workflows=total_workflows,
        successful_workflows=successful_workflows,
        failed_workflows=failed_workflows,
        average_execution_time_ms=average_execution_time_ms,
        average_tokens_used=average_tokens_used,
        auto_approval_rate=auto_approval_rate,
        manual_approval_rate=manual_approval_rate,
        workflow_success_percentage=workflow_success_percentage,
        total_executions=len(executions),
        approval_executions=approval_total,
    )
