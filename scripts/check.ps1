<#
.SYNOPSIS
    Unified project check (docs/code-quality.md "Единая проверка").

.DESCRIPTION
    Runs the server checks in order and stops at the first failure with a
    non-zero exit code: uv sync --locked, ruff check, ruff format --check,
    mypy, pytest. Does not modify source files. Behaviour must stay identical
    to scripts/check.sh: change both scripts together.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ServerDir = Join-Path (Split-Path -Parent $PSScriptRoot) "server"

$Steps = @(
    @{ Name = "uv sync --locked"; Args = @("sync", "--locked") },
    @{ Name = "ruff check"; Args = @("run", "ruff", "check") },
    @{ Name = "ruff format --check"; Args = @("run", "ruff", "format", "--check") },
    @{ Name = "mypy"; Args = @("run", "mypy") },
    @{ Name = "pytest"; Args = @("run", "pytest") }
)

Push-Location $ServerDir
try {
    foreach ($Step in $Steps) {
        Write-Host "==> [server] $($Step.Name)"
        & uv @($Step.Args)
        if ($LASTEXITCODE -ne 0) {
            Write-Host "FAILED: [server] $($Step.Name) (exit code $LASTEXITCODE)"
            exit $LASTEXITCODE
        }
    }
}
finally {
    Pop-Location
}

Write-Host "All checks passed."
