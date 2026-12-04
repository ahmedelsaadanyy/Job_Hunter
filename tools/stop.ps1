param([string]$AppDir)
$procs = Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and $_.CommandLine -and $_.CommandLine -like "*run.py*" -and $_.CommandLine -like "*$AppDir*" }
foreach ($p in $procs) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }
Write-Host ("Stopped " + @($procs).Count + " JobHunter process(es).")
