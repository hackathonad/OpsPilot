from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Optional


def _tokenize(value: str) -> set[str]:
    tokens = [token.strip().lower() for token in value.replace("/", " ").replace("-", " ").split()]
    return {token for token in tokens if token}


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def _normalize_distance(left: float, right: float, scale: float) -> float:
    if scale <= 0:
        return 1.0
    return max(0.0, 1.0 - min(abs(left - right) / scale, 1.0))


@dataclass
class WorkflowProfile:
    workflow_log_id: int
    workflow_name: str
    status: str
    trigger_type: str
    agent_types: set[str]
    signature: set[str]
    numeric: Dict[str, float]
    last_seen: datetime


def score_similarity(current: WorkflowProfile, historical: WorkflowProfile) -> float:
    text_score = _jaccard(current.signature, historical.signature)
    agent_score = _jaccard(current.agent_types, historical.agent_types)
    status_score = 1.0 if current.status == historical.status else 0.25
    trigger_score = 1.0 if current.trigger_type == historical.trigger_type else 0.4

    duration_score = _normalize_distance(
        current.numeric.get("avg_execution_time_ms", 0.0),
        historical.numeric.get("avg_execution_time_ms", 0.0),
        scale=max(current.numeric.get("avg_execution_time_ms", 0.0), historical.numeric.get("avg_execution_time_ms", 0.0), 1.0),
    )
    failure_score = _normalize_distance(
        current.numeric.get("failed_executions", 0.0),
        historical.numeric.get("failed_executions", 0.0),
        scale=max(current.numeric.get("execution_count", 0.0), historical.numeric.get("execution_count", 0.0), 1.0),
    )
    inventory_score = _normalize_distance(
        current.numeric.get("inventory_shortage_count", 0.0),
        historical.numeric.get("inventory_shortage_count", 0.0),
        scale=max(current.numeric.get("inventory_shortage_count", 0.0), historical.numeric.get("inventory_shortage_count", 0.0), 1.0),
    )
    supplier_score = _normalize_distance(
        current.numeric.get("supplier_delay_count", 0.0),
        historical.numeric.get("supplier_delay_count", 0.0),
        scale=max(current.numeric.get("supplier_delay_count", 0.0), historical.numeric.get("supplier_delay_count", 0.0), 1.0),
    )

    combined = (
        text_score * 0.28
        + agent_score * 0.18
        + status_score * 0.12
        + trigger_score * 0.08
        + duration_score * 0.14
        + failure_score * 0.10
        + inventory_score * 0.05
        + supplier_score * 0.05
    )
    return round(max(0.0, min(1.0, combined)), 4)


def rank_similar_workflows(current: WorkflowProfile, history: Iterable[WorkflowProfile]) -> List[Dict[str, float | int | str]]:
    ranked: List[Dict[str, float | int | str]] = []
    for profile in history:
        similarity = score_similarity(current, profile)
        ranked.append(
            {
                "workflow_log_id": profile.workflow_log_id,
                "workflow_name": profile.workflow_name,
                "status": profile.status,
                "trigger_type": profile.trigger_type,
                "similarity_score": similarity,
                "last_seen": profile.last_seen.isoformat(),
            }
        )
    ranked.sort(key=lambda item: (-float(item["similarity_score"]), str(item["workflow_name"])) )
    return ranked
