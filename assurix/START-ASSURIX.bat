@echo off
setlocal
title ASSURIX - Starting
rem Double-click launcher. Works from any folder: it always runs from its own location,
rem so wrong-folder and execution-policy errors cannot happen.
cd /d "%~dp0"

if not exist "backend\app\main.py" goto wrong_place
if not exist "frontend\package.json" goto wrong_place

echo ============================================
echo  ASSURIX - one-click start
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 goto no_python
where npm >nul 2>nul
if errorlevel 1 goto no_node

rem ---- First-time backend setup (skipped once done) ----
if exist "backend\.venv\Scripts\python.exe" goto venv_ready
echo [1/5] Creating backend environment - first run only, takes a minute...
python -m venv backend\.venv
if errorlevel 1 goto setup_failed
"backend\.venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto setup_failed
:venv_ready

echo [2/5] Checking demo database (seed is idempotent - safe every run)...
pushd backend
".venv\Scripts\python.exe" -m app.seed
popd
if errorlevel 1 goto setup_failed

rem ---- First-time frontend setup (skipped once done) ----
if exist "frontend\node_modules" goto node_ready
echo [3/5] Installing frontend packages - first run only, takes a minute...
pushd frontend
call npm install
popd
if errorlevel 1 goto setup_failed
:node_ready

rem ---- Clear stale servers from earlier runs ----
echo [4/5] Clearing any old ASSURIX servers on ports 5173, 8000, 9000...
powershell -NoProfile -Command "foreach ($p in 5173,8000,9000) { Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue } }"
timeout /t 2 /nobreak >nul

rem ---- Start mock tools and backend in their own windows ----
echo [5/5] Starting mock tools :9000 and backend :8000...
start "ASSURIX Mock Tools :9000 - keep open" cmd /k "cd backend && set MOCK_TOOLS_DB=meridian_tools.sqlite3&& set MOCK_TOOLS_LOG=meridian_tools_log.jsonl&& .venv\Scripts\python.exe -B -m uvicorn mock_server:app --app-dir ..\data\ps2_mock_company\tools --host 127.0.0.1 --port 9000"
start "ASSURIX Backend :8000 - keep open" cmd /k "cd backend && .venv\Scripts\python.exe -m uvicorn app.demo:app --host 127.0.0.1 --port 8000"

rem ---- Wait until the backend actually answers before starting the frontend,
rem ---- so the site never shows proxy ECONNREFUSED errors.
echo Waiting for backend to answer on http://127.0.0.1:8000/health ...
for /l %%i in (1,1,40) do (
  curl -s -o nul http://127.0.0.1:8000/health && goto backend_up
  timeout /t 1 /nobreak >nul
)
echo.
echo Backend did not answer after 40 seconds.
echo Look at the "ASSURIX Backend :8000" window - the error there is the real cause.
pause
exit /b 1

:backend_up
echo Backend is up. Starting frontend :5173...
start "ASSURIX Frontend :5173 - keep open" cmd /k "cd frontend && npm run dev"
for /l %%i in (1,1,40) do (
  curl -s -o nul http://127.0.0.1:5173/ && goto frontend_up
  timeout /t 1 /nobreak >nul
)
echo Frontend did not answer after 40 seconds - check the "ASSURIX Frontend" window.
pause
exit /b 1

:frontend_up
echo.
echo ============================================
echo  ASSURIX is running:  http://localhost:5173
echo  Click "Launch Demo" for Employee / Approver / Admin.
echo  Keep the three ASSURIX windows open while demoing.
echo  To stop everything, close those three windows.
echo ============================================
start "" http://localhost:5173
pause
exit /b 0

:wrong_place
echo This file must sit in the assurix project root,
echo next to the backend and frontend folders.
echo Extract the whole ZIP first, then double-click START-ASSURIX.bat inside assurix.
pause
exit /b 1

:no_python
echo Python was not found. Install Python 3.11+ from python.org,
echo tick "Add python.exe to PATH", then double-click this file again.
pause
exit /b 1

:no_node
echo Node.js / npm was not found. Install Node 18+ from nodejs.org,
echo then double-click this file again.
pause
exit /b 1

:setup_failed
echo.
echo Setup failed - the error above is the real cause.
echo Fix that, then double-click START-ASSURIX.bat again.
pause
exit /b 1
