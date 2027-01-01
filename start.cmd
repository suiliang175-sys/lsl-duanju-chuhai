@echo off
setlocal
cd /d "%~dp0scripts"
set PYTHONUTF8=1
if not exist ".venv\Scripts\pythonw.exe" (
  echo Run setup.cmd first.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" launch.py
