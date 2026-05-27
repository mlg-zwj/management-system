@echo off
call conda activate myenv
cd "%~dp0\ruoyi-fastapi-backend"
python app.py --env=dev
pause