@echo off
setlocal EnableExtensions
title Set Up Sync Saves
cd /d "%~dp0"
echo.
echo   This puts Sync Saves on your R36S card and starts a small helper on this PC.
echo   The helper starts with Windows and only looks for your own R36S.
echo.
set "PY="
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" if exist "%%D\pythonw.exe" set "PY=%%D\python.exe"
if not defined PY for /d %%D in ("%ProgramFiles%\Python3*") do if exist "%%D\python.exe" if exist "%%D\pythonw.exe" set "PY=%%D\python.exe"
if not defined PY (
  echo   Python was not found on this PC. Get it from python.org, then run this again.
  goto end
)
"%PY%" -B "%~dp0Sync Saves\syncsaves.py" setup
:end
echo.
pause
