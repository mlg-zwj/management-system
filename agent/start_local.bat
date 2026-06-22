@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0"
for %%I in ("%ROOT%..") do set "REPO_ROOT=%%~fI"
set "SCRIPT=%REPO_ROOT%\start_all.ps1"
set "ERP_URL=http://127.0.0.1:18080"

echo ========================================
echo ERPsystem 统一启动
echo ========================================
echo 入口:   ERP 前端 %ERP_URL%
echo Agent:  通过 ERP 菜单进入，不作为独立登录入口
echo.

if not exist "%SCRIPT%" (
  echo [ERROR] 缺少 ERPsystem 启动脚本: %SCRIPT%
  pause
  exit /b 1
)

powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%SCRIPT%"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if not "%EXIT_CODE%"=="0" (
  echo [ERROR] ERPsystem 启动失败，退出码: %EXIT_CODE%
) else (
  echo [OK] ERPsystem 已启动
  echo ERP: %ERP_URL%
  start "" "%ERP_URL%"
)

pause
exit /b %EXIT_CODE%
