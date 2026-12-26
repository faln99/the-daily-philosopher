@echo off
setlocal
cd /d "%~dp0"

if not exist ".env" (
  echo File .env belum ada. Salin .env.example menjadi .env lalu isi konfigurasi.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Membuat virtual environment Python...
  py -3 -m venv ".venv"
  if errorlevel 1 (
    echo Gagal membuat virtual environment. Pastikan Python 3.10+ terpasang dan perintah py tersedia.
    pause
    exit /b 1
  )
)

set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
set "WAITRESS_EXE=%~dp0.venv\Scripts\waitress-serve.exe"

if not exist "%PYTHON_EXE%" (
  echo Python virtual environment tidak ditemukan: %PYTHON_EXE%
  echo Hapus folder .venv lalu jalankan run.bat kembali untuk membuatnya ulang.
  pause
  exit /b 1
)

echo Memperbarui pip...
"%PYTHON_EXE%" -m pip install --upgrade pip
if errorlevel 1 (
  echo Gagal memperbarui pip. Periksa koneksi internet atau instalasi Python.
  pause
  exit /b 1
)

echo Memasang dependensi aplikasi...
"%PYTHON_EXE%" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (
  echo Gagal memasang dependensi. Periksa koneksi internet dan coba lagi.
  pause
  exit /b 1
)

if not exist "%WAITRESS_EXE%" (
  echo Waitress belum ditemukan setelah instalasi dependensi.
  pause
  exit /b 1
)

echo Membuka worker scheduler pada jendela terpisah...
start "The Daily Philosopher Scheduler" "%~dp0run_scheduler.bat"

echo.
echo Aplikasi akan tersedia di http://127.0.0.1:5000
echo Tekan Ctrl+C pada jendela ini untuk menghentikan server web.
echo.
"%WAITRESS_EXE%" --listen=127.0.0.1:5000 run:app

echo.
echo Server web telah berhenti.
pause
