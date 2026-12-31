@echo off
setlocal EnableExtensions
title Robot Rescue Mission

cd /d "%~dp0"
echo ==================================================
echo              ROBOT RESCUE MISSION
echo ==================================================
echo.

REM Prefer Python 3.12 because it is a stable supported choice for this project.
set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=py -3.12"
    if not defined PYTHON_CMD (
        py -3.11 --version >nul 2>nul
        if not errorlevel 1 set "PYTHON_CMD=py -3.11"
    )
)

REM Fall back to the Python executable on PATH, but check its version.
if not defined PYTHON_CMD (
    where python >nul 2>nul
    if errorlevel 1 (
        echo ERROR: Python 3.11 or 3.12 was not found.
        echo Install Python 3.12 from https://www.python.org/downloads/
        echo Enable "Add Python to PATH" during installation.
        pause
        exit /b 1
    )
    python -c "import sys; raise SystemExit(0 if (3,11) <= sys.version_info < (3,14) else 1)" >nul 2>nul
    if errorlevel 1 (
        echo ERROR: The Python on PATH is not Python 3.11, 3.12 or 3.13.
        echo Install Python 3.12, then run this file again.
        pause
        exit /b 1
    )
    set "PYTHON_CMD=python"
)

echo Using:
%PYTHON_CMD% --version
echo.

REM Create the project-local virtual environment with the selected interpreter.
if not exist ".venv\Scripts\python.exe" (
    echo Creating the virtual environment...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo ERROR: Could not create .venv.
        pause
        exit /b 1
    )
)

set "VENV_PY=.venv\Scripts\python.exe"
echo Updating pip...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 (
    echo ERROR: pip could not be updated. Check your internet connection.
    pause
    exit /b 1
)

echo.
echo Installing required packages...
"%VENV_PY%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo ERROR: Package installation failed.
    echo Check the Python version and internet connection, then retry.
    pause
    exit /b 1
)

echo.
echo Starting the game at http://127.0.0.1:8765
echo Keep this window open while playing.
echo Press Ctrl+C here to stop the game.
echo.
"%VENV_PY%" -m solara run app.py --host 127.0.0.1 --port 8765

if errorlevel 1 (
    echo.
    echo The game server stopped with an error.
    echo Read the error above. If port 8765 is busy, close the other server
    echo or run manually with: .venv\Scripts\python.exe -m solara run app.py --host 127.0.0.1 --port 8766
    pause
    exit /b 1
)

endlocal
