@echo off
setlocal

cd /d "%~dp0"

rem PostgreSQL connection settings
set "DB_TYPE=postgresql"
set "DB_HOST=192.168.3.178"
set "DB_PORT=5432"
set "DB_USERNAME=postgres"
set "DB_PASSWORD=123"
set "DB_DATABASE=postgres"
set "DB_SCHEMA=public"

rem Prefer the local PostgreSQL installation, then fall back to PATH.
set "PSQL_BIN=D:\PostgreSQL\bin\psql.exe"

if not exist "%PSQL_BIN%" (
    set "PSQL_BIN=psql"
    where %PSQL_BIN% >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] psql was not found.
        echo Checked: D:\PostgreSQL\bin\psql.exe
        echo If your installation path is different, edit PSQL_BIN in this script.
        pause
        exit /b 1
    )
)

echo WARNING: This will permanently delete data from the following tables:
echo   %DB_SCHEMA%.outsource_batch_item
echo   %DB_SCHEMA%.outsource_batch
echo   %DB_SCHEMA%.outsource_order
echo   %DB_SCHEMA%.work_report
echo   %DB_SCHEMA%.work_order
echo   %DB_SCHEMA%.operationplanresource
echo   %DB_SCHEMA%.operationplanmaterial
echo   %DB_SCHEMA%.operationplan
echo   %DB_SCHEMA%.demand
echo   %DB_SCHEMA%.operationmaterial
echo   %DB_SCHEMA%.suboperation
echo   %DB_SCHEMA%.operation_p
echo   %DB_SCHEMA%.buffer
echo   %DB_SCHEMA%.itemdistribution
echo   %DB_SCHEMA%.itemsupplier
echo   %DB_SCHEMA%.item
echo.
echo Note: dependent child tables are also included automatically to satisfy foreign keys.
echo.
set /p CONFIRM=Type YES to continue: 
if /I not "%CONFIRM%"=="YES" (
    echo Cancelled.
    pause
    exit /b 0
)

set "SQL_FILE=%TEMP%\clear_pg_tables_%RANDOM%%RANDOM%.sql"

> "%SQL_FILE%" (
    echo SET CONSTRAINTS ALL DEFERRED;
    echo DELETE FROM %DB_SCHEMA%.outsource_batch_item;
    echo DELETE FROM %DB_SCHEMA%.outsource_batch;
    echo DELETE FROM %DB_SCHEMA%.outsource_order;
    echo DELETE FROM %DB_SCHEMA%.work_report;
    echo DELETE FROM %DB_SCHEMA%.work_order;
    echo DELETE FROM %DB_SCHEMA%.operationplanresource;
    echo DELETE FROM %DB_SCHEMA%.operationplanmaterial;
    echo DELETE FROM %DB_SCHEMA%.operationplan;
    echo DELETE FROM %DB_SCHEMA%.demand;
    echo DELETE FROM %DB_SCHEMA%.operationmaterial;
    echo DELETE FROM %DB_SCHEMA%.suboperation;
    echo DELETE FROM %DB_SCHEMA%.operation_p;
    echo DELETE FROM %DB_SCHEMA%.buffer;
    echo DELETE FROM %DB_SCHEMA%.itemdistribution;
    echo DELETE FROM %DB_SCHEMA%.itemsupplier;
    echo DELETE FROM %DB_SCHEMA%.item;
)

set "PGPASSWORD=%DB_PASSWORD%"
"%PSQL_BIN%" -h "%DB_HOST%" -p "%DB_PORT%" -U "%DB_USERNAME%" -d "%DB_DATABASE%" -v ON_ERROR_STOP=1 -1 -f "%SQL_FILE%"
set "EXIT_CODE=%ERRORLEVEL%"

del "%SQL_FILE%" >nul 2>&1
set "PGPASSWORD="

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] Table cleanup failed. Nothing was committed.
    pause
    exit /b %EXIT_CODE%
)

echo.
echo [OK] Table data cleared successfully.
pause
exit /b 0
