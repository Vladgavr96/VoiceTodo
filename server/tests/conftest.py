"""Shared fixtures.

Database strategy (docs/adr/0005-test-database.md): a dedicated test database is
recreated once per run, migrations are applied once, and every test runs inside an
outer transaction that is rolled back afterwards.
"""

from collections.abc import AsyncIterator, Iterator

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from psycopg import sql
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession, create_async_engine

from app.main import create_app
from app.runtime import configure_event_loop
from app.settings import SERVER_DIR, get_settings

configure_event_loop()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


@pytest.fixture(scope="session")
def test_database_url() -> Iterator[str]:
    """Recreate the test database and apply all migrations once per test run."""
    url = make_url(str(get_settings().test_database_url))
    database = url.database
    if not database or not database.endswith("_test"):
        pytest.fail(f"TEST_DATABASE_URL must name a *_test database, got {database!r}")

    admin_conninfo = url.set(drivername="postgresql", database="postgres").render_as_string(
        hide_password=False
    )
    try:
        with psycopg.connect(admin_conninfo, autocommit=True, connect_timeout=5) as conn:
            conn.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(database))
            )
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
    except psycopg.OperationalError as exc:
        pytest.fail(f"PostgreSQL is not reachable; run `docker compose up -d db`. {exc}")

    rendered = url.render_as_string(hide_password=False)
    config = Config(str(SERVER_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", rendered.replace("%", "%%"))
    command.upgrade(config, "head")
    yield rendered


@pytest.fixture(scope="session")
async def db_engine(test_database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(test_database_url)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_connection(db_engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    async with db_engine.connect() as connection:
        transaction = await connection.begin()
        try:
            yield connection
        finally:
            await transaction.rollback()


@pytest.fixture
async def db_session(db_connection: AsyncConnection) -> AsyncIterator[AsyncSession]:
    # Commits inside the code under test only release savepoints; the outer
    # transaction is rolled back by db_connection.
    async with AsyncSession(
        bind=db_connection, join_transaction_mode="create_savepoint", expire_on_commit=False
    ) as session:
        yield session
