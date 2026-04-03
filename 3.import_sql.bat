@echo off
call conda activate ruoyi
cd "%~dp0"
python import_db.py
pause