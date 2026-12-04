@echo off
set "APPDIR=%~dp0"
if "%APPDIR:~-1%"=="\" set "APPDIR=%APPDIR:~0,-1%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%APPDIR%\tools\stop.ps1" -AppDir "%APPDIR%"
timeout /t 2 >nul
