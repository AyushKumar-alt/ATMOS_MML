@echo off
title ATMOS Research Platform Launcher
echo =====================================================================
echo           ATMOS: Multimodal SAR-Optical Cloud Removal
echo                   Phase 14G Research Platform
echo =====================================================================
echo.

cd /d "%~dp0"
if exist "ATMOS" (
    cd /d "%~dp0ATMOS"
)

echo [1/3] Checking FastAPI Backend on port 8008...
netstat -ano | findstr :8008 | findstr LISTENING >nul 2>&1
if %errorlevel% equ 0 (
    echo       [OK] Backend is already actively listening on http://127.0.0.1:8008
) else (
    echo       [STARTING] Launching FastAPI Backend on http://127.0.0.1:8008 ...
    start "ATMOS Backend (FastAPI)" cmd /k "cd /d \"%CD%\" && python -m uvicorn phase3_atmos_application.backend.main:app --host 127.0.0.1 --port 8008 --reload"
    timeout /t 4 /nobreak >nul
)

echo.
echo [2/3] Checking Vite Frontend on port 5173...
netstat -ano | findstr :5173 | findstr LISTENING >nul 2>&1
if %errorlevel% equ 0 (
    echo       [OK] Frontend is already actively listening on http://localhost:5173
) else (
    echo       [STARTING] Launching Vite Frontend on http://localhost:5173 ...
    start "ATMOS Frontend (Vite)" cmd /k "cd /d \"%CD%\phase3_atmos_application\frontend\" && npm run dev"
    timeout /t 3 /nobreak >nul
)

echo.
echo =====================================================================
echo  Services Verified:
echo    - FastAPI Backend: http://127.0.0.1:8008/api/health
echo    - Vite Frontend:   http://localhost:5173
echo =====================================================================
timeout /t 2 /nobreak >nul
start http://localhost:5173
