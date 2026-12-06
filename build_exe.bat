@echo off
setlocal
cd /d "%~dp0"
echo Installing project dependencies...
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)
echo Building Windows executable...
py -m PyInstaller --noconfirm --clean --onefile --windowed --name "StealAnEggServerHopper" app.py
if errorlevel 1 (
  echo Build failed. Review the error above.
  pause
  exit /b 1
)
echo.
echo Build complete: dist\StealAnEggServerHopper.exe
pause
