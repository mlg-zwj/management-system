@echo off
chcp 65001 >nul 2>&1
setlocal

set "PROJECT_DIR=%~dp0"
for %%I in ("%PROJECT_DIR%..") do set "REPO_ROOT=%%~fI"
set "SCRIPT=%REPO_ROOT%\start_all.ps1"
set "ERP_URL=http://127.0.0.1:18080"

if not exist "%SCRIPT%" (
  echo [ERROR] Missing ERPsystem startup script: %SCRIPT%
  pause
  exit /b 1
)

powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%SCRIPT%"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] ERPsystem startup failed. Exit code: %EXIT_CODE%
) else (
  echo [OK] ERPsystem started.
  echo ERP: %ERP_URL%
  start "" "%ERP_URL%"
)
pause
exit /b %EXIT_CODE%
