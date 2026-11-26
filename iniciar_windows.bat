@echo off
cd /d "%~dp0"
python main.py
if errorlevel 1 (
 echo.
 echo Se aparecer 'No module named pygame', execute:
 echo python -m pip install pygame-ce
 pause
)
