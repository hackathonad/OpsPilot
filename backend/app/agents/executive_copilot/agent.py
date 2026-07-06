from __future__ import annotations

from typing import Any, Dict, Optional
from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.base_agent import BaseAgent, AgentMetadata, AgentOutput
from app.agents.executive_copilot.context_builder import build_context
from app.agents.executive_copilot.query_engine import query_engine, QueryResult
from app.agents.executive_copilot.response_builder import build_response
from app.agents.executive_copilot.schemas import (
    ExecutiveCopilotChatRequest,
    ExecutiveCopilotHistoryResponse,
    ExecutiveCopilotResponse,
    ExecutiveCopilotSource,
    ExecutiveCopilotTurn,
)
from app.core.logging import logger
from app.models.agent_execution import AgentExecution


class ExecutiveCopilotAgent(BaseAgent):
    @property
    def metadata(self) -> AgentMetadata:
        return AgentMetadata(
            name="Executive Copilot",
            role="Executive Operations Assistant",
            description=(
                "Answers natural-language questions about today’s operations, workflows, procurement, "
                "approvals, suppliers, inventory, and customer responses using live backend data."
            ),
            agent_type="executive_copilot",
            version="1.0.0",
            next_agent=None,
            supported_intents=[
                "today_summary",
                "workflow_failure",
                "procurement_decision",
                "approval_decision",
                "supplier_delay",
                "inventory_question",
                "supplier_question",
                "workflow_question",
                "recommendations",
            ],
        )

    async def execute(self, input_data: Dict[str, Any], db: Optional[Session] = None) -> AgentOutput:
        normalized = self.validate(input_data).model_dump()
        return await super().execute(normalized, db=db)

    def validate(self, input_data: Dict[str, Any]) -> ExecutiveCopilotChatRequest:
        try:
            return ExecutiveCopilotChatRequest(**(input_data or {}))
        except Exception as exc:
            raise ValueError(f"Invalid input for Executive Copilot: {exc}")

    def health_check(self, db: Optional[Session] = None) -> Dict[str, Any]:
        return {
            "healthy": True,
            "database_connected": db is not None,
            "agent_type": self.metadata.agent_type,
        }

    def publish_event(
        self,
        db: Optional[Session],
        workflow_log_id: Optional[int],
        event: str,
        message: str,
    ) -> None:
        if workflow_log_id and db is not None:
            logger.info(f"[{self.metadata.name}] {event}: {message}")
        else:
            logger.info(f"[{self.metadata.name}] {event}: {message}")

    def log_execution(self, payload: ExecutiveCopilotChatRequest, output_data: Dict[str, Any]) -> None:
        logger.info(
            f"[{self.metadata.name}] question='{payload.question[:80]}', intent={output_data.get('intent')}, confidence={output_data.get('confidence', 0):.2f}"
        )

    async def execute_core(
        self, input_data: Dict[str, Any], db: Optional[Session] = None
    ) -> AgentOutput:
        payload = self.validate(input_data)
        conversation_id = payload.conversation_id or f"copilot-{uuid4().hex[:12]}"

        self.publish_event(db, None, "EXECUTIVE_COPILOT_STARTED", f"Question received: {payload.question}")

        query_result: QueryResult = query_engine.collect(db, payload.question, limit=payload.limit)
        bundle = build_context(query_result, payload.question)
        response: ExecutiveCopilotResponse = build_response(payload.question, bundle)
        response.conversation_id = conversation_id

        output_data = response.model_dump()
        output_data["conversation_id"] = conversation_id
        output_data["sources"] = [source.model_dump() for source in response.sources]
        output_data["suggestions"] = [suggestion.model_dump() for suggestion in response.suggestions]
        output_data["timestamp"] = response.timestamp.isoformat()

        self.log_execution(payload, output_data)
        self.publish_event(db, None, "EXECUTIVE_COPILOT_COMPLETED", f"Answered with confidence {response.confidence:.2f}")

        try:
            ExecutiveCopilotResponse.model_validate(output_data)
        except Exception as exc:
            raise ValueError(f"Executive Copilot output validation failed: {exc}")

        return AgentOutput(
            success=True,
            data=output_data,
            confidence=response.confidence,
            next_agent=None,
            tokens_used=0,
            llm_provider="deterministic",
            model_used="rules-v1",
        )

    def build_history(self, db: Optional[Session], limit: int = 20, conversation_id: Optional[str] = None) -> ExecutiveCopilotHistoryResponse:
        if db is None:
            return ExecutiveCopilotHistoryResponse(items=[], total=0)

        query = db.query(AgentExecution).filter(AgentExecution.agent_type == self.metadata.agent_type)
        records = query.order_by(AgentExecution.created_at.desc()).all()
        if conversation_id:
            records = [
                record
                for record in records
                if (record.input_data or {}).get("conversation_id") == conversation_id
            ]
        records = records[:limit]

        items = []
        for record in records:
            data = record.output_data or {}
            sources = [source for source in data.get("sources", []) if isinstance(source, dict)]
            items.append(
                ExecutiveCopilotTurn(
                    execution_id=record.id,
                    question=(record.input_data or {}).get("question", ""),
                    answer=data.get("answer", ""),
                    confidence=float(data.get("confidence", 0.0)),
                    sources=[ExecutiveCopilotSource.model_validate(source) for source in sources],
                    created_at=record.created_at,
                    intent=data.get("intent", "today_summary"),
                )
            )

        return ExecutiveCopilotHistoryResponse(items=items, total=len(items))


executive_copilot_agent = ExecutiveCopilotAgent()
