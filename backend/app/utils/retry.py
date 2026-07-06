import asyncio
import functools
from typing import Callable, TypeVar, Any
from app.core.logging import logger

T = TypeVar("T")


async def with_retry(
    fn: Callable[..., Any],
    *args,
    max_attempts: int = 3,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,),
    **kwargs,
) -> Any:
    """
    Async exponential-backoff retry wrapper.

    Args:
        fn: Async callable to retry.
        *args: Positional arguments forwarded to fn.
        max_attempts: Maximum number of attempts (default 3).
        backoff_factor: Multiplied each retry: 1s, 2s, 4s… (default 2.0).
        exceptions: Tuple of exception types to retry on.
        **kwargs: Keyword arguments forwarded to fn.

    Returns:
        The return value of fn on success.

    Raises:
        The last exception if all attempts fail.
    """
    last_exc: Exception | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            return await fn(*args, **kwargs)
        except exceptions as exc:
            last_exc = exc
            if attempt == max_attempts:
                logger.error(
                    f"[Retry] All {max_attempts} attempts failed for {fn.__name__}: {exc}"
                )
                break
            wait = backoff_factor ** (attempt - 1)
            logger.warning(
                f"[Retry] Attempt {attempt}/{max_attempts} failed for {fn.__name__}: {exc}. "
                f"Retrying in {wait:.1f}s…"
            )
            await asyncio.sleep(wait)

    raise last_exc
