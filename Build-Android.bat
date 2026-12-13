@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-Android.ps1"
if errorlevel 1 (
  echo Build failed. Read README.md for setup instructions.
  pause
  exit /b 1
)
echo Build complete. Files are in output.
pause
