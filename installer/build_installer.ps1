# Build Windows distribution and optional Inno Setup installer.
# Run from repo root:  .\installer\build_installer.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Version = "0.1.0"
Write-Host "==> AutoCAD Batch Task Generator installer build ($Version)"

$pyi = py -3 -m PyInstaller --version 2>$null
if (-not $pyi) {
    Write-Host "==> Installing PyInstaller..."
    py -3 -m pip install pyinstaller -q
} else {
    Write-Host "==> PyInstaller $pyi"
}

Write-Host "==> PyInstaller (one-folder bundle)..."
if (Test-Path "build") { Remove-Item -Recurse -Force build }
if (Test-Path "dist\AutoCADBatchTaskGenerator") { Remove-Item -Recurse -Force "dist\AutoCADBatchTaskGenerator" }

py -3 -m PyInstaller installer\acb_batch.spec --noconfirm
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$Dist = Join-Path $Root "dist\AutoCADBatchTaskGenerator"
if (-not (Test-Path (Join-Path $Dist "AutoCADBatchGUI.exe"))) {
    throw "Expected AutoCADBatchGUI.exe in $Dist"
}
foreach ($dir in @("input", "output", "backup", "log", "config")) {
    New-Item -ItemType Directory -Force -Path (Join-Path $Dist $dir) | Out-Null
}

New-Item -ItemType Directory -Force -Path release | Out-Null
$Zip = Join-Path $Root "release\AutoCADBatchTaskGenerator-$Version-win64.zip"
if (Test-Path $Zip) { Remove-Item $Zip }
Copy-Item (Join-Path $Root "installer\Install-Portable.ps1") (Join-Path $Dist "Install-Portable.ps1")
Compress-Archive -Path (Join-Path $Dist "*") -DestinationPath $Zip
Write-Host "==> Portable zip: $Zip"
Write-Host "    (extract, then run Install-Portable.ps1 for per-user install + desktop shortcut)"

$Iscc = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 7\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if ($Iscc) {
    Write-Host "==> Inno Setup: $Iscc"
    & $Iscc "installer\AutoCADBatchTaskGenerator.iss"
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup compile failed" }
    $Setup = Join-Path $Root "release\AutoCADBatchTaskGenerator-$Version-Setup.exe"
    Write-Host "==> Installer: $Setup"
} else {
    Write-Host "Inno Setup 6 not found — skipped Setup.exe. Install from:"
    Write-Host "  https://jrsoftware.org/isinfo.php"
    Write-Host "Then re-run this script, or distribute the zip only."
}

Write-Host "Done."