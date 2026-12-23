"""Test database: recreation with migrations and sessions that leave nothing behind.

The functions take a SQLAlchemy `URL`, not a string: pytest prints function arguments in
tracebacks, and only the `URL` representation hides the password.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db.engine import create_session_factory

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"
TEST_DATABASE_SUFFIX = "_test"


class DatabaseSetupError(Exception):
    """The test database cannot be prepared; the message never contains the password."""


def get_test_database_name(url: URL) -> str:
    """Return the database name, or fail if the URL may point to a non-test database."""
    name = url.database or ""
    if not name.endswith(TEST_DATABASE_SUFFIX):
        raise DatabaseSetupError(
            f"TEST_DATABASE_URL points to database {name!r}, but the test database is dropped "
            f"on every run, so its name must end with {TEST_DATABASE_SUFFIX!r}"
        )
    if "dbname" in url.query:
        # This parameter would override the database name that was just checked.
        raise DatabaseSetupError("TEST_DATABASE_URL must not contain the 'dbname' parameter")
    return name


def recreate_test_database(url: URL) -> None:
    """Drop and create the test database; its name is checked before connecting."""
    name = get_test_database_name(url)
    # A database cannot be dropped from a connection to itself, hence the service database.
    service_url = url.set(drivername="postgresql", database="postgres")
    try:
        connection = psycopg.connect(
            service_url.render_as_string(hide_password=False),
            autocommit=True,  # CREATE and DROP DATABASE cannot run in a transaction.
            connect_timeout=5,
        )
    except psycopg.OperationalError as error:
        # "from None": the original traceback would show the connection string.
        raise DatabaseSetupError(
            f"Cannot connect to PostgreSQL at {url.host}:{url.port or 5432} to create the test "
            f"database {name!r}. Is it running? Start it with: docker compose up -d db\n{error}"
        ) from None
    with connection:
        identifier = sql.Identifier(name)
        # FORCE closes connections left by an interrupted run or a database client.
        connection.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(identifier))
        connection.execute(sql.SQL("CREATE DATABASE {}").format(identifier))


def apply_migrations(url: URL) -> None:
    """Upgrade the database to the latest migration."""
    config = Config(ALEMBIC_INI)
    config.attributes["database_url"] = url.render_as_string(hide_password=False)
    command.upgrade(config, "head")


@asynccontextmanager
async def rolled_back_session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Open a session whose changes, committed ones included, are rolled back on exit."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            # commit() and rollback() in the code under test end only a savepoint.
            async with create_session_factory(engine)(
                bind=connection, join_transaction_mode="create_savepoint"
            ) as session:
                yield session
        finally:
            await transaction.rollback()
