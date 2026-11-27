$ErrorActionPreference = "Stop"

$ProjectRoot = "C:\Users\Partha\Desktop\MOSAIC"
$OverlayRoot = $PSScriptRoot

if (-not (Test-Path $ProjectRoot)) {
    throw "MOSAIC project folder not found: $ProjectRoot"
}

$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupRoot = Join-Path $ProjectRoot "_backend_overlay_backup_$Stamp"
New-Item -ItemType Directory -Path $BackupRoot | Out-Null

$Targets = @(
    "api\main.py",
    "api\schemas.py"
)

foreach ($Relative in $Targets) {
    $Destination = Join-Path $ProjectRoot $Relative
    if (Test-Path $Destination) {
        $Backup = Join-Path $BackupRoot $Relative
        New-Item -ItemType Directory -Force -Path (Split-Path $Backup) | Out-Null
        Copy-Item $Destination $Backup -Force
    }
}

Copy-Item (Join-Path $OverlayRoot "api\main.py") (Join-Path $ProjectRoot "api\main.py") -Force
Copy-Item (Join-Path $OverlayRoot "api\schemas.py") (Join-Path $ProjectRoot "api\schemas.py") -Force
Copy-Item (Join-Path $OverlayRoot "docs") (Join-Path $ProjectRoot "docs") -Recurse -Force
Copy-Item (Join-Path $OverlayRoot "tests\test_api_contract.py") (Join-Path $ProjectRoot "tests\test_api_contract.py") -Force

Write-Host "Overlay files copied. Existing database data was not touched." -ForegroundColor Green
Write-Host "Source backup: $BackupRoot"
Write-Host "Merge requirements-api.txt into requirements.txt manually; do not replace your existing requirements file."
