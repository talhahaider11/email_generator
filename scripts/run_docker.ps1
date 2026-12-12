$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
Copy-Item deployment\.env.example deployment\.env -ErrorAction SilentlyContinue
docker compose --env-file deployment\.env -f deployment\docker-compose.yml up --build
