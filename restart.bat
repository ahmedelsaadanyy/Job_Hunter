@echo off
cd /d "%~dp0"
echo.
echo  ===== JobHunter restart =====
echo.
echo  [1/2] Stopping JobHunter...
call "%~dp0stop.bat"
echo  [2/2] Starting JobHunter...
call "%~dp0start.bat"
echo.
echo  Done. JobHunter was restarted.
echo  Your dashboard: http://127.0.0.1:8765
echo.
pause
