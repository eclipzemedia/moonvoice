@echo off
rem moonvoice PreToolUse hook: almost always ends here at once (no Python start). Only while the voice service
rem has written answer.flag (the user spoke and Claude has not answered by voice yet) does hook.py decide.
if not exist "%CLAUDE_PLUGIN_DATA%\answer.flag" exit /b 0
"%~dp0run.cmd" hook.py
