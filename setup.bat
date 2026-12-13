@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.13 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --require-hashes --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
echo Selesai. Buka run.bat untuk menjalankan Freedit PDF.
pause
exit /b 0
:failed
echo Pemasangan gagal. Pastikan Python 3.13 dan koneksi internet tersedia.
pause
exit /b 1
