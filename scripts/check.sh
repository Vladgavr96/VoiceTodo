#!/usr/bin/env bash
# Unified project check (docs/code-quality.md "Единая проверка").
#
# Runs the server checks in order and stops at the first failure with a
# non-zero exit code: uv sync --locked, ruff check, ruff format --check,
# mypy, pytest. Does not modify source files. Behaviour must stay identical
# to scripts/check.ps1: change both scripts together.

set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
server_dir="$(dirname "$script_dir")/server"

run_step() {
    local name="$1"
    shift
    echo "==> [server] $name"
    local code=0
    "$@" || code=$?
    if [ "$code" -ne 0 ]; then
        echo "FAILED: [server] $name (exit code $code)"
        exit "$code"
    fi
}

cd "$server_dir"

run_step "uv sync --locked" uv sync --locked
run_step "ruff check" uv run ruff check
run_step "ruff format --check" uv run ruff format --check
run_step "mypy" uv run mypy
run_step "pytest" uv run pytest

echo "All checks passed."
