from app.models.approval import Approval
from app.schemas.approval import ApprovalCreate, ApprovalUpdate
from app.repositories.approval import approval_repository
from app.services.base import BaseService

class ApprovalService(BaseService[Approval, ApprovalCreate, ApprovalUpdate]):
    # Add business logic/methods unique to Approval here
    pass

approval_service = ApprovalService(approval_repository)
