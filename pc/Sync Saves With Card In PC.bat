@echo off
setlocal EnableExtensions
title Sync Saves
cd /d "%~dp0"
echo.
echo   Syncing your Steam saves with the card in this PC.
echo.
set "PY="
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" if exist "%%D\pythonw.exe" set "PY=%%D\python.exe"
if not defined PY for /d %%D in ("%ProgramFiles%\Python3*") do if exist "%%D\python.exe" if exist "%%D\pythonw.exe" set "PY=%%D\python.exe"
if not defined PY (
  echo   Python was not found on this PC. Get it from python.org, then run this again.
  goto end
)
"%PY%" -B "%~dp0Sync Saves\syncsaves.py" card
:end
echo.
pause
