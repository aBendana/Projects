"""Tests for the UTC to US Eastern conversion."""

import pytest

from src.utils.time_conversion import utc_to_eastern


@pytest.mark.parametrize(
    ("utc_text", "expected"),
    [
        ("2026-01-12T01:20:00.000Z", "2026-01-11 20:20"),  # Winter: 5 hours less
        ("2026-09-14T00:20:00.000Z", "2026-09-13 20:20"),  # Summer: 4 hours less
        ("2026-11-01T05:30:00Z", "2026-11-01 01:30"),  # Before the clocks change
        ("2026-11-01T18:00:00Z", "2026-11-01 13:00"),  # After the clocks change
        ("2026-01-01T01:15:00Z", "2025-12-31 20:15"),  # Previous year
    ],
)
def test_converts_to_eastern_time(utc_text, expected):
    assert f"{utc_to_eastern(utc_text):%Y-%m-%d %H:%M}" == expected


@pytest.mark.parametrize("text", ["", "not a time", "2026-01-12T01:20:00"])
def test_rejects_invalid_times(text):
    with pytest.raises(ValueError):
        utc_to_eastern(text)
