@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0"
set "SCRIPT=%ROOT%scripts\startup\toggle_services.ps1"

echo ========================================
echo Agent 子系统本地调试停止
echo ========================================

if not exist "%SCRIPT%" (
  echo [ERROR] 缺少停止脚本: %SCRIPT%
  pause
  exit /b 1
)

powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%SCRIPT%" -Action stop
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] Agent 停止失败，退出码: %EXIT_CODE%
) else (
  echo [OK] Agent 已停止；根级 Docker PostgreSQL/Redis 默认保留运行
)

pause
exit /b %EXIT_CODE%
