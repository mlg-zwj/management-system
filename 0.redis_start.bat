@echo off
cd /d "%~dp0ruoyi-fastapi-backend\redis"
redis-server.exe redis.windows.conf
pause