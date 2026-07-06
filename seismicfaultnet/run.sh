#!/usr/bin/env bash
# SeismicFaultNet launcher (Linux/Mac). Creates a venv on first run, then launches.
set -e
cd "$(dirname "$0")/.."
VENV="seismicfaultnet/.venv"

if [ ! -x "$VENV/bin/python" ]; then
  echo "[SeismicFaultNet] creating virtual environment..."
  python3 -m venv "$VENV"
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
  python -m pip install --upgrade pip
  echo "[SeismicFaultNet] installing dependencies (CPU torch by default)..."
  pip install -r seismicfaultnet/requirements.txt
  echo "[SeismicFaultNet] For an NVIDIA GPU, optionally run:"
  echo "   pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124"
else
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
fi

echo "[SeismicFaultNet] launching dashboard on http://localhost:8501 ..."
streamlit run seismicfaultnet/app/main.py
