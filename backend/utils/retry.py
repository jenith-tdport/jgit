"""
Retry logic for external service calls
"""
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
import httpx
import logging

logger = logging.getLogger(__name__)


def create_retry_decorator(
    max_attempts: int = 3,
    min_wait: int = 2,
    max_wait: int = 10,
    exception_types: tuple = (httpx.RequestError, httpx.TimeoutException)
):
    """
    Create a retry decorator with custom parameters

    Args:
        max_attempts: Maximum number of retry attempts
        min_wait: Minimum wait time in seconds
        max_wait: Maximum wait time in seconds
        exception_types: Tuple of exception types to retry on

    Returns:
        Configured retry decorator
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=min_wait, max=max_wait),
        retry=retry_if_exception_type(exception_types),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )


# Default retry decorator for HTTP requests
retry_http = create_retry_decorator()


# Retry decorator for critical operations (more attempts)
retry_critical = create_retry_decorator(
    max_attempts=5,
    min_wait=1,
    max_wait=30
)
