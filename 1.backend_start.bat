@echo off
call conda activate pan
cd "%~dp0\ruoyi-fastapi-backend"
python app.py --env=dev
pause