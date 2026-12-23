"""Manually controlled clock for tests."""

from datetime import UTC, datetime, timedelta


class ManualClock:
    """`Clock` that stands still until a test moves it forward."""

    def __init__(self, start: datetime) -> None:
        if start.utcoffset() is None:
            raise ValueError("ManualClock needs a timezone-aware start time")
        self._now = start.astimezone(UTC)

    def now(self) -> datetime:
        return self._now

    def advance(self, delta: timedelta) -> None:
        if delta < timedelta(0):
            raise ValueError("ManualClock moves only forward")
        self._now += delta
