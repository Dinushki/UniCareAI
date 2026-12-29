@echo off
setlocal
cd /d "%~dp0"
title UniCare AI - Local student support
call Setup.bat
if errorlevel 1 goto error
"%PY%" app.py
if errorlevel 1 goto error
exit /b 0
:error
echo Check the messages above. Use Python 3.13 with internet for initial package installation.
echo If port 8501 is in use, stop the earlier app with Ctrl+C.
pause
exit /b 1
