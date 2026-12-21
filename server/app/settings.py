"""Application settings: the only place that reads environment variables and `server/.env`."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# server/.env, resolved from this file so the working directory does not matter.
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """Server settings; every field must also be documented in `server/.env.example`."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8")

    api_host: str = Field(
        default="127.0.0.1",
        description="Address the API listens on; external access goes only via tailscale serve.",
    )
    api_port: int = Field(default=8000, ge=1, le=65535, description="Port the API listens on.")

    # §11: initial limits, checked again on the server.
    max_audio_duration_seconds: int = Field(
        default=120, gt=0, description="Maximum audio recording duration, seconds."
    )
    max_audio_size_bytes: int = Field(
        default=10 * 1024 * 1024, gt=0, description="Maximum audio upload size, bytes (10 MiB)."
    )
    max_text_length: int = Field(
        default=6000, gt=0, description="Maximum text length of a source, characters."
    )


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings; use as a FastAPI dependency."""
    return Settings()
