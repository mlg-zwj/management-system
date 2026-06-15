@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0"
set "SCRIPT=%ROOT%scripts\startup\toggle_services.ps1"

echo ========================================
echo Agent 本地启动
echo ========================================
echo Docker: db / auth_db / redis
echo 本机:   后端 19080 / 前端 19081
echo Python: 优先 CONDA_ENV=rljqlc（见 .env）
echo.

if not exist "%SCRIPT%" (
  echo [ERROR] 缺少启动脚本: %SCRIPT%
  pause
  exit /b 1
)

powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%SCRIPT%" -Action start
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] Agent 启动失败，退出码: %EXIT_CODE%
  echo 日志目录: %ROOT%logs
) else (
  echo [OK] Agent 已启动
  echo 前端: http://127.0.0.1:19081/chat
  echo 后端: http://127.0.0.1:19080/health
)

pause
exit /b %EXIT_CODE%
