# Full check: lint, format, types, tests, generated contract files.
# Needs PostgreSQL: docker compose up -d db
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Invoke-Step {
    param([Parameter(Mandatory)][string[]]$Command)
    Write-Host "==> $($Command -join ' ')"
    & $Command[0] $Command[1..($Command.Length - 1)]
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: $($Command -join ' ') (exit $LASTEXITCODE)" -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

Push-Location (Join-Path $PSScriptRoot "..\server")
try {
    Invoke-Step uv, sync, --locked
    Invoke-Step uv, run, ruff, check, .
    Invoke-Step uv, run, ruff, format, --check, .
    Invoke-Step uv, run, mypy
    Invoke-Step uv, run, pytest
    Invoke-Step uv, run, python, ../scripts/export_openapi.py, --check
    Write-Host "All checks passed." -ForegroundColor Green
}
finally {
    Pop-Location
}
