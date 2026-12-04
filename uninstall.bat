@echo off
set "APPDIR=%~dp0"
if "%APPDIR:~-1%"=="\" set "APPDIR=%APPDIR:~0,-1%"
echo This stops JobHunter and removes it from Windows startup, the Desktop and the Start menu.
echo Your data stays in the "data" folder until you delete this folder yourself.
pause
powershell -NoProfile -ExecutionPolicy Bypass -File "%APPDIR%\tools\stop.ps1" -AppDir "%APPDIR%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%APPDIR%\tools\shortcuts.ps1" -AppDir "%APPDIR%" -Mode uninstall
echo JobHunter was removed from startup.
pause
