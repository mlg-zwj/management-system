@echo off
call conda activate demo5
cd "%~dp0\ruoyi-fastapi-backend"
python app.py --env=dev
pause