@echo off
setlocal

rem ===== 按本机修改 Redis 安装目录 =====
set "REDIS_HOME=D:\redis"

if not exist "%REDIS_HOME%\redis-server.exe" (
    echo [ERROR] 找不到 Redis: %REDIS_HOME%\redis-server.exe
    echo 请编辑本脚本中的 REDIS_HOME
    pause
    exit /b 1
)

cd /d "%REDIS_HOME%"
redis-server.exe redis.windows.conf
pause
