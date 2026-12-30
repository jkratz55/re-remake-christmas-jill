@echo off
setlocal DisableDelayedExpansion
title Jill Christmas Hoodie - Resident Evil HD Remaster
if not exist "%~dp0setup\Install.ps1" (
    echo Extract the whole ZIP and keep the setup and patches folders next to this file.
    pause
    exit /b 1
)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0setup\Install.ps1"
set "result=%errorlevel%"
if not "%result%"=="0" echo See README.md for troubleshooting.
echo.
pause
exit /b %result%
