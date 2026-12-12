$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\frontend")
$env:QT_QPA_PLATFORM = "offscreen"
& .\.venv312\Scripts\python.exe -m pytest -q tests
