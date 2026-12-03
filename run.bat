@echo off
setlocal
cd /d "%~dp0"
set "HF_HOME=%~dp0.hf_cache"
set "TORCH_HOME=%~dp0.torch_cache"
".venv\Scripts\python.exe" -m src.main %*
