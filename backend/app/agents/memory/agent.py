from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.agents.analytics.agent import operations_analytics_agent
from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.memory.learning_engine import build_learning_snapshot, build_lessons, build_recommendations
from app.agents.memory.recommendation_history import build_memory_history, get_latest_snapshot
from app.agents.memory.schemas import (
    MemoryAgentInput,
    MemoryLessonsResponse,
    MemoryRecommendationsResponse,
    MemoryRetrainResponse,
    MemorySnapshot,
    MemoryWorkflowsResponse,
)
from app.agents.memory.workflow_memory import build_workflow_memory_snapshot
from app.core.logging import logger
from app.models.agent_execution import AgentExecution


class MemoryAgent(BaseAgent):
    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="AI Memory Agent",
            role="Workflow Learning System",
            description=(
                "Learns from completed workflow executions, remembers success and failure patterns, "
                "and suggests better decisions based on historical operational evidence."
            ),
            agent_type="memory",
            version="1.0.0",
            next_agent=None,
            supported_intents=["memory_retrain", "memory_review", "learning_snapshot"],
        )

    async def execute(self, input_data: Dict[str, Any], db: Optional[Session] = None) -> AgentOutput:
        normalized = self.validate(input_data).model_dump()
        return await super().execute(normalized, db=db)

    def validate(self, input_data: Dict[str, Any]) -> MemoryAgentInput:
        try:
            return MemoryAgentInput(**(input_data or {}))
        except Exception as exc:
            raise ValueError(f"Invalid input for Memory Agent: {exc}")

    def health_check(self, db: Optional[Session] = None) -> Dict[str, Any]:
        return {
            "healthy": True,
            "database_connected": db is not None,
            "agent_type": self.metadata.agent_type,
        }

    def publish_event(self, db: Optional[Session], workflow_log_id: Optional[int], event: str, message: str) -> None:
        logger.info(f"[{self.metadata.name}] {event}: {message}")

    def log_execution(self, payload: MemoryAgentInput, output_data: Dict[str, Any]) -> None:
        logger.info(
            f"[{self.metadata.name}] range={payload.range_days}d, workflows={len(output_data.get('workflow_patterns', []))}, lessons={len(output_data.get('lessons_learned', []))}"
        )

    async def execute_core(self, input_data: Dict[str, Any], db: Optional[Session] = None) -> AgentOutput:
        payload = self.validate(input_data)

        analytics_snapshot: Dict[str, Any] = {}
        if db is not None:
            try:
                analytics_output = await operations_analytics_agent.execute_core(
                    {"range_days": payload.range_days, "limit": payload.limit, "supplier_limit": payload.limit},
                    db=db,
                )
                analytics_snapshot = analytics_output.data
            except Exception as exc:
                logger.warning(f"[MemoryAgent] Analytics context unavailable: {exc}")

        snapshot = build_learning_snapshot(
            db,
            range_days=payload.range_days,
            limit=payload.limit,
            current_workflow_log_id=payload.workflow_log_id,
            analytics_snapshot=analytics_snapshot,
        )

        memory_snapshot = MemorySnapshot(
            workflow_patterns=snapshot["workflow_patterns"],
            frequent_failures=snapshot["frequent_failures"],
            frequent_successes=snapshot["frequent_successes"],
            lessons_learned=snapshot["lessons_learned"],
            learned_recommendations=snapshot["learned_recommendations"],
            confidence_improvement=snapshot["confidence_improvement"],
            current_workflow=snapshot.get("current_workflow"),
            retrained_at=snapshot.get("retrained_at"),
            summary=snapshot.get("summary", {}),
        )

        output_data = memory_snapshot.model_dump(mode="json")
        output_data["workflow_history"] = build_memory_history(db, limit=payload.limit)
        output_data["lessons"] = build_lessons(snapshot)
        output_data["recommendations"] = build_recommendations(snapshot)

        self.log_execution(payload, output_data)

        try:
            MemorySnapshot.model_validate(memory_snapshot.model_dump())
        except Exception as exc:
            raise ValueError(f"Memory Agent output validation failed: {exc}")

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=min(0.99, 0.65 + abs(snapshot["confidence_improvement"])),
            next_agent=None,
            tokens_used=0,
            llm_provider="deterministic",
            model_used="rules-v1",
        )

    def retrain(self, db: Optional[Session], payload: MemoryAgentInput, snapshot: Dict[str, Any], output_data: Dict[str, Any]) -> MemoryRetrainResponse:
        latest_execution = (
            db.query(AgentExecution)
            .filter(AgentExecution.agent_type == self.metadata.agent_type)
            .order_by(AgentExecution.created_at.desc())
            .first()
            if db is not None
            else None
        )

        return MemoryRetrainResponse(
            retrained=True,
            snapshot_id=latest_execution.id if latest_execution else None,
            workflow_log_id=payload.workflow_log_id,
            confidence_improvement=snapshot["confidence_improvement"],
            workflows=snapshot["workflow_patterns"],
            lessons=snapshot["lessons_learned"],
            recommendations=snapshot["learned_recommendations"],
            message="Memory agent retrained successfully using workflow history and analytics context.",
        )

    def get_workflows(self, db: Optional[Session], limit: int = 10, workflow_log_id: Optional[int] = None) -> MemoryWorkflowsResponse:
        snapshot = get_latest_snapshot(db)
        if snapshot:
            workflows = snapshot.get("workflow_patterns", [])
            return MemoryWorkflowsResponse(
                items=workflows[:limit],
                total=len(workflows),
                current_workflow=snapshot.get("current_workflow"),
                frequent_failures=snapshot.get("frequent_failures", [])[:limit],
                frequent_successes=snapshot.get("frequent_successes", [])[:limit],
                confidence_improvement=float(snapshot.get("confidence_improvement", 0.0)),
                retrained_at=snapshot.get("retrained_at"),
            )

        fresh = build_workflow_memory_snapshot(db, range_days=90, limit=limit, current_workflow_log_id=workflow_log_id)
        return MemoryWorkflowsResponse(
            items=fresh.get("workflow_patterns", [])[:limit],
            total=len(fresh.get("workflow_patterns", [])),
            current_workflow=fresh.get("current_workflow"),
            frequent_failures=fresh.get("frequent_failures", [])[:limit],
            frequent_successes=fresh.get("frequent_successes", [])[:limit],
            confidence_improvement=float(fresh.get("confidence_improvement", 0.0)),
            retrained_at=fresh.get("retrained_at"),
        )

    def get_lessons(self, db: Optional[Session], limit: int = 10) -> MemoryLessonsResponse:
        snapshot = get_latest_snapshot(db)
        if not snapshot:
            snapshot = build_workflow_memory_snapshot(db, range_days=90, limit=limit)
        lessons = snapshot.get("lessons_learned", [])[:limit]
        return MemoryLessonsResponse(items=lessons, total=len(snapshot.get("lessons_learned", [])))

    def get_recommendations(self, db: Optional[Session], limit: int = 10) -> MemoryRecommendationsResponse:
        snapshot = get_latest_snapshot(db)
        if not snapshot:
            snapshot = build_workflow_memory_snapshot(db, range_days=90, limit=limit)
        recommendations = snapshot.get("learned_recommendations", [])[:limit]
        return MemoryRecommendationsResponse(
            items=recommendations,
            total=len(snapshot.get("learned_recommendations", [])),
            confidence_improvement=float(snapshot.get("confidence_improvement", 0.0)),
        )


memory_agent = MemoryAgent()
