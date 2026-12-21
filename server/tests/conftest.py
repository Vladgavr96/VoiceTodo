import pytest

from app.runtime import configure_runtime


def pytest_configure(config: pytest.Config) -> None:
    # Runs before any test or fixture creates an event loop. pytest-asyncio's default
    # "event_loop_policy" fixture returns the global policy, so its loops follow it.
    configure_runtime()
