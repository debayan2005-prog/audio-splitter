@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo The app's Python environment was not found.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" "%~dp0app.py"

if errorlevel 1 pause