from datetime import datetime
from typing import Optional


class DelayDetector:
    @staticmethod
    def is_delayed(
        supplier_eta: Optional[datetime],
        expected_delivery: Optional[datetime],
    ) -> bool:
        if not supplier_eta or not expected_delivery:
            return False
        return supplier_eta.date() > expected_delivery.date()

    @staticmethod
    def delay_days(
        supplier_eta: Optional[datetime],
        expected_delivery: Optional[datetime],
    ) -> int:
        if not supplier_eta or not expected_delivery:
            return 0
        return max((supplier_eta.date() - expected_delivery.date()).days, 0)
