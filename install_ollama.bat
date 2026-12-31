@echo off
cd /d "%~dp0"

rem Use a temp directory inside the project instead of %LOCALAPPDATA%\Temp.
set "TEMP=%~dp0.ollama_tmp"
set "TMP=%TEMP%"
if not exist "%TEMP%" mkdir "%TEMP%"

echo Using TEMP=%TEMP%
powershell -NoProfile -Command "Unblock-File -Path '%~dp0OllamaSetup-v0.5.7.exe' -ErrorAction SilentlyContinue"

echo Starting Ollama installer...
"%~dp0OllamaSetup-v0.5.7.exe"

if errorlevel 1 (
  echo.
  echo Installer returned an error. Try right-clicking this bat file and choosing "Run as administrator".
  pause
)
