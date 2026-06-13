@echo off
chcp 65001 >nul 2>&1
setlocal

set "FRONTEND_DIR=%~dp0.."

where npm.cmd >nul 2>&1
if errorlevel 1 (
  echo [ERROR] npm.cmd was not found in PATH. Please install Node.js first.
  pause
  exit /b 1
)

cd /d "%FRONTEND_DIR%"
if errorlevel 1 (
  echo [ERROR] Failed to enter frontend directory: %FRONTEND_DIR%
  pause
  exit /b 1
)

if not exist "node_modules" (
  echo [INFO] Frontend dependencies not found; running npm install...
  call npm.cmd install
  if errorlevel 1 (
    echo [ERROR] npm install failed.
    pause
    exit /b 1
  )
)

call npm.cmd run dev
set "EXIT_CODE=%ERRORLEVEL%"
pause
exit /b %EXIT_CODE%
