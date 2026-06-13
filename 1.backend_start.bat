@echo off
call conda activate ruoyi
cd "%~dp0\ruoyi-fastapi-backend"
python app.py --env=dev
pause