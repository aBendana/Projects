"""HTTP error handling and retry timing."""

import httpx

TEMPORARY_STATUS_CODES = {429, 500, 502, 503, 504}


def describe_error(error: Exception) -> str:
    """Return a short reason, such as "HTTP 404"."""
    if isinstance(error, httpx.HTTPStatusError):
        return f"HTTP {error.response.status_code}"
    return str(error) or type(error).__name__


def is_temporary(error: httpx.HTTPError) -> bool:
    """Return True if trying again could work."""
    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code in TEMPORARY_STATUS_CODES
    if isinstance(error, httpx.UnsupportedProtocol):
        return False  # The URL is wrong, for example it has no https://
    return isinstance(error, httpx.TransportError)


def get_wait_seconds(error: httpx.HTTPError, attempt: int) -> float:
    """Return how long to wait after a failed attempt (1, 2, 3...).

    Uses the site's Retry-After header if present. Otherwise waits 1, 2, 4... seconds.
    """
    if isinstance(error, httpx.HTTPStatusError):
        retry_after = error.response.headers.get("Retry-After")
        if retry_after is not None:
            # The header can also be a date. We do not support it, so we do not retry.
            return int(retry_after) if retry_after.isdecimal() else float("inf")
    return 2 ** (attempt - 1)
