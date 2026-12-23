"""Tests of the test database helpers; they must work without PostgreSQL."""

from typing import NoReturn

import psycopg
import pytest
from sqlalchemy import URL, make_url

from tests.database import DatabaseSetupError, get_test_database_name, recreate_test_database


def make_database_url(database: str) -> URL:
    return make_url(f"postgresql+psycopg://user:hidden-password@localhost:5433/{database}")


def test_database_name_with_test_suffix_is_accepted() -> None:
    assert get_test_database_name(make_database_url("voicetodo_test")) == "voicetodo_test"


@pytest.mark.parametrize("database", ["voicetodo", "", "voicetodo_test_old"])
def test_database_name_without_test_suffix_is_rejected(database: str) -> None:
    with pytest.raises(DatabaseSetupError, match="must end with '_test'") as error:
        get_test_database_name(make_database_url(database))

    assert repr(database) in str(error.value)
    assert "hidden-password" not in str(error.value)


def test_database_name_overridden_by_parameter_is_rejected() -> None:
    with pytest.raises(DatabaseSetupError, match="'dbname'"):
        get_test_database_name(make_database_url("voicetodo_test?dbname=voicetodo"))


def test_non_test_database_is_rejected_before_connecting(monkeypatch: pytest.MonkeyPatch) -> None:
    def connect(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("must not connect to the server")

    monkeypatch.setattr(psycopg, "connect", connect)

    with pytest.raises(DatabaseSetupError, match="must end with '_test'"):
        recreate_test_database(make_database_url("voicetodo"))


def test_unavailable_server_error_gives_hint_without_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def connect(*args: object, **kwargs: object) -> NoReturn:
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(psycopg, "connect", connect)

    with pytest.raises(DatabaseSetupError, match="docker compose up -d db") as error:
        recreate_test_database(make_database_url("voicetodo_test"))

    message = str(error.value)
    assert "localhost:5433" in message
    assert "'voicetodo_test'" in message
    assert "hidden-password" not in message
