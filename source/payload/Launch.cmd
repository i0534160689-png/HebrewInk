@echo off
cd /d "%~dp0"
if exist "ready.flag" (
  start "" "%~dp0runtime\pythonw.exe" "%~dp0app.py"
) else (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Setup.ps1"
)
