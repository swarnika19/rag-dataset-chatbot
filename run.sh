#!/usr/bin/env bash
# One-click launcher for macOS / Linux: creates a virtual env, installs packages, starts the app.
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python || true)
if [ -z "$PY" ]; then
  echo "Python 3.10-3.12 is required: https://www.python.org/downloads/"; exit 1
fi
[ -d .venv ] || "$PY" -m venv .venv
source .venv/bin/activate
if [ ! -f .venv/installed.flag ]; then
  echo "Installing dependencies (first time only, this can take several minutes)..."
  python -m pip install --upgrade pip
  if [ "$(uname)" = "Linux" ]; then
    # CPU-only PyTorch keeps the download small (no CUDA libraries needed)
    pip install torch --index-url https://download.pytorch.org/whl/cpu
  fi
  pip install -r requirements.txt
  touch .venv/installed.flag
fi
[ -f .env ] || cp .env.example .env
echo "Starting the chatbot at http://localhost:8501 ..."
streamlit run app.py
