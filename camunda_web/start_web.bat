@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_web.ps1"
if %ERRORLEVEL% NEQ 0 pause
