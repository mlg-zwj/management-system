@echo off
call conda activate pdf_extract
cd "%~dp0"
python import_db.py
pause