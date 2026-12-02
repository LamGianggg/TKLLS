# Start Camunda 8 Self-Managed (Docker) + Spec2RTL FastAPI Web App
$ErrorActionPreference = "Continue"

Write-Host "[1/2] Starting Camunda 8 Self-Managed (Elasticsearch + Zeebe + Operate)..." -ForegroundColor Cyan
docker compose -f "$PSScriptRoot\docker-compose.yml" up -d

Write-Host "[2/2] Starting Spec2RTL Web App & Camunda Workers on http://localhost:8000 ..." -ForegroundColor Cyan
Write-Host "      Camunda Operate UI will be available at http://localhost:8080" -ForegroundColor Yellow
python -m uvicorn camunda_web.app:app --host 0.0.0.0 --port 8000
