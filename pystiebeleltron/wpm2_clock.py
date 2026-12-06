"""Validate the WPM-2 local calendar and plan non-atomic clock writes."""

from collections.abc import Sequence
from datetime import datetime
from math import isfinite


def clock_datetime(values: Sequence[int | float | None]) -> datetime | None:
    """Return naive local wall time, or None for absent/invalid registers."""
    if len(values) != 5:
        return None
    parts = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value != int(value):
            return None
        parts.append(int(value))
    year, month, day, hour, minute = parts
    if not 0 <= year <= 99:
        return None
    try:
        return datetime(2000 + year, month, day, hour, minute)
    except ValueError:
        return None


def clock_write_plan(current: datetime | None, target: datetime) -> list[tuple[str, int]]:
    """Keep intermediate dates valid when issuing separate register writes."""
    writes: list[tuple[str, int]] = []
    if current is None or current.date() != target.date():
        writes += [("day", 1), ("year", target.year - 2000), ("month", target.month), ("day", target.day)]
    writes += [("hour", target.hour), ("minute", target.minute)]
    return writes
