$ErrorActionPreference = "Stop"

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    if ($PSCommandPath) {
        Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    } else {
        Write-Host "Execute installer.ps1 en tant que fichier ou via Installer-WIKI-AI.bat." -ForegroundColor Red
    }
    exit
}

$destDir = "C:\Program Files\WIKI AI"
$dataDir = Join-Path $env:LOCALAPPDATA "WIKI AI"
$srcDir  = if ($PSScriptRoot) { $PSScriptRoot } elseif ($PSCommandPath) { Split-Path -Parent $PSCommandPath } else { (Get-Location).Path }

New-Item -ItemType Directory -Path $destDir -Force | Out-Null
New-Item -ItemType Directory -Path $dataDir -Force | Out-Null

foreach ($file in @("wiki_ia.py", "config.json", "kiwix-serve.exe", "wiki_ai.ico")) {
    $srcFile = Join-Path $srcDir $file
    if (Test-Path $srcFile) {
        Copy-Item -Path $srcFile -Destination $destDir -Force
    }
}

Get-ChildItem -Path $srcDir -Filter "*.dll" -File -ErrorAction SilentlyContinue |
    Copy-Item -Destination $destDir -Force

$launcherPath = Join-Path $destDir "lancer_wiki_ia.ps1"
$launcherLines = @(
    "`$ErrorActionPreference = 'Stop'",
    "Set-Location `"$destDir`"",
    "python `".\wiki_ia.py`""
)
[System.IO.File]::WriteAllLines($launcherPath, $launcherLines, [System.Text.UTF8Encoding]::new($false))

$icoDestFile = Join-Path $destDir "wiki_ai.ico"
$wshShell = New-Object -ComObject WScript.Shell
$desktopPath = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktopPath "WIKI AI.lnk"

$shortcut = $wshShell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = "powershell.exe"
$shortcut.Arguments = "-NoExit -ExecutionPolicy Bypass -File `"$launcherPath`""
$shortcut.WorkingDirectory = $destDir
$shortcut.Description = "Lancer WIKI AI"
if (Test-Path $icoDestFile) {
    $shortcut.IconLocation = "$icoDestFile,0"
}
$shortcut.Save()

Write-Host "Installation terminee dans $destDir" -ForegroundColor Green
Write-Host "Place tes fichiers .zim dans : $dataDir" -ForegroundColor Yellow
