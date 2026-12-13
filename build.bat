@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Jalankan setup.bat terlebih dahulu.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pip install --require-hashes --only-binary=:all: -r requirements-dev.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m PyInstaller --noconfirm "Fredit PDF.spec"
if errorlevel 1 exit /b 1
echo Aplikasi tersedia di dist\Fredit PDF.exe
pause
