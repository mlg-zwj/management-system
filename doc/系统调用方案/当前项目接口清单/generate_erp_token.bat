@echo off
setlocal EnableExtensions

cd /d "%~dp0"
title ERP API Token Generator

set "NO_PAUSE="
if /I "%~1"=="--no-pause" set "NO_PAUSE=1"

set "PS_SCRIPT=%~dp0generate_erp_token.ps1"

if not exist "%PS_SCRIPT%" (
    echo [generate_token] Script not found: "%PS_SCRIPT%"
    if not defined NO_PAUSE pause
    exit /b 1
)

echo ========================================
echo        ERP API Token Generator
echo ========================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS_SCRIPT%"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo [generate_token] Finished.
    echo [generate_token] Token file: "%~dp0latest_erp_api_token.txt"
) else (
    echo [generate_token] Failed with code %EXIT_CODE%.
)

if not defined NO_PAUSE pause
exit /b %EXIT_CODE%
