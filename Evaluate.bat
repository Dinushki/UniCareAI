@echo off
setlocal
cd /d "%~dp0"
title UniCare AI - Model evaluation
call Setup.bat
if errorlevel 1 goto failed
"%PY%" -m unittest discover -s tests
if errorlevel 1 goto failed
"%PY%" evaluate_unicare.py
if errorlevel 1 goto failed
echo Review the HTML and CSV files in tests\results and take a screenshot of the summary.
explorer "%CD%\tests\results"
pause
exit /b 0
:failed
echo Evaluation incomplete. Check the details above and make sure both Ollama models are ready.
pause
exit /b 1
