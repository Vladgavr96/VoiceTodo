from pathlib import Path

import pytest
from pydantic import ValidationError

from app.settings import Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[2] / ".env.example"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep variables from the developer's environment out of the tests."""
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


def make_settings() -> Settings:
    # _env_file=None: never read the real server/.env in tests.
    return Settings(_env_file=None)


def test_defaults_match_technical_design() -> None:
    settings = make_settings()

    assert settings.api_host == "127.0.0.1"
    assert settings.api_port == 8000
    assert settings.max_audio_duration_seconds == 120
    assert settings.max_audio_size_bytes == 10 * 1024 * 1024
    assert settings.max_text_length == 6000


def test_database_urls_default_to_local_compose_database() -> None:
    settings = make_settings()

    local_server = "postgresql+psycopg://voicetodo:voicetodo@127.0.0.1:5432"
    assert str(settings.database_url) == f"{local_server}/voicetodo"
    assert str(settings.test_database_url) == f"{local_server}/voicetodo_test"


def test_environment_variable_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAX_TEXT_LENGTH", "100")

    assert make_settings().max_text_length == 100


@pytest.mark.parametrize("name", ["DATABASE_URL", "TEST_DATABASE_URL"])
def test_environment_variable_overrides_database_url(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    url = "postgresql+psycopg://user:example@localhost:5433/other"
    monkeypatch.setenv(name, url)

    assert str(getattr(make_settings(), name.lower())) == url


@pytest.mark.parametrize("name", ["DATABASE_URL", "TEST_DATABASE_URL"])
@pytest.mark.parametrize("scheme", ["postgresql", "postgresql+asyncpg", "sqlite"])
def test_other_database_driver_is_rejected_without_exposing_password(
    monkeypatch: pytest.MonkeyPatch, name: str, scheme: str
) -> None:
    monkeypatch.setenv(name, f"{scheme}://user:hidden-password@localhost:5432/other")

    with pytest.raises(ValidationError, match=r"postgresql\+psycopg") as error:
        make_settings()

    assert "hidden-password" not in str(error.value)


def test_settings_repr_does_not_expose_database_password(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "postgresql+psycopg://user:hidden-password@localhost:5432/other"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("TEST_DATABASE_URL", url)

    assert "hidden-password" not in repr(make_settings())


@pytest.mark.parametrize(
    "name", ["MAX_AUDIO_DURATION_SECONDS", "MAX_AUDIO_SIZE_BYTES", "MAX_TEXT_LENGTH"]
)
@pytest.mark.parametrize("value", ["0", "-1"])
def test_non_positive_limit_is_rejected(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        make_settings()


def test_every_setting_is_documented_in_env_example() -> None:
    lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
    documented = {
        line.split("=", 1)[0].strip()
        for line in lines
        if line.strip() and not line.lstrip().startswith("#")
    }

    assert {name.upper() for name in Settings.model_fields} <= documented
