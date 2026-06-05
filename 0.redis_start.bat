@echo off
cd /d "%~dp0ruoyi-fastapi-frontend\redis"
redis-server.exe redis.windows.conf
pause