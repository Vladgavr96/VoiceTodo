"""Versioned model contracts.

A change of the instruction or the JSON schema is a new version directory; existing
versions are never edited because processing attempts record the version they used.
"""

from pathlib import Path

from pydantic import BaseModel

from app.prompts.v1.contract import ModelResponse as ModelResponseV1

PROMPTS_DIR = Path(__file__).resolve().parent

PROMPT_VERSIONS: dict[str, type[BaseModel]] = {
    "v1": ModelResponseV1,
}


def instruction_path(version: str) -> Path:
    return PROMPTS_DIR / version / "instruction.md"


def schema_path(version: str) -> Path:
    return PROMPTS_DIR / version / "schema.json"
