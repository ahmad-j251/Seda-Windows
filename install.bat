@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [!] Python peyda nashod. Python 3.10+ ra az python.org nasb kon.
    pause
    exit /b 1
)

echo [1/3] Building the virtual environment...
python -m venv venv
call venv\Scripts\activate.bat
python -m pip install --upgrade pip

echo [2/3] Installing requirements...
pip install -r requirements.txt || goto :fail

echo [3/3] Downloading the offline speech model...
python tools\download_models.py || goto :fail

echo.
echo Done! Run with: run.bat
pause
exit /b 0

:fail
echo.
echo [!] Install failed. Read the messages above.
pause
exit /b 1
