from app.models.workflow_log import WorkflowLog
from app.schemas.workflow_log import WorkflowLogCreate, WorkflowLogUpdate
from app.repositories.base import BaseRepository

class WorkflowLogRepository(BaseRepository[WorkflowLog, WorkflowLogCreate, WorkflowLogUpdate]):
    pass

workflow_log_repository = WorkflowLogRepository(WorkflowLog)
