from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.memory.workflow_memory import build_workflow_memory_snapshot
from app.core.logging import logger


def build_learning_snapshot(
    db: Optional[Session],
    *,
    range_days: int = 90,
    limit: int = 10,
    current_workflow_log_id: Optional[int] = None,
    analytics_snapshot: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    snapshot = build_workflow_memory_snapshot(
        db,
        range_days=range_days,
        limit=limit,
        current_workflow_log_id=current_workflow_log_id,
        analytics_snapshot=analytics_snapshot,
    )
    logger.info(
        "[MemoryLearningEngine] Built snapshot with %s patterns, %s lessons and %s recommendations",
        len(snapshot.get("workflow_patterns", [])),
        len(snapshot.get("lessons_learned", [])),
        len(snapshot.get("learned_recommendations", [])),
    )
    return snapshot


def build_lessons(snapshot: Dict[str, Any]) -> list[Dict[str, Any]]:
    lessons = snapshot.get("lessons_learned", [])
    return [lesson.model_dump(mode="json") if hasattr(lesson, "model_dump") else lesson for lesson in lessons]


def build_recommendations(snapshot: Dict[str, Any]) -> list[Dict[str, Any]]:
    recommendations = snapshot.get("learned_recommendations", [])
    return [item.model_dump(mode="json") if hasattr(item, "model_dump") else item for item in recommendations]
