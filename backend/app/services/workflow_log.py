from app.models.workflow_log import WorkflowLog
from app.schemas.workflow_log import WorkflowLogCreate, WorkflowLogUpdate
from app.repositories.workflow_log import workflow_log_repository
from app.services.base import BaseService

class WorkflowLogService(BaseService[WorkflowLog, WorkflowLogCreate, WorkflowLogUpdate]):
    # Add business logic/methods unique to WorkflowLog here
    pass

workflow_log_service = WorkflowLogService(workflow_log_repository)
