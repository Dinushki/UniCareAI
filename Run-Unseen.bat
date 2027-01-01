@echo off
setlocal
cd /d "%~dp0"
title UniCare AI - Supplementary evaluation
set "PYTHONUTF8=1"
if not exist "app.py" goto wrong
if not exist "Setup.bat" goto wrong
if not exist "evaluate_unicare.py" goto wrong
if not exist "evaluate_unseen.py" goto wrong
call Setup.bat
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -B -u evaluate_unseen.py --open
if errorlevel 2 goto incomplete
if errorlevel 1 goto failed
echo.
echo Save a screenshot of this window before closing it.
pause
exit /b 0
:wrong
echo Copy Run-Unseen.bat and evaluate_unseen.py next to app.py in UniCareAI-v2.1.
goto failed
:incomplete
echo Check ERROR or SKIP rows. Do not report an incomplete run as ten successful tests.
pause
exit /b 2
:failed
echo Check the message above. Open Ollama and use the UniCareAI-v2.1 folder.
pause
exit /b 1
