@echo off
setlocal
cd /d "%~dp0"
if not defined KAT_PYTHON set "KAT_PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%KAT_PYTHON%" (
    echo See README.md for installation or set KAT_PYTHON to your sd-scripts python.exe.
    pause
    exit /b 1
)
set "CUDA_VISIBLE_DEVICES="
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
"%KAT_PYTHON%" -B -X utf8 -u "%~dp0manual_check.py"
set "KAT_CODE=%ERRORLEVEL%"
pause
exit /b %KAT_CODE%
