"""Injectable source of the current time: the only place in `app/` that reads the system clock."""

from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    """Source of the current time (docs/datetime.md)."""

    def now(self) -> datetime:
        """Return the current moment as a timezone-aware `datetime` in UTC."""
        ...


class SystemClock:
    """Clock backed by the operating system."""

    def now(self) -> datetime:
        return datetime.now(UTC)
