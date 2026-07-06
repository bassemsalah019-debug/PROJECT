@echo off
REM SeismicFaultNet launcher (Windows). Creates a venv on first run, then launches.
setlocal
cd /d "%~dp0.."
set VENV=seismicfaultnet\.venv

if not exist "%VENV%\Scripts\python.exe" (
  echo [SeismicFaultNet] creating virtual environment...
  python -m venv "%VENV%"
  call "%VENV%\Scripts\activate.bat"
  python -m pip install --upgrade pip
  echo [SeismicFaultNet] installing dependencies ^(CPU torch by default^)...
  pip install -r seismicfaultnet\requirements.txt
  echo [SeismicFaultNet] For your RTX GPU, optionally run:
  echo    pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
) else (
  call "%VENV%\Scripts\activate.bat"
)

echo [SeismicFaultNet] launching dashboard on http://localhost:8501 ...
streamlit run seismicfaultnet\app\main.py
endlocal
