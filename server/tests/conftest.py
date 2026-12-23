from collections.abc import AsyncIterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import URL, NullPool, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db.engine import create_engine
from app.runtime import configure_runtime
from app.settings import get_settings
from tests.clock import ManualClock
from tests.database import (
    DatabaseSetupError,
    apply_migrations,
    recreate_test_database,
    rolled_back_session,
)


def pytest_configure(config: pytest.Config) -> None:
    # Runs before any test or fixture creates an event loop. pytest-asyncio's default
    # "event_loop_policy" fixture returns the global policy, so its loops follow it.
    configure_runtime()


@pytest.fixture
def clock() -> ManualClock:
    """Clock fixed at an arbitrary moment; tests that depend on the date create their own."""
    return ManualClock(datetime(2026, 1, 15, 12, 0, tzinfo=UTC))


@pytest.fixture(scope="session")
def migrated_database() -> URL:
    """URL of the test database, recreated and migrated once per run.

    Not autouse: unit tests must pass without PostgreSQL.
    """
    url = make_url(str(get_settings().test_database_url))
    try:
        recreate_test_database(url)
    except DatabaseSetupError as error:
        # pytest.fail() would chain the exceptions and print the same message twice.
        raise pytest.fail.Exception(str(error), pytrace=False) from None
    apply_migrations(url)
    return url


@pytest.fixture
async def db_engine(migrated_database: URL) -> AsyncIterator[AsyncEngine]:
    """Engine of the test database; commits on its own connections are not rolled back."""
    # NullPool: every test has its own event loop, and async connections are bound to a loop.
    engine = create_engine(
        migrated_database.render_as_string(hide_password=False), poolclass=NullPool
    )
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Session of the test database; everything done in it is rolled back after the test."""
    async with rolled_back_session(db_engine) as session:
        yield session
