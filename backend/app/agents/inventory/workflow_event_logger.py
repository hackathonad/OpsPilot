from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from app.models.workflow_log import WorkflowLog
from app.core.logging import logger

class WorkflowEventLogger:
    """Helper to append log traces into the WorkflowLog JSON column."""
    
    @staticmethod
    def log_event(db: Session, workflow_log_id: Optional[int], event: str, message: str) -> None:
        """
        Appends an execution step log message to the WorkflowLog if workflow_log_id is provided.
        """
        if not workflow_log_id:
            logger.debug(f"[WorkflowEventLogger] No workflow_log_id provided. Event: {event} - {message}")
            return
            
        try:
            workflow_log = db.query(WorkflowLog).filter(WorkflowLog.id == workflow_log_id).first()
            if not workflow_log:
                logger.warning(f"[WorkflowEventLogger] WorkflowLog with ID {workflow_log_id} not found.")
                return
                
            entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "event": event,
                "message": message
            }
            
            # Read and copy list to avoid in-place mutation detection failure
            current_logs = list(workflow_log.logs) if workflow_log.logs else []
            current_logs.append(entry)
            
            workflow_log.logs = current_logs
            flag_modified(workflow_log, "logs")
            
            db.add(workflow_log)
            db.commit()
            logger.info(f"[WorkflowLog #{workflow_log_id}] {event}: {message}")
        except Exception as e:
            logger.error(f"[WorkflowEventLogger] Failed to log workflow event: {e}")
            db.rollback()
