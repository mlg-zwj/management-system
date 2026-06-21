@echo off
chcp 65001 >nul 2>&1
setlocal

set "PROJECT_DIR=%~dp0"
set "SCRIPT=%PROJECT_DIR%scripts\clear_project_cache.ps1"

if not exist "%SCRIPT%" (
  echo [ERROR] Missing cleanup script: %SCRIPT%
  pause
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" %*
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] Cache cleanup failed. Exit code: %EXIT_CODE%
) else (
  echo [OK] Done.
)
pause
exit /b %EXIT_CODE%
