"""Async engine and session factory; nothing is created or connected on import."""

from sqlalchemy import Pool
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# psycopg connection parameters, shared with the synchronous engine in migrations/env.py.
CONNECT_ARGS = {
    "connect_timeout": 5,
    # Sessions work in UTC whatever the server default is (docs/datetime.md).
    "options": "-c timezone=UTC",
}


def create_engine(url: str, *, poolclass: type[Pool] | None = None) -> AsyncEngine:
    """Create an engine for a `postgresql+psycopg` URL.

    `poolclass` replaces the default pool: tests pass `NullPool`, because async
    connections cannot be reused in the event loop of another test.
    """
    return create_async_engine(
        url,
        connect_args=CONNECT_ARGS,
        # The database container may restart; check a pooled connection before using it.
        pool_pre_ping=True,
        poolclass=poolclass,
    )


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create a factory of sessions bound to the engine."""
    # Expired attributes would be reloaded implicitly on access, which fails in async code.
    return async_sessionmaker(engine, expire_on_commit=False)
