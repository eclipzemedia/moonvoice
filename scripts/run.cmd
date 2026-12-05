@echo off
rem moonvoice launcher: runs a script of the plugin (server.py = MCP server, hook.py = Stop hook) with the
rem Python of the installation made by scripts\setup.ps1. That installation lives in the plugin data folder or,
rem if another folder was chosen during setup, in the folder named in <plugin data>\home.txt.
setlocal
chcp 65001 >nul 2>&1
set "HOME_DIR=%CLAUDE_PLUGIN_DATA%"
if exist "%CLAUDE_PLUGIN_DATA%\home.txt" set /p HOME_DIR=<"%CLAUDE_PLUGIN_DATA%\home.txt"
if not exist "%HOME_DIR%\installed.json" (
  if /i "%~1"=="hook.py" exit /b 0
  echo moonvoice is not set up yet: run /moonvoice in Claude Code. 1>&2
  exit /b 1
)
"%HOME_DIR%\venv\Scripts\python.exe" "%~dp0..\%~1" %2
