@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "ACTION=install"
if /i "%~1"=="--update-only" set "ACTION=update"
if "%ACTION%"=="update" (
    echo Close the trainer and finish all training before updating.
    echo This updates the app from github.com/oron1208/KromossArtistTrainer.
    choice /C YN /N /M "Continue? [Y/N] "
    if errorlevel 2 exit /b 1
    if not errorlevel 1 exit /b 1
)
set "PY=py -3.11"
py -3.11 -I -B -c "import sys; sys.exit(sys.version_info[:2] != (3, 11) or sys.maxsize < 2**32)" >nul 2>&1
if errorlevel 1 set "PY=python"
%PY% -I -B -c "import sys; sys.exit(sys.version_info[:2] != (3, 11) or sys.maxsize < 2**32)" >nul 2>&1
if errorlevel 1 (
    echo Python 3.11 64-bit required. Install with Tcl/Tk and the launcher or add Python to PATH.
    echo https://www.python.org/downloads/release/python-3119/
    pause
    exit /b 1
)
rem Keep the final commands together. The update can replace this file.
(
    %PY% -I -B -X utf8 -u kat_setup.py %ACTION%
    if errorlevel 1 (
        echo Operation stopped. See the message above and README.md.
        pause
        exit /b 1
    )
    pause
    exit /b 0
)
