from app.models.analytics_log import AnalyticsLog
from app.schemas.analytics_log import AnalyticsLogCreate, AnalyticsLogUpdate
from app.repositories.base import BaseRepository

class AnalyticsLogRepository(BaseRepository[AnalyticsLog, AnalyticsLogCreate, AnalyticsLogUpdate]):
    pass

analytics_log_repository = AnalyticsLogRepository(AnalyticsLog)
