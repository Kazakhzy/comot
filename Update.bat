@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Jalankan Jalankan.bat dulu satu kali.
  pause
  exit /b 1
)
echo Memperbarui yt-dlp dan gallery-dl...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -U -r requirements.txt
echo.
echo Beres. Tutup app-nya (tombol Keluar), terus buka lagi lewat Jalankan.bat.
pause
