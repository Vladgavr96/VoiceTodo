"""Declarative base of all SQLAlchemy models."""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Predictable names let migrations drop constraints without looking up what PostgreSQL chose.
# Keys and indexes list every column: foreign keys between user tables are composite and all
# start with user_id (docs/database.md), so the first column alone would give equal names.
# A CHECK constraint has no columns to build a name from and must be named explicitly.
NAMING_CONVENTION = {
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
}


class Base(DeclarativeBase):
    """Base class of the models; its metadata is the target of Alembic autogeneration."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
