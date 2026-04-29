@echo off
setlocal

cd /d "%~dp0"

python "%~dp0material_stock_plus10.py"
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] material stock +10 failed.
    pause
    exit /b %EXIT_CODE%
)

echo.
echo [OK] material stock +10 finished.
pause
exit /b 0
