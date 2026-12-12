$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\backend")
& .\.venv312\Scripts\python.exe -m pytest -q tests
