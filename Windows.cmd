@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python portable.py
) else (
  py -3 portable.py
)
if errorlevel 1 (
  echo Verifiez Python 3.10 ou plus recent, Tk et le fichier README.md.
  pause
)
