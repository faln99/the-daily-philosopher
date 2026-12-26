@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
  echo Virtual environment tidak ditemukan. Jalankan run.bat setidaknya sekali.
  pause
  exit /b 1
)
if "%~1"=="" (
  echo Pemulihan hanya untuk SQLite dan harus dilakukan setelah aplikasi serta scheduler ditutup.
  echo Salin path penuh file backup .sqlite3 dari folder instance\backups.
  set /p "BACKUP_FILE=Path backup: "
) else (
  set "BACKUP_FILE=%~1"
)
echo.
echo PERINGATAN: database aktif akan diganti setelah backup tervalidasi.
echo Skrip akan menyimpan salinan database saat ini sebelum pemulihan.
pause
"%PYTHON_EXE%" "%~dp0restore_sqlite_backup.py" "%BACKUP_FILE%"
set "RESTORE_EXIT=%ERRORLEVEL%"
echo.
if "%RESTORE_EXIT%"=="0" (
  echo Proses pemulihan selesai.
) else (
  echo Pemulihan gagal. Periksa pesan di atas; database aktif seharusnya tidak diganti jika validasi gagal.
)
pause
exit /b %RESTORE_EXIT%
