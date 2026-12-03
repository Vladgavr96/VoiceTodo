"""Generated contract files: `docs/openapi.yaml` and the model JSON schemas.

Both are committed; `--check` fails when a committed file differs from the code.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from app.main import create_app
from app.prompts import PROMPT_VERSIONS, PROMPTS_DIR
from app.settings import SERVER_DIR

OPENAPI_PATH = SERVER_DIR.parent / "docs" / "openapi.yaml"


def render_openapi() -> str:
    spec = create_app().openapi()
    return yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=100)


def render_model_schema(version: str) -> str:
    schema: dict[str, Any] = PROMPT_VERSIONS[version].model_json_schema()
    return json.dumps(schema, ensure_ascii=False, indent=2) + "\n"


def generated_files() -> dict[Path, str]:
    files = {OPENAPI_PATH: render_openapi()}
    for version in PROMPT_VERSIONS:
        files[PROMPTS_DIR / version / "schema.json"] = render_model_schema(version)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if a file is outdated")
    args = parser.parse_args(argv)

    outdated: list[Path] = []
    for path, content in generated_files().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        if args.check:
            outdated.append(path)
        else:
            path.write_bytes(content.encode("utf-8"))  # LF on every platform
            print(f"written {path}")

    for path in outdated:
        print(f"outdated: {path} (run scripts/export_openapi.py)", file=sys.stderr)
    return 1 if outdated else 0


if __name__ == "__main__":
    sys.exit(main())
