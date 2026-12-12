$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$frontend = Join-Path $root "frontend\dist\EmailGenerator\EmailGenerator.exe"
$backend = Join-Path $root "backend\dist\EmailGeneratorBackend\EmailGeneratorBackend.exe"
foreach ($path in @($frontend, $backend)) {
    if (-not (Test-Path $path)) {
        throw "Missing executable: $path"
    }
    $item = Get-Item $path
    if ($item.Length -lt 100000) {
        throw "Executable is unexpectedly small: $path"
    }
    Write-Output "Verified executable: $path ($($item.Length) bytes)"
}
