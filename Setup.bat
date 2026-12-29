@echo off
cd /d "%~dp0"
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" (
    echo Setting up a new environment in this folder ...
    python -m venv .venv
    if errorlevel 1 exit /b 1
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import rdflib, pyparsing; assert rdflib.__version__=='7.6.0' and pyparsing.__version__=='3.3.4'" >nul 2>&1
if errorlevel 1 (
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 exit /b 1
)
if not exist "vector_db\chunks.json" (
    "%PY%" src\prepare_kb.py
    if errorlevel 1 exit /b 1
)
exit /b 0
