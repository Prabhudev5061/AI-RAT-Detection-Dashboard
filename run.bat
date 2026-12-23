@echo off
title AI RAT Detection - System & Network Monitoring Dashboard
cd /d "%~dp0"

echo ================================================================
echo  AI RAT Detection - System & Network Monitoring Dashboard
echo ================================================================
echo.

if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo ERROR: Python is not installed or not in PATH.
        echo Please install Python 3.10+ from https://www.python.org/
        pause
        exit /b 1
    )
    set "PY=python"
)

echo Starting Streamlit Cyber Dashboard...
echo Dashboard URL: http://localhost:8501
echo.

"%PY%" -m streamlit run app.py --server.port 8501 --server.headless false

pause
