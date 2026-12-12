$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\frontend")
& .\.venv312\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv312\Scripts\pyinstaller.exe --clean --noconfirm EmailGeneratorFrontend.spec
