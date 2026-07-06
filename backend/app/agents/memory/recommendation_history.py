from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.agent_execution import AgentExecution


def get_memory_executions(db: Optional[Session], limit: int = 20) -> List[AgentExecution]:
    if db is None:
        return []
    return (
        db.query(AgentExecution)
        .filter(AgentExecution.agent_type == "memory")
        .order_by(AgentExecution.created_at.desc())
        .limit(limit)
        .all()
    )


def serialize_memory_execution(execution: AgentExecution) -> Dict[str, Any]:
    output = execution.output_data or {}
    return {
        "execution_id": execution.id,
        "workflow_log_id": execution.workflow_log_id,
        "created_at": execution.created_at.isoformat() if execution.created_at else None,
        "confidence_score": execution.confidence_score,
        "output_data": output,
    }


def get_latest_snapshot(db: Optional[Session]) -> Dict[str, Any]:
    records = get_memory_executions(db, limit=1)
    if not records:
        return {}
    return records[0].output_data or {}


def build_memory_history(db: Optional[Session], limit: int = 20) -> Dict[str, Any]:
    records = get_memory_executions(db, limit=limit)
    items = [serialize_memory_execution(record) for record in records]
    return {"items": items, "total": len(items)}
