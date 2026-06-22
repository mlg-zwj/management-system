@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0"
set "PAUSE_ON_EXIT=0"
if /I "%~1"=="--pause" (
  set "PAUSE_ON_EXIT=1"
  shift /1
)

powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%ROOT%stop_all.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] stop_all.ps1 failed. Exit code: %EXIT_CODE%
) else (
  echo [OK] Managed services stopped.
)

if "%PAUSE_ON_EXIT%"=="1" pause
exit /b %EXIT_CODE%
