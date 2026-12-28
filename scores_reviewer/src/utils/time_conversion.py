"""Time conversion shared by every parser."""

from datetime import datetime
from zoneinfo import ZoneInfo

EASTERN_TIME = ZoneInfo("America/New_York")


def utc_to_eastern(utc_text: str) -> datetime:
    """Convert a UTC time such as "2026-01-12T01:20:00Z" to US Eastern time.

    Raises ValueError if the text is not a time or does not include its time zone.
    """
    utc_time = datetime.fromisoformat(utc_text)
    if utc_time.tzinfo is None:
        raise ValueError(f"time without time zone: {utc_text}")
    return utc_time.astimezone(EASTERN_TIME)
