@echo off
setlocal EnableExtensions

cd /d "%~dp0"
title Work Order DB Bridge Listener

set "SCRIPT=%~dp0ruoyi-fastapi-backend\scripts\work_order_db_bridge.py"

if not exist "%SCRIPT%" (
    echo [work_order_bridge] Script not found: "%SCRIPT%"
    pause
    exit /b 1
)

rem Local PostgreSQL
set "LOCAL_PG_HOST=192.168.3.178"
set "LOCAL_PG_PORT=5432"
set "LOCAL_PG_DB=postgres"
set "LOCAL_PG_USER=postgres"
set "LOCAL_PG_PASSWORD=123"

rem Remote PostgreSQL
set "REMOTE_PG_HOST=192.168.3.178"
set "REMOTE_PG_PORT=5432"
set "REMOTE_PG_DB=postgres"
set "REMOTE_PG_USER=postgres"
set "REMOTE_PG_PASSWORD=123"

rem Demand mapping overrides (optional, recommend setting existing master names in remote DB)
set "DEMAND_CUSTOMER_NAME="
set "DEMAND_ITEM_NAME="
set "DEMAND_LOCATION_NAME="

set "PYTHON_CMD="
where python >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=python"

if not defined PYTHON_CMD (
    where py >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=py -3"
)

if not defined PYTHON_CMD (
    echo [work_order_bridge] Python was not found in PATH.
    pause
    exit /b 1
)

echo [work_order_bridge] Local DB : %LOCAL_PG_HOST%:%LOCAL_PG_PORT%/%LOCAL_PG_DB%
echo [work_order_bridge] Remote DB: %REMOTE_PG_HOST%:%REMOTE_PG_PORT%/%REMOTE_PG_DB%
echo [work_order_bridge] Starting listener...
echo [work_order_bridge] New local work orders will be synced automatically.
echo.

%PYTHON_CMD% "%SCRIPT%" listen
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo [work_order_bridge] Listener stopped.
) else (
    echo [work_order_bridge] Listener exited with code %EXIT_CODE%.
)
pause
exit /b %EXIT_CODE%
