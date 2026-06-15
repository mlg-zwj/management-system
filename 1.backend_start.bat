@echo off
setlocal

set "RUOYI_PYTHON="
if exist "%USERPROFILE%\.conda\envs\ruoyi\python.exe" set "RUOYI_PYTHON=%USERPROFILE%\.conda\envs\ruoyi\python.exe"
if exist "C:\ProgramData\miniconda3\envs\ruoyi\python.exe" set "RUOYI_PYTHON=C:\ProgramData\miniconda3\envs\ruoyi\python.exe"
if exist "%USERPROFILE%\miniconda3\envs\ruoyi\python.exe" set "RUOYI_PYTHON=%USERPROFILE%\miniconda3\envs\ruoyi\python.exe"
if exist "%USERPROFILE%\anaconda3\envs\ruoyi\python.exe" set "RUOYI_PYTHON=%USERPROFILE%\anaconda3\envs\ruoyi\python.exe"
if exist "C:\ProgramData\anaconda3\envs\ruoyi\python.exe" set "RUOYI_PYTHON=C:\ProgramData\anaconda3\envs\ruoyi\python.exe"

if defined RUOYI_PYTHON (
  cd /d "%~dp0\ruoyi-fastapi-backend"
  "%RUOYI_PYTHON%" app.py --env=dev
  pause
  exit /b %ERRORLEVEL%
)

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
