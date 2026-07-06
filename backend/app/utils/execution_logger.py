import time
from datetime import datetime
from typing import Optional, Any, Dict
from sqlalchemy.orm import Session
from app.models.agent_execution import AgentExecution
from app.core.logging import logger


class ExecutionLogger:
    """
    Context manager that records the start and end of every agent execution
    into the AgentExecution table.

    Usage:
        async with ExecutionLogger(db, agent_name="Customer Intelligence Agent",
                                   agent_type="customer_intelligence",
                                   input_data={...}) as log:
            result = await agent.run(...)
            log.set_output(result, confidence=0.95, next_agent="Inventory Agent")
    """

    def __init__(
        self,
        db: Session,
        agent_name: str,
        agent_type: str,
        input_data: Optional[Dict[str, Any]] = None,
        llm_provider: Optional[str] = None,
        model_used: Optional[str] = None,
        workflow_log_id: Optional[int] = None,
    ):
        self.db = db
        self.agent_name = agent_name
        self.agent_type = agent_type
        self.input_data = input_data
        self.llm_provider = llm_provider
        self.model_used = model_used
        self.workflow_log_id = workflow_log_id
        self._record: Optional[AgentExecution] = None
        self._start_time: float = 0.0

    async def __aenter__(self) -> "ExecutionLogger":
        self._start_time = time.monotonic()
        self._record = AgentExecution(
            agent_name=self.agent_name,
            agent_type=self.agent_type,
            status="started",
            input_data=self.input_data,
            llm_provider=self.llm_provider,
            model_used=self.model_used,
            workflow_log_id=self.workflow_log_id,
        )
        self.db.add(self._record)
        self.db.commit()
        self.db.refresh(self._record)
        logger.info(
            f"[ExecutionLogger] Started execution #{self._record.id} — {self.agent_name}"
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        elapsed_ms = int((time.monotonic() - self._start_time) * 1000)
        if self._record:
            self._record.execution_time_ms = elapsed_ms
            if exc_type is not None:
                self._record.status = "failed"
                self._record.success = False
                self._record.error_message = str(exc_val)[:1000]
                logger.error(
                    f"[ExecutionLogger] Execution #{self._record.id} FAILED in {elapsed_ms}ms: {exc_val}"
                )
            else:
                if self._record.status == "started":
                    self._record.status = "completed"
                    self._record.success = True
                logger.info(
                    f"[ExecutionLogger] Execution #{self._record.id} completed in {elapsed_ms}ms"
                )
            self.db.commit()
        return False  # Do not suppress exceptions

    def set_output(
        self,
        output_data: Dict[str, Any],
        confidence: Optional[float] = None,
        next_agent: Optional[str] = None,
        tokens_used: int = 0,
    ) -> None:
        """Record the agent's structured output. Call this inside the context."""
        if self._record:
            self._record.output_data = output_data
            self._record.confidence_score = confidence
            self._record.next_agent = next_agent
            self._record.tokens_used = tokens_used
            self._record.status = "completed"
            self._record.success = True
            self.db.commit()

    @property
    def execution_id(self) -> Optional[int]:
        return self._record.id if self._record else None
