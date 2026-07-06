from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.agents.inventory.workflow_event_logger import WorkflowEventLogger
from app.agents.supervisor.state_machine import WorkflowState
from app.models.workflow_log import WorkflowLog


class FailureManager:
    @staticmethod
    def record_failure(
        db: Session,
        workflow_log: WorkflowLog,
        *,
        current_agent: Optional[str],
        error: Exception | str,
        retry_count: int = 0,
    ) -> None:
        error_message = str(error)
        WorkflowEventLogger.log_event(
            db,
            workflow_log.id,
            "SUPERVISOR_FAILURE_RECORDED",
            (
                f"Agent={current_agent or 'unknown'} failed. "
                f"RetryCount={retry_count}. Error={error_message}"
            ),
        )
        workflow_log.status = WorkflowState.FAILED.value
        workflow_log.completed_at = datetime.utcnow()
        db.add(workflow_log)
        db.commit()
