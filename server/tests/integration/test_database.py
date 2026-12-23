from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession

from tests.database import rolled_back_session


async def table_exists(connection: AsyncConnection | AsyncSession, name: str) -> bool:
    query = text("SELECT to_regclass(:name) IS NOT NULL")
    return bool(await connection.scalar(query, {"name": name}))


async def test_session_uses_test_database(db_session: AsyncSession) -> None:
    name = await db_session.scalar(text("SELECT current_database()"))

    assert isinstance(name, str)
    assert name.endswith("_test")


async def test_migrations_are_applied(db_session: AsyncSession) -> None:
    assert await table_exists(db_session, "alembic_version")


async def test_session_time_zone_is_utc(db_session: AsyncSession) -> None:
    assert await db_session.scalar(text("SHOW timezone")) == "UTC"


async def test_timestamptz_keeps_moment_and_time_zone(db_session: AsyncSession) -> None:
    moment = datetime(2026, 1, 15, 12, 0, tzinfo=timezone(timedelta(hours=3)))
    await db_session.execute(text("CREATE TABLE probe (moment timestamptz NOT NULL)"))
    await db_session.execute(text("INSERT INTO probe VALUES (:moment)"), {"moment": moment})

    stored = await db_session.scalar(text("SELECT moment FROM probe"))

    assert isinstance(stored, datetime)
    assert stored.utcoffset() == timedelta(0)
    assert stored == moment


async def test_committed_changes_are_rolled_back_after_session(db_engine: AsyncEngine) -> None:
    async with rolled_back_session(db_engine) as session:
        await session.execute(text("CREATE TABLE probe (id integer)"))
        await session.commit()
        assert await table_exists(session, "probe")

    async with db_engine.connect() as other_connection:
        assert not await table_exists(other_connection, "probe")
