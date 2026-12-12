$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backendDirectory = Join-Path $root "backend"
$frontendDirectory = Join-Path $root "frontend"

function Get-ProjectPython {
    param(
        [string]$ProjectDirectory,
        [string]$RequirementsFile,
        [string]$RequiredImports
    )

    $venvDirectory = Join-Path $ProjectDirectory ".venv312"
    if (-not (Test-Path (Join-Path $venvDirectory "Scripts\python.exe"))) {
        $venvDirectory = Join-Path $ProjectDirectory ".venv"
    }
    $python = Join-Path $venvDirectory "Scripts\python.exe"
    if (-not (Test-Path $python)) {
        $venvDirectory = Join-Path $ProjectDirectory ".venv"
        $python = Join-Path $venvDirectory "Scripts\python.exe"
        & python -m venv $venvDirectory
        if ($LASTEXITCODE -ne 0) {
            throw "Could not create the virtual environment in $venvDirectory."
        }
    }

    $version = & $python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
    if ($version.Trim() -ne "3.12") {
        throw "Python 3.12 is required. $python reports version $($version.Trim())."
    }

    & $python -c $RequiredImports 2>$null
    if ($LASTEXITCODE -ne 0) {
        & $python -m pip install -r $RequirementsFile
        if ($LASTEXITCODE -ne 0) {
            throw "Dependency installation failed for $ProjectDirectory."
        }
    }
    return $python
}

$backendPython = Get-ProjectPython `
    -ProjectDirectory $backendDirectory `
    -RequirementsFile (Join-Path $backendDirectory "requirements.txt") `
    -RequiredImports "import fastapi, alembic, sqlalchemy, googleapiclient.discovery, msal, cryptography"
$frontendPython = Get-ProjectPython `
    -ProjectDirectory $frontendDirectory `
    -RequirementsFile (Join-Path $frontendDirectory "requirements.txt") `
    -RequiredImports "import PySide6, httpx, dotenv"

& $backendPython (Join-Path $root "scripts\ensure_local_env.py")
if ($LASTEXITCODE -ne 0) {
    throw "Local environment initialization failed."
}

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($listener) {
    throw "Port 8000 is already in use by PID $($listener.OwningProcess). Stop that service and retry."
}

Push-Location $backendDirectory
try {
    & $backendPython (Join-Path $root "scripts\migrate_local_db.py")
    if ($LASTEXITCODE -ne 0) {
        throw "Database migration failed. Check DATABASE_URL in backend\.env."
    }
}
finally {
    Pop-Location
}

& $backendPython (Join-Path $root "scripts\create_local_admin.py")
if ($LASTEXITCODE -ne 0) {
    throw "Local administrator setup failed."
}

$backendProcess = Start-Process `
    -FilePath $backendPython `
    -ArgumentList @("-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000") `
    -WorkingDirectory $backendDirectory `
    -PassThru

$ready = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    if ($backendProcess.HasExited) {
        throw "Backend exited during startup. Check its console for the error."
    }
    try {
        $health = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 2
        if ($health.status -eq "ok") {
            $ready = $true
            break
        }
    }
    catch {
        Start-Sleep -Seconds 1
    }
}
if (-not $ready) {
    Stop-Process -Id $backendProcess.Id
    throw "Backend did not become ready at http://127.0.0.1:8000."
}

$env:API_BASE_URL = "http://localhost:8000"
Start-Process `
    -FilePath $frontendPython `
    -ArgumentList @("main.py") `
    -WorkingDirectory $frontendDirectory

Write-Host "Backend ready: http://127.0.0.1:8000"
Write-Host "API docs:      http://127.0.0.1:8000/docs"
Write-Host "Desktop frontend launched. Backend PID: $($backendProcess.Id)"
