@echo off
REM ============================================================================
REM  run-local.bat  -  Frictionless local launch of Cartographer with REAL live AI.
REM  Double-click this file. It serves the app at http://localhost:8080 in HYBRID
REM  mode: cached answers are instant, and anything new is answered live by Gemini
REM  through YOUR gcloud ADC (no IAM, no deploy). First run builds the venv + UI.
REM  Prereqs: python + npm on PATH, and `gcloud auth application-default login` once.
REM ============================================================================
setlocal
cd /d "%~dp0"

REM --- Real-time Gemini via your own Application Default Credentials ---
set CARTOGRAPHER_LLM_MODE=hybrid
set GOOGLE_GENAI_USE_VERTEXAI=TRUE
set GOOGLE_CLOUD_PROJECT=your-gcp-project
set GOOGLE_CLOUD_LOCATION=europe-west1

REM --- Python venv (created + populated on first run) ---
if not exist ".venv\Scripts\python.exe" (
  echo [setup] creating .venv and installing dependencies ^(first run only^)...
  python -m venv .venv || goto :fail
  ".venv\Scripts\python.exe" -m pip install --upgrade pip -q
  ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :fail
)

REM --- Web deps + a ONE-TIME SPA build (only when missing). NO rebuild on every launch: the dist on
REM     disk is already current, and the browser is forced to load it fresh by the cache-buster below
REM     (the SPA shell is also served no-store). Startup stays instant, like before. ---
if not exist "web\node_modules" (
  echo [setup] installing web dependencies ^(first run only^)...
  pushd web
  call npm install || (popd & goto :fail)
  popd
)
if not exist "web\dist\index.html" (
  echo [setup] building the web UI ^(first run only^)...
  pushd web
  call npm run build || (popd & goto :fail)
  popd
)

REM --- Open the browser a few seconds after the server starts. The ?v=<random> cache-buster forces a
REM     FRESH load of the SPA shell every launch, so the browser can never show a stale cached copy
REM     (this is the real "local didn't update" fix — not a rebuild). PowerShell opens the URL so the
REM     query string is passed cleanly (cmd's start mis-parses the '?'). ---
set "FRESH_URL=http://localhost:8080/?v=%RANDOM%%RANDOM%"
start "" /min powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 4; Start-Process '%FRESH_URL%'"

echo.
echo [run] Cartographer is starting at http://localhost:8080   (live AI: hybrid)
echo [run] Press Ctrl+C in this window to stop.
echo.
".venv\Scripts\python.exe" -m uvicorn api.main:app --host 127.0.0.1 --port 8080
goto :eof

:fail
echo.
echo [error] setup failed. Make sure Python and Node/npm are installed and on your PATH,
echo         and that you have run: gcloud auth application-default login
pause
