from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def test_session_runs_in_test_database(db_session: AsyncSession) -> None:
    database = await db_session.scalar(text("SELECT current_database()"))

    assert database is not None
    assert database.endswith("_test")


async def test_migrations_applied(db_session: AsyncSession) -> None:
    # Empty migration history in A0: alembic_version exists but holds no revision.
    exists = await db_session.scalar(text("SELECT to_regclass('alembic_version') IS NOT NULL"))

    assert exists is True


# The pair below fails on the second test if the first test's commit leaked.
async def test_commit_inside_test_is_rolled_back_1(db_session: AsyncSession) -> None:
    await db_session.execute(text("CREATE TABLE committed_probe (id int)"))
    await db_session.commit()


async def test_commit_inside_test_is_rolled_back_2(db_session: AsyncSession) -> None:
    await db_session.execute(text("CREATE TABLE committed_probe (id int)"))
    await db_session.commit()
