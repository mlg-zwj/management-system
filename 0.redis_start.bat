@echo off
cd /d "%~dp0..\redis"
redis-server.exe redis.windows.conf
pause
