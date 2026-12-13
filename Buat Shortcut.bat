@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Comot.lnk'); $s.TargetPath = '%~dp0Jalankan.bat'; $s.WorkingDirectory = '%~dp0'; $s.IconLocation = '%~dp0assets\icon.ico'; $s.WindowStyle = 7; $s.Description = 'Comot'; $s.Save()"
if errorlevel 1 (
  echo Waduh, shortcut-nya gagal dibuat.
) else (
  echo Beres. Shortcut "Comot" sudah nongol di Desktop.
)
pause
