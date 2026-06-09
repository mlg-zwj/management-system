@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%stop_all.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] stop_all.ps1 failed. Exit code: %EXIT_CODE%
) else (
  echo [OK] Managed services stopped.
)

pause
exit /b %EXIT_CODE%
