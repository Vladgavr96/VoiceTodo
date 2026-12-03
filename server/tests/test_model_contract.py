import json

from app.prompts import PROMPT_VERSIONS, instruction_path, schema_path
from app.prompts.v1.contract import ModelResponse


def test_saved_schema_matches_pydantic_model() -> None:
    for version, model in PROMPT_VERSIONS.items():
        saved = json.loads(schema_path(version).read_text(encoding="utf-8"))

        assert saved == model.model_json_schema(), version


def test_every_version_has_instruction() -> None:
    for version in PROMPT_VERSIONS:
        assert instruction_path(version).read_text(encoding="utf-8").strip()


def test_instruction_example_matches_schema() -> None:
    text = instruction_path("v1").read_text(encoding="utf-8")
    example = text.split("```json", 1)[1].split("```", 1)[0]

    response = ModelResponse.model_validate_json(example)

    assert [d.kind for d in response.drafts] == ["task", "shopping", "shopping", "note"]


def test_every_field_is_required_for_the_model() -> None:
    # Ollama constrains output to the schema; required nullable fields force the model
    # to state "no value" explicitly instead of silently omitting a key.
    schema = ModelResponse.model_json_schema()
    draft = schema["$defs"]["ModelDraft"]

    assert set(draft["required"]) == set(draft["properties"])
