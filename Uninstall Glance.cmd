@echo off
title Uninstall Glance
if not exist "%~dp0installer\windows.ps1" (
  echo Unzip the Glance download first: right-click it, choose Extract All, then run Uninstall Glance from the unzipped folder.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\windows.ps1" -Uninstall %*
echo.
pause
