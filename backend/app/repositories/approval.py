from app.models.approval import Approval
from app.schemas.approval import ApprovalCreate, ApprovalUpdate
from app.repositories.base import BaseRepository

class ApprovalRepository(BaseRepository[Approval, ApprovalCreate, ApprovalUpdate]):
    pass

approval_repository = ApprovalRepository(Approval)
