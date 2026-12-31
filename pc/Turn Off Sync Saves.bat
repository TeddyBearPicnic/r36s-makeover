@echo off
setlocal EnableExtensions
title Turn Off Sync Saves
cd /d "%~dp0"
echo.
echo   Turning off the Sync Saves helper on this PC.
echo.
set "PY="
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" if exist "%%D\pythonw.exe" set "PY=%%D\python.exe"
if not defined PY for /d %%D in ("%ProgramFiles%\Python3*") do if exist "%%D\python.exe" if exist "%%D\pythonw.exe" set "PY=%%D\python.exe"
if not defined PY (
  echo   Python was not found on this PC. Get it from python.org, then run this again.
  goto end
)
"%PY%" -B "%~dp0Sync Saves\syncsaves.py" off
:end
echo.
pause
