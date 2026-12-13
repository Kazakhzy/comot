@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Menyiapkan aplikasi untuk pertama kali, tunggu sebentar...
  python -m venv .venv || goto :gagal
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto :gagal
)
start "" ".venv\Scripts\pythonw.exe" app.py
exit /b 0

:gagal
echo.
echo Gagal menyiapkan aplikasi. Pastikan Python sudah terpasang dan internet tersambung.
pause
exit /b 1
