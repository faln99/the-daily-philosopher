@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
  echo Python virtual environment tidak ditemukan: %PYTHON_EXE%
  echo Jalankan run.bat terlebih dahulu.
  pause
  exit /b 1
)

echo The Daily Philosopher scheduler sedang berjalan.
echo Tutup jendela ini untuk menghentikan scheduler.
echo.
"%PYTHON_EXE%" "%~dp0scheduler.py"

echo.
echo Scheduler telah berhenti.
pause
