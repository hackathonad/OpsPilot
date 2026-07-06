import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable, TypeVar

from app.core.config import settings
from app.core.logging import logger

T = TypeVar("T")


@dataclass
class RetryDecision:
    should_retry: bool
    retry_count: int
    delay_seconds: float


class RetryManager:
    def __init__(self, max_retries: int | None = None, backoff_factor: float = 2.0):
        self.max_retries = max_retries if max_retries is not None else settings.AGENT_MAX_RETRIES
        self.backoff_factor = backoff_factor

    def get_decision(self, retry_count: int) -> RetryDecision:
        should_retry = retry_count < self.max_retries
        delay = self.backoff_factor ** retry_count if should_retry else 0.0
        return RetryDecision(
            should_retry=should_retry,
            retry_count=retry_count + 1 if should_retry else retry_count,
            delay_seconds=delay,
        )

    async def run(
        self,
        operation_name: str,
        fn: Callable[[], Awaitable[T]],
        on_retry: Callable[[int, Exception], None] | None = None,
    ) -> T:
        retry_count = 0
        while True:
            try:
                return await fn()
            except Exception as exc:
                decision = self.get_decision(retry_count)
                if not decision.should_retry:
                    logger.error(
                        f"[RetryManager] {operation_name} failed after {retry_count} retries: {exc}"
                    )
                    raise
                retry_count = decision.retry_count
                if on_retry:
                    on_retry(retry_count, exc)
                logger.warning(
                    f"[RetryManager] Retrying {operation_name}; attempt={retry_count}, error={exc}"
                )
                await asyncio.sleep(decision.delay_seconds)
