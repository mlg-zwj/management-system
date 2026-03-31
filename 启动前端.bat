@echo off
echo ========================================
echo    前端服务启动
echo ========================================
echo.
cd /d "%~dp0ruoyi-fastapi-frontend"
npm run dev
pause
