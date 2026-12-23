from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.clock import Clock, SystemClock
from tests.clock import ManualClock

START = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)


def test_system_clock_returns_utc_time() -> None:
    clock: Clock = SystemClock()

    assert clock.now().tzinfo is UTC


def test_manual_clock_returns_given_time_and_stands_still() -> None:
    clock: Clock = ManualClock(START)

    assert clock.now() == START
    assert clock.now() == START


def test_manual_clock_advances_by_given_delta() -> None:
    clock = ManualClock(START)

    clock.advance(timedelta(hours=1, minutes=30))

    assert clock.now() == datetime(2026, 1, 15, 13, 30, tzinfo=UTC)


def test_manual_clock_rejects_moving_backwards() -> None:
    clock = ManualClock(START)

    with pytest.raises(ValueError, match="only forward"):
        clock.advance(timedelta(seconds=-1))

    assert clock.now() == START


def test_manual_clock_rejects_time_without_timezone() -> None:
    naive_start = START.replace(tzinfo=None)

    with pytest.raises(ValueError, match="timezone-aware"):
        ManualClock(naive_start)


def test_manual_clock_converts_other_timezone_to_utc() -> None:
    clock = ManualClock(datetime(2026, 1, 15, 15, 0, tzinfo=ZoneInfo("Europe/Moscow")))

    assert clock.now() == START
    assert clock.now().tzinfo is UTC


def test_clock_fixture_is_fixed_utc_clock(clock: ManualClock) -> None:
    first = clock.now()

    assert first.tzinfo is UTC
    assert clock.now() == first
