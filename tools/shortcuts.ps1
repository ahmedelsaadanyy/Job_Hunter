param([string]$AppDir, [string]$Mode = "install")
$pyw = Join-Path $AppDir ".venv\Scripts\pythonw.exe"
$run = Join-Path $AppDir "run.py"
$ico = Join-Path $AppDir "jobhunter.ico"
$startup = [Environment]::GetFolderPath('Startup')
$desktop = [Environment]::GetFolderPath('Desktop')
$programs = [Environment]::GetFolderPath('Programs')
$links = @(
  @{ Path = (Join-Path $startup "JobHunter.lnk"); Args = "`"$run`"" },
  @{ Path = (Join-Path $desktop "JobHunter.lnk"); Args = "`"$run`" --open" },
  @{ Path = (Join-Path $programs "JobHunter.lnk"); Args = "`"$run`" --open" }
)
if ($Mode -eq "uninstall") {
  foreach ($l in $links) { if (Test-Path $l.Path) { Remove-Item $l.Path -Force } }
  Write-Host "Shortcuts removed."
  exit 0
}
$sh = New-Object -ComObject WScript.Shell
foreach ($l in $links) {
  $s = $sh.CreateShortcut($l.Path)
  $s.TargetPath = $pyw
  $s.Arguments = $l.Args
  $s.WorkingDirectory = $AppDir
  if (Test-Path $ico) { $s.IconLocation = $ico }
  $s.Description = "JobHunter - automatic job search"
  $s.Save()
}
Write-Host "Shortcuts created: Desktop, Start menu, and Windows startup."
