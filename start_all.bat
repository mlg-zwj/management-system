@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0"
if not defined START_DEV_INFRA set "START_DEV_INFRA=false"
if not defined USE_SHARED_DEV_INFRA set "USE_SHARED_DEV_INFRA=true"
if not defined ERP_DEV_INFRA_HOST set "ERP_DEV_INFRA_HOST=192.168.3.5"
if not defined ERP_DEV_POSTGRES_PORT set "ERP_DEV_POSTGRES_PORT=15432"
if not defined ERP_DEV_REDIS_PORT set "ERP_DEV_REDIS_PORT=16379"
set "PAUSE_ON_EXIT=0"
if /I "%~1"=="--pause" (
  set "PAUSE_ON_EXIT=1"
  shift /1
)

powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%ROOT%start_all.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] start_all.ps1 failed. Exit code: %EXIT_CODE%
  pause
) else (
  echo [OK] All services started.
)

if "%PAUSE_ON_EXIT%"=="1" pause
exit /b %EXIT_CODE%
