@echo off
REM SeismicDetect AI - local launch (Windows).
REM Reuses the proven CPU torch venv at ..\seismicfaultnet\.venv.
setlocal
cd /d "%~dp0"
set PYTHONPATH=%CD%
set PORT=%1
if "%PORT%"=="" set PORT=8000
echo Starting SeismicDetect AI on http://127.0.0.1:%PORT%
"..\seismicfaultnet\.venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port %PORT%
endlocal
