$ErrorActionPreference = "Stop"
param(
    [Parameter(Mandatory=$true)][string]$ConnectionString,
    [Parameter(Mandatory=$true)][string]$BackupFile
)
if (-not (Test-Path $BackupFile)) {
    throw "Backup file not found: $BackupFile"
}
& pg_restore --dbname=$ConnectionString --clean --if-exists $BackupFile
