@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..\..") do set "PROJECT_ROOT=%%~fI"
set "PS_SCRIPT=%SCRIPT_DIR%restore-codex-session.ps1"
set "NEED_PAUSE=0"
set "SESSION_ID=%~1"

if "%SESSION_ID%"=="" (
    set "NEED_PAUSE=1"
    set /p "SESSION_ID=Please enter session_id: "
)

if "%SESSION_ID%"=="" (
    echo [ERROR] session_id is required.
    if "%NEED_PAUSE%"=="1" pause
    exit /b 1
)

if not exist "%PS_SCRIPT%" (
    echo [ERROR] PowerShell script not found: "%PS_SCRIPT%"
    if "%NEED_PAUSE%"=="1" pause
    exit /b 1
)

where sqlite3 >nul 2>nul
if errorlevel 1 (
    echo [ERROR] sqlite3 was not found in PATH.
    if "%NEED_PAUSE%"=="1" pause
    exit /b 1
)

echo Restoring session: %SESSION_ID%
echo Workspace: %PROJECT_ROOT%
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PS_SCRIPT%" -SessionId "%SESSION_ID%" -Cwd "%PROJECT_ROOT%"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
    echo Restore failed. Exit code: %EXIT_CODE%
    if "%NEED_PAUSE%"=="1" pause
    exit /b %EXIT_CODE%
)

echo Session restored successfully.
if "%NEED_PAUSE%"=="1" pause
exit /b 0
