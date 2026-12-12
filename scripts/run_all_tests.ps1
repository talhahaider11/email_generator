$ErrorActionPreference = "Stop"
& (Join-Path $PSScriptRoot "run_backend_tests.ps1")
& (Join-Path $PSScriptRoot "run_frontend_tests.ps1")
