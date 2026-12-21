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


def test_environment_variable_overrides_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAX_TEXT_LENGTH", "100")

    assert make_settings().max_text_length == 100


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
