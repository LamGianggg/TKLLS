@echo off
cd /d "%~dp0.."
echo [1/2] Starting Camunda 8 Self-Managed (Docker)...
docker compose -f camunda_web\docker-compose.yml up -d
echo.
echo [2/2] Starting Spec2RTL Web App on http://localhost:8000 ...
echo       Camunda Operate UI: http://localhost:8080
echo       (Keep this window open while using the web app)
echo.
python -m uvicorn camunda_web.app:app --host 0.0.0.0 --port 8000
pause
