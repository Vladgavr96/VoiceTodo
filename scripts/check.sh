#!/usr/bin/env bash
# Full check: lint, format, types, tests, generated contract files.
# Needs PostgreSQL: docker compose up -d db
set -euo pipefail

cd "$(dirname "$0")/../server"

step() {
    echo "==> $*"
    "$@"
}

step uv sync --locked
step uv run ruff check .
step uv run ruff format --check .
step uv run mypy
step uv run pytest
step uv run python ../scripts/export_openapi.py --check

echo "All checks passed."
