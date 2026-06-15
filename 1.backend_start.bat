@echo off
chcp 65001 >nul 2>&1
setlocal EnableDelayedExpansion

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

cd /d "%BACKEND_DIR%"

rem ===== 方式一：直接使用 conda 环境里的 python.exe（不依赖 conda activate） =====
set "CONDA_PYTHON="
if exist "%USERPROFILE%\.conda\envs\%CONDA_ENV%\python.exe" (
    set "CONDA_PYTHON=%USERPROFILE%\.conda\envs\%CONDA_ENV%\python.exe"
) else if exist "%USERPROFILE%\miniconda3\envs\%CONDA_ENV%\python.exe" (
    set "CONDA_PYTHON=%USERPROFILE%\miniconda3\envs\%CONDA_ENV%\python.exe"
) else if exist "%USERPROFILE%\anaconda3\envs\%CONDA_ENV%\python.exe" (
    set "CONDA_PYTHON=%USERPROFILE%\anaconda3\envs\%CONDA_ENV%\python.exe"
) else if exist "C:\ProgramData\miniconda3\envs\%CONDA_ENV%\python.exe" (
    set "CONDA_PYTHON=C:\ProgramData\miniconda3\envs\%CONDA_ENV%\python.exe"
) else if exist "C:\ProgramData\anaconda3\envs\%CONDA_ENV%\python.exe" (
    set "CONDA_PYTHON=C:\ProgramData\anaconda3\envs\%CONDA_ENV%\python.exe"
)

if defined CONDA_PYTHON (
    echo [OK] 使用 conda Python: !CONDA_PYTHON!
    set "APP_RELOAD=false"
    "!CONDA_PYTHON!" app.py --env=dev
    goto :end
)

rem ===== 方式二：CALL conda.bat activate（cmd 批处理正确写法） =====
where conda >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%C in ('where conda 2^>nul') do (
        set "CONDA_BAT=%%~dpCconda.bat"
        if exist "!CONDA_BAT!" (
            call "!CONDA_BAT!" activate %CONDA_ENV%
            if not errorlevel 1 (
                echo [OK] 使用 conda activate: %CONDA_ENV%
                set "APP_RELOAD=false"
                python app.py --env=dev
                goto :end
            )
        )
    )
)

rem ===== 方式三：项目 .venv 兜底 =====
set "VENV_PY=%BACKEND_DIR%\.venv\Scripts\python.exe"
if exist "%VENV_PY%" (
    echo [OK] 使用 .venv: %VENV_PY%
    set "APP_RELOAD=false"
    "%VENV_PY%" app.py --env=dev
    goto :end
)

echo [ERROR] 未找到 conda 环境 "%CONDA_ENV%" 或 .venv
echo 请先执行:
echo   conda activate %CONDA_ENV%
echo   cd ruoyi-fastapi-backend
echo   python -m uv venv .venv
echo   python -m uv pip install --python .venv\Scripts\python.exe -r requirements.txt
pause
exit /b 1

:end
pause
