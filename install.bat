@echo off
setlocal
title JobHunter setup
cd /d "%~dp0"
set "APPDIR=%~dp0"
if "%APPDIR:~-1%"=="\" set "APPDIR=%APPDIR:~0,-1%"
echo.
echo  ===== JobHunter setup =====
echo.

set "PY="
where py >nul 2>nul && py -3 -c "import sys; assert sys.version_info>=(3,10)" >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && python -c "import sys; assert sys.version_info>=(3,10)" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo  Python 3.10+ was not found. Installing Python 3.12 with winget...
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe""
)
if not defined PY (
  echo.
  echo  Could not install Python automatically.
  echo  Install it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^), then run install.bat again.
  pause
  exit /b 1
)
echo  [1/5] Using Python: %PY%

powershell -NoProfile -ExecutionPolicy Bypass -File "%APPDIR%\tools\stop.ps1" -AppDir "%APPDIR%" >nul 2>nul

if not exist ".venv\Scripts\python.exe" (
  echo  [2/5] Creating a private Python environment...
  %PY% -m venv .venv || (echo  Failed to create the environment. & pause & exit /b 1)
) else (
  echo  [2/5] Python environment already exists.
)

echo  [3/5] Installing components ^(first time takes a few minutes^)...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet --disable-pip-version-check
".venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet --disable-pip-version-check
if errorlevel 1 (
  echo  Installing components failed. Check your internet connection and run install.bat again.
  pause
  exit /b 1
)

echo  [4/5] Creating shortcuts and turning on start-with-Windows...
".venv\Scripts\python.exe" tools\make_icon.py >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%APPDIR%\tools\shortcuts.ps1" -AppDir "%APPDIR%"

echo  [5/5] Starting JobHunter...
start "" ".venv\Scripts\pythonw.exe" "%APPDIR%\run.py" --open
echo.
echo  Done. JobHunter is running ^(look for the blue icon near the clock^).
echo  Your dashboard: http://127.0.0.1:8765
echo  It starts by itself every time you sign in to Windows.
echo.
pause
