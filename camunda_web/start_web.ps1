# Start Spec2RTL 14B Web App + Dual-Mode BPMN (Camunda 8 Docker when running, Embedded BPMN otherwise)
$ErrorActionPreference = "Continue"
$ScriptDir = $PSScriptRoot
$RepoRoot = Split-Path $ScriptDir -Parent

Write-Host "=== Spec2RTL 14B x Camunda 8 Portable Launcher ===" -ForegroundColor Cyan

# 1. Pick best Python with fastapi + uvicorn
$PyCandidates = @(
    "D:\verilogDB\.venv\Scripts\python.exe",
    (Join-Path $RepoRoot ".venv\Scripts\python.exe"),
    "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
    "python"
)

$SelectedPy = $null
foreach ($cand in $PyCandidates) {
    if ($cand -ne "python" -and -not (Test-Path $cand)) { continue }
    $cmdInfo = Get-Command $cand -ErrorAction SilentlyContinue
    if (-not $cmdInfo) { continue }
    & $cand -c "import fastapi, uvicorn" 2>$null
    if ($LASTEXITCODE -eq 0) {
        $SelectedPy = $cand
        break
    }
}

if (-not $SelectedPy) {
    Write-Host "[ERROR] Khong tim thay Python co fastapi & uvicorn." -ForegroundColor Red
    Write-Host "Hay chay: D:\verilogDB\.venv\Scripts\pip.exe install -r `"$ScriptDir\requirements_web.txt`"" -ForegroundColor Yellow
    exit 1
}

Write-Host "[Python] $SelectedPy" -ForegroundColor Green

# 2. Check Docker Desktop daemon -> optional Camunda 8 Operate + Zeebe
$DockerExe = Get-Command "docker" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
if (-not $DockerExe) {
    $DesktopDocker = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe"
    if (Test-Path $DesktopDocker) { $DockerExe = $DesktopDocker }
}

$DockerRunning = $false
if ($DockerExe) {
    & $DockerExe info *> $null
    if ($LASTEXITCODE -eq 0) { $DockerRunning = $true }
}

if ($DockerRunning) {
    Write-Host "[1/2] Starting Camunda 8 Self-Managed (Elasticsearch + Zeebe + Operate)..." -ForegroundColor Cyan
    & $DockerExe compose -f (Join-Path $ScriptDir "docker-compose.yml") up -d
    Write-Host "      Camunda Operate UI : http://localhost:8080" -ForegroundColor Yellow
} else {
    Write-Host "[1/2] Docker chua bat -> Su dung Embedded BPMN Engine (Portable Mode)." -ForegroundColor Yellow
}

# 3. Launch FastAPI Web App
if (-not $env:TKLLS_REMOTE_URL) {
    $env:TKLLS_REMOTE_URL = "http://127.0.0.1:18080"
}
Write-Host "[2/2] Starting Spec2RTL 14B Web UI: http://localhost:8000 (Ctrl+C de dung)" -ForegroundColor Cyan
Push-Location $RepoRoot
try {
    & $SelectedPy -m uvicorn camunda_web.app:app --host 0.0.0.0 --port 8000
} finally {
    Pop-Location
}
