@echo off
cd /d "%~dp0"
echo.
echo  ===== JobHunter restart =====
echo.
echo  [1/2] Stopping JobHunter...
call "%~dp0stop.bat"
echo  Waiting for port 8765 to become free...
for /L %%i in (1,1,30) do (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $c = New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1', 8765); $c.Close(); exit 0 } catch { exit 1 }" >nul 2>&1
  if errorlevel 1 goto :port_free
  timeout /t 1 >nul
)
echo.
echo  [ERROR] Port 8765 is still in use after 30 seconds. Stop may have failed.
echo  Please run stop.bat again, then try restart.bat.
echo.
pause
exit /b 1
:port_free
echo  Port 8765 is free.
echo.
echo  [2/2] Starting JobHunter...
call "%~dp0start.bat"
echo  Waiting for JobHunter to respond at http://127.0.0.1:8765 ...
for /L %%i in (1,1,30) do (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8765' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }" >nul 2>&1
  if not errorlevel 1 goto :server_up
  timeout /t 1 >nul
)
echo.
echo  [ERROR] JobHunter did not respond with 200 at http://127.0.0.1:8765 after 30 seconds.
echo  Please run start.bat again or check data\jobhunter.log.
echo.
pause
exit /b 1
:server_up
echo.
echo  Done. JobHunter was restarted.
echo  Your dashboard: http://127.0.0.1:8765
echo.
pause
