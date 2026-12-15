@echo off
setlocal
cd /d "%~dp0"
if not defined KAT_PYTHON set "KAT_PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%KAT_PYTHON%" (
    echo Python not found: "%KAT_PYTHON%"
    echo See README.md for installation or set KAT_PYTHON to your sd-scripts python.exe.
    pause
    exit /b 1
)
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
if "%~1"=="" (
    "%KAT_PYTHON%" -B -X utf8 "%~dp0studio.py"
) else (
    "%KAT_PYTHON%" -B -X utf8 -u "%~dp0trainer.py" %*
)
if errorlevel 1 (
    pause
    exit /b 1
)
endlocal
