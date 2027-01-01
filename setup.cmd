@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
where py >nul 2>&1
if errorlevel 1 goto useuv
py -3.10 -c "import sys" >nul 2>&1
if errorlevel 1 goto useuv
py -3.10 scripts\setup_desk.py %*
exit /b %errorlevel%
:useuv
where uv >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.10 x64 with the Windows py launcher or install uv.
  exit /b 1
)
uv run --no-project --python 3.10 scripts\setup_desk.py %*
exit /b %errorlevel%
