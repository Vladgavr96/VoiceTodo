from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVER_DIR = Path(__file__).resolve().parent.parent


class PipelineMode(StrEnum):
    REAL = "real"
    FAKE = "fake"


class Settings(BaseSettings):
    """All server settings. Every field must also be listed in `.env.example`."""

    model_config = SettingsConfigDict(
        env_file=SERVER_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: PostgresDsn = PostgresDsn(
        "postgresql+psycopg://voicetodo:voicetodo@127.0.0.1:5432/voicetodo"
    )
    test_database_url: PostgresDsn = PostgresDsn(
        "postgresql+psycopg://voicetodo:voicetodo@127.0.0.1:5432/voicetodo_test"
    )

    # HTTP
    allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:8000"])
    session_cookie_name: str = "voicetodo_session"
    session_cookie_secure: bool = True

    # Storage
    data_dir: Path = Path("data")

    # Pipeline
    pipeline_mode: PipelineMode = PipelineMode.REAL
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3.5:4b"
    ollama_context_tokens: int = 4096
    ollama_max_output_tokens: int = 1024
    whisper_model: str = "small"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    prompt_version: str = "v1"

    # Input limits (§11)
    max_audio_seconds: int = 120
    max_audio_bytes: int = 10 * 1024 * 1024
    max_text_chars: int = 6000

    # Per-user limits (§7); concrete values are an open question (§18)
    user_sources_per_hour: int = 60
    user_audio_seconds_per_day: int = 3600

    # Users
    default_reminder_time: str = "09:00"
    invite_ttl_hours: int = 72

    # Web Push (VAPID)
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:admin@localhost"


@lru_cache
def get_settings() -> Settings:
    return Settings()
