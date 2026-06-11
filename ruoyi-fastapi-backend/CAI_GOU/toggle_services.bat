@echo off
chcp 65001 >nul 2>&1
setlocal

set "PROJECT_DIR=%~dp0"
set "SCRIPT=%PROJECT_DIR%scripts\startup\toggle_services.ps1"

if not exist "%SCRIPT%" (
  echo [ERROR] Missing startup script: %SCRIPT%
  pause
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -Action toggle
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] Platform1 startup failed. Exit code: %EXIT_CODE%
) else (
  echo [OK] Done.
)
pause
exit /b %EXIT_CODE%
