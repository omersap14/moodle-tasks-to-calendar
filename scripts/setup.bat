@echo off
setlocal
cd /d "%~dp0.."
echo === TasksToCalendar setup ===

where py >nul 2>&1 && (set PY=py -3) || (where python >nul 2>&1 && (set PY=python) || (
  echo Python not found. Install Python 3.12 from https://www.python.org/downloads/ ^(tick "Add to PATH"^), then run setup.bat again.
  pause & exit /b 1))

if not exist "%ProgramFiles%\Mozilla Firefox\firefox.exe" if not exist "%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe" (
  echo Firefox not found. Install it from https://www.mozilla.org/firefox/ then run setup.bat again.
  pause & exit /b 1)

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Creating virtual environment...
  %PY% -m venv .venv || (pause & exit /b 1)
)
echo [2/4] Installing packages...
".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt || (pause & exit /b 1)

if not exist "credentials.json" (
  echo.
  echo credentials.json is missing. Create it:
  echo   1. https://console.cloud.google.com/ - create/select a project
  echo   2. APIs ^& Services - Library - enable "Google Calendar API"
  echo   3. OAuth consent screen - External - then Publish app ^(In production^), or sign-in expires every 7 days
  echo   4. Credentials - Create credentials - OAuth client ID - type "Desktop app"
  echo   5. Download the JSON, rename it to credentials.json, put it in this folder
  echo Then run setup.bat again.
  pause & exit /b 1
)

echo [3/4] Google sign-in ^(a browser window will open^)...
".venv\Scripts\python.exe" "py modules\google_auth.py" || (pause & exit /b 1)

echo [3b] Dry run - Firefox opens and logs in to Moodle; nothing is written to your calendar...
".venv\Scripts\python.exe" "py modules\main_sync.py" --dry-run || (pause & exit /b 1)
echo.
echo Real run:
".venv\Scripts\python.exe" "py modules\main_sync.py" --headless || (pause & exit /b 1)
echo.
echo Second run to confirm no duplicates:
".venv\Scripts\python.exe" "py modules\main_sync.py" --headless

echo [4/4] Registering scheduled task...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0register_task.ps1"

echo.
echo Done. Logs go to run_log.txt.
pause
