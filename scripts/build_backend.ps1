$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\backend")
& .\.venv312\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv312\Scripts\pyinstaller.exe --clean --noconfirm EmailGeneratorBackend.spec
