@echo off
setlocal

set "REDIS_DIR=%~dp0..\redis"
for %%I in ("%REDIS_DIR%") do set "REDIS_DIR=%%~fI"

if not exist "%REDIS_DIR%\redis-server.exe" (
  echo [WARN] redis-server.exe not found: %REDIS_DIR%
  echo [INFO] Starting management Redis with Docker Desktop...
  docker rm -f management-redis >nul 2>&1
  docker run --name management-redis -p 6379:6379 redis:7
  pause
  exit /b %ERRORLEVEL%
)

cd /d "%REDIS_DIR%"
redis-server.exe redis.windows.conf
pause
