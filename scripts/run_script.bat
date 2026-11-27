@echo off
cd /d "%~dp0.."
".venv\Scripts\python.exe" event_creator.py --headless --log
