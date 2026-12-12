$ErrorActionPreference = "Stop"
param(
    [Parameter(Mandatory=$true)][string]$ConnectionString,
    [string]$BackupDirectory = ".\backups"
)
New-Item -ItemType Directory -Path $BackupDirectory -Force | Out-Null
$timestamp = Get-Date -Format "yyyyMMddTHHmmssZ"
$backupFile = Join-Path $BackupDirectory "email_generator_$timestamp.dump"
& pg_dump --dbname=$ConnectionString --format=custom --file=$backupFile
Write-Output "Backup created: $backupFile"
