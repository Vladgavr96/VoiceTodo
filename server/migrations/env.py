"""Alembic environment: runs migrations over a synchronous psycopg connection."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.db.base import Base
from app.db.engine import CONNECT_ARGS
from app.settings import get_settings

config = context.config

# Only the command line configures logging; code that calls Alembic (tests) keeps its own setup.
if config.cmd_opts is not None and config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def get_database_url() -> str:
    """Return the URL passed in `config.attributes["database_url"]`, else the one from settings."""
    url = config.attributes.get("database_url")
    return str(get_settings().database_url if url is None else url)


def run_migrations_offline() -> None:
    """Print the SQL without connecting to the database (`alembic upgrade --sql`)."""
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Apply migrations to the database."""
    engine = create_engine(get_database_url(), connect_args=CONNECT_ARGS, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
