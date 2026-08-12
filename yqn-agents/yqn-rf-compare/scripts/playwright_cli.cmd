@echo off
setlocal EnableExtensions

set "SCRIPT_DIR=%~dp0"
set "LAUNCHER=%SCRIPT_DIR%playwright_cli.py"

where py >nul 2>&1
if not errorlevel 1 (
  py -3 "%LAUNCHER%" %*
  exit /b %ERRORLEVEL%
)

where python >nul 2>&1
if not errorlevel 1 (
  python "%LAUNCHER%" %*
  exit /b %ERRORLEVEL%
)

echo Error: py -3 or python is required to launch playwright-cli. 1>&2
exit /b 1
