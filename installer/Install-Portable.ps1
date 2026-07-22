# Install portable build to %LOCALAPPDATA%\Programs and create a desktop shortcut.
# Run from inside dist\AutoCADBatchTaskGenerator (or extracted zip root).
$ErrorActionPreference = "Stop"
$Src = $PSScriptRoot
if (-not (Test-Path (Join-Path $Src "AutoCADBatchGUI.exe"))) {
    throw "Run this script from the folder that contains AutoCADBatchGUI.exe"
}
$Dest = Join-Path $env:LOCALAPPDATA "Programs\AutoCADBatchTaskGenerator"
Write-Host "Installing to $Dest"
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
foreach ($dir in @("input", "output", "backup", "log", "config")) {
    New-Item -ItemType Directory -Force -Path (Join-Path $Dest $dir) | Out-Null
}
robocopy $Src $Dest /MIR /NFL /NDL /NJH /NJS /nc /ns /np | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed with code $LASTEXITCODE" }
$Wsh = New-Object -ComObject WScript.Shell
$Shortcut = $Wsh.CreateShortcut("$env:USERPROFILE\Desktop\AutoCAD Batch Task Generator.lnk")
$Shortcut.TargetPath = Join-Path $Dest "AutoCADBatchGUI.exe"
$Shortcut.WorkingDirectory = $Dest
$Shortcut.Save()
Write-Host "Done. Launch from Desktop shortcut or: $Dest\AutoCADBatchGUI.exe"