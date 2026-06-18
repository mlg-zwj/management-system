@echo off
chcp 65001 >nul 2>&1
setlocal

set "PROJECT_DIR=%~dp0"
set "SCRIPT=%PROJECT_DIR%scripts\startup\clear_cache.py"
set "PYTHON=%PROJECT_DIR%.venv\Scripts\python.exe"

if not exist "%SCRIPT%" (
  echo [ERROR] Missing cleanup script: %SCRIPT%
  pause
  exit /b 1
)

if not exist "%PYTHON%" (
  set "PYTHON=python"
)

if "%~1"=="" (
  set "ARGS=--deep --include-build"
) else (
  set "ARGS=%*"
)

"%PYTHON%" "%SCRIPT%" --project-dir "%PROJECT_DIR%" %ARGS%
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] Cache cleanup failed. Exit code: %EXIT_CODE%
) else (
  echo [OK] Done.
)
pause
exit /b %EXIT_CODE%
