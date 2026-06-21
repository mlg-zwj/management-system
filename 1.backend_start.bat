@echo off
chcp 65001 >nul 2>&1
setlocal

set "BACKEND=%~dp0ruoyi-fastapi-backend"
cd /d "%BACKEND%"

if not exist ".venv\Scripts\python.exe" (
  uv venv .venv || exit /b 1
  uv pip install --python ".venv\Scripts\python.exe" -r requirements.txt || exit /b 1
)

set "APP_ENV=dev"
set "APP_PORT=9099"
set "DB_TYPE=postgresql"
set "DB_HOST=127.0.0.1"
set "DB_PORT=15432"
set "DB_USERNAME=postgres"
set "DB_PASSWORD=postgres"
set "DB_DATABASE=erp"
set "REDIS_HOST=127.0.0.1"
set "REDIS_PORT=16379"
set "REDIS_DATABASE=2"

".venv\Scripts\python.exe" app.py --env=dev
pause
