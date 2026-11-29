@echo off
cd /d "%~dp0.."
".venv\Scripts\python.exe" "py modules\main_sync.py" --headless --log
