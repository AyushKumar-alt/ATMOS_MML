# ATMOS Research Platform PowerShell Launcher
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host "          ATMOS: Multimodal SAR-Optical Cloud Removal" -ForegroundColor Green
Write-Host "                  Phase 14G Research Platform" -ForegroundColor Green
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host ""

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (Test-Path (Join-Path $ScriptDir "ATMOS")) {
    $RepoRoot = Join-Path $ScriptDir "ATMOS"
} else {
    $RepoRoot = $ScriptDir
}

$FrontendDir = Join-Path $RepoRoot "phase3_atmos_application\frontend"

# Check if Backend is already running
$backendPort = Get-NetTCPConnection -LocalPort 8008 -State Listen -ErrorAction SilentlyContinue
if ($backendPort) {
    Write-Host "[OK] FastAPI Backend is already running on http://127.0.0.1:8008" -ForegroundColor Green
} else {
    Write-Host "[1/3] Starting FastAPI Backend on http://127.0.0.1:8008 in new terminal..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$RepoRoot'; python -m uvicorn phase3_atmos_application.backend.main:app --host 127.0.0.1 --port 8008 --reload"
    Start-Sleep -Seconds 4
}

# Check if Frontend is already running
$frontendPort = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if ($frontendPort) {
    Write-Host "[OK] Vite Frontend is already running on http://localhost:5173" -ForegroundColor Green
} else {
    Write-Host "[2/3] Starting Vite Frontend on http://localhost:5173 in new terminal..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$FrontendDir'; npm run dev"
    Start-Sleep -Seconds 3
}

Write-Host ""
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host " Opening browser at http://localhost:5173..." -ForegroundColor Green
Write-Host "=====================================================================" -ForegroundColor Cyan
Start-Process "http://localhost:5173"
