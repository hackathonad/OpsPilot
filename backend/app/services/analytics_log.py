from app.models.analytics_log import AnalyticsLog
from app.schemas.analytics_log import AnalyticsLogCreate, AnalyticsLogUpdate
from app.repositories.analytics_log import analytics_log_repository
from app.services.base import BaseService

class AnalyticsLogService(BaseService[AnalyticsLog, AnalyticsLogCreate, AnalyticsLogUpdate]):
    # Add business logic/methods unique to AnalyticsLog here
    pass

analytics_log_service = AnalyticsLogService(analytics_log_repository)
