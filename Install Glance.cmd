@echo off
title Install Glance
if not exist "%~dp0installer\windows.ps1" (
  echo Unzip the Glance download first: right-click it, choose Extract All, then run Install Glance from the unzipped folder.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\windows.ps1" %*
echo.
pause
