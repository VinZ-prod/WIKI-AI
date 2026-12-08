@echo off
powershell.exe -ExecutionPolicy Bypass -Command "Start-Process powershell.exe -ArgumentList '-NoExit -ExecutionPolicy Bypass -File \"%~dp0installer.ps1\"' -Verb RunAs"
