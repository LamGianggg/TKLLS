@echo off
cd /d "%~dp0.."
echo Starting Spec2RTL Web App (Local Mode - No Docker Desktop required)...
echo Web UI: http://127.0.0.1:8000
echo (Keep this window open while using the web app)
echo.
start "" http://127.0.0.1:8000
python -m uvicorn camunda_web.app:app --host 127.0.0.1 --port 8000
pause
