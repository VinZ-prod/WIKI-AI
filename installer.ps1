$ErrorActionPreference = "Stop"
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    exit
}
$destDir = "C:\Program Files (x86)\WIKI AI"
$dataDir = Join-Path $env:LOCALAPPDATA "WIKI AI"
$srcDir  = Split-Path -Parent $PSCommandPath
New-Item -ItemType Directory -Path $destDir -Force | Out-Null
New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
Copy-Item (Join-Path $srcDir "wiki_ia.py") -Destination $destDir -Force
Copy-Item (Join-Path $srcDir "*.dll") -Destination $destDir -Force -ErrorAction SilentlyContinue
if (Test-Path (Join-Path $srcDir "kiwix-serve.exe")) {
    Copy-Item (Join-Path $srcDir "kiwix-serve.exe") -Destination $destDir -Force
}
$launcherPath = Join-Path $destDir "lancer_wiki_ia.ps1"
$launcherLines = @(
    'Set-Location "C:\Program Files (x86)\WIKI AI"',
    'python ".\wiki_ia.py"'
)
[System.IO.File]::WriteAllLines($launcherPath, $launcherLines, [System.Text.UTF8Encoding]::new($false))
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut([Environment]::GetFolderPath("Desktop") + "\WIKI AI.lnk")
$shortcut.TargetPath = "powershell.exe"
$shortcut.Arguments = "-NoExit -ExecutionPolicy Bypass -File `"$launcherPath`""
$shortcut.WorkingDirectory = $destDir
$shortcut.Description = "Lancer WIKI AI"
$shortcut.Save()
Write-Host "Installation terminee dans $destDir" -ForegroundColor Green
