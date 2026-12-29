@echo off
setlocal
cd /d "%~dp0"
title UniCare AI - Screenshot walkthrough
call Setup.bat
if errorlevel 1 goto failed
echo E2 - Local models
ollama list
if errorlevel 1 goto failed
"%PY%" src\ollama_client.py
if errorlevel 1 goto failed
ollama ps
pause
echo E3 - Knowledge base preparation
"%PY%" src\prepare_kb.py
if errorlevel 1 goto failed
pause
echo E4 - MiniLM vector index and retrieval
"%PY%" src\vector_search.py --rebuild
if errorlevel 1 goto failed
pause
echo E5 - Ontology classes, properties and resources
"%PY%" src\student_ontology.py
if errorlevel 1 goto failed
pause
echo E6 - Ordinary versus ontology-assisted RAG
for %%C in (support funding advising study) do (
    "%PY%" src\ontology_rag.py --case %%C --save
    if errorlevel 1 goto failed
    pause
)
echo E8 - Fictional cases only
"%PY%" src\safety_layer.py --group guidance --save
if errorlevel 1 goto failed
pause
"%PY%" src\safety_layer.py --group safety --save
if errorlevel 1 goto failed
echo Use Start.bat for E1 and E7. Run Evaluate.bat for E8 results.
pause
exit /b 0
:failed
echo This step failed. Check the error and make sure both models are available in Ollama.
pause
exit /b 1
