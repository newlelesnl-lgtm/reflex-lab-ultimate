@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (set "PY=py -3") else (set "PY=python")
%PY% -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error
%PY% -m PyInstaller --noconfirm --clean --onedir --windowed --name ReflexLabUltimate --collect-all pygame --collect-all chess main.py
if errorlevel 1 goto :error
if not exist "dist\ReflexLabUltimate\data" mkdir "dist\ReflexLabUltimate\data"
if exist "scores.json" if not exist "dist\ReflexLabUltimate\data\scores.json" copy "scores.json" "dist\ReflexLabUltimate\data\scores.json"
echo.
echo Executavel em: dist\ReflexLabUltimate\ReflexLabUltimate.exe
echo Distribua a pasta inteira dist\ReflexLabUltimate
pause
exit /b 0
:error
echo Falha na compilacao. Consulte as mensagens acima.
pause
exit /b 1
