from datetime import UTC, datetime

import pytest

from app.runtime import configure_runtime
from tests.clock import ManualClock


def pytest_configure(config: pytest.Config) -> None:
    # Runs before any test or fixture creates an event loop. pytest-asyncio's default
    # "event_loop_policy" fixture returns the global policy, so its loops follow it.
    configure_runtime()


@pytest.fixture
def clock() -> ManualClock:
    """Clock fixed at an arbitrary moment; tests that depend on the date create their own."""
    return ManualClock(datetime(2026, 1, 15, 12, 0, tzinfo=UTC))
