@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if "%~1"=="" (
  echo Arraste uma pasta de PDFs para este arquivo e solte. O relatorio fica em dist\debug.
  pause
  exit /b 2
)
python -B debug_ocr.py "%~1"
set "result=%errorlevel%"
pause
exit /b %result%
