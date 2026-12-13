@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Baru pertama kali dibuka, jadi disiapin dulu ya. Sebentar aja...
  python -m venv .venv || goto :gagal
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt || goto :gagal
)
start "" ".venv\Scripts\pythonw.exe" app.py
exit /b 0

:gagal
echo.
echo Waduh, gagal nyiapin app-nya. Coba cek Python sudah terpasang dan internetnya nyambung.
pause
exit /b 1
