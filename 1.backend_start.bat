@echo off
setlocal

set "CONDA_BAT="
if exist "C:\ProgramData\miniconda3\condabin\conda.bat" set "CONDA_BAT=C:\ProgramData\miniconda3\condabin\conda.bat"
if not defined CONDA_BAT if exist "%USERPROFILE%\miniconda3\condabin\conda.bat" set "CONDA_BAT=%USERPROFILE%\miniconda3\condabin\conda.bat"
if not defined CONDA_BAT if exist "%USERPROFILE%\anaconda3\condabin\conda.bat" set "CONDA_BAT=%USERPROFILE%\anaconda3\condabin\conda.bat"
if not defined CONDA_BAT if exist "C:\ProgramData\anaconda3\condabin\conda.bat" set "CONDA_BAT=C:\ProgramData\anaconda3\condabin\conda.bat"

if not defined CONDA_BAT (
  echo [ERROR] conda.bat not found. Please install Miniconda/Anaconda or add conda to PATH.
  pause
  exit /b 1
)

call "%CONDA_BAT%" activate ruoyi
if errorlevel 1 (
  echo [ERROR] Failed to activate conda environment: ruoyi
  echo [INFO] Conda: %CONDA_BAT%
  pause
  exit /b 1
)

cd /d "%~dp0\ruoyi-fastapi-backend"
python app.py --env=dev
pause
