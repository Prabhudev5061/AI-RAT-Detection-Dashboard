#!/usr/bin/env bash
set -euo pipefail

# AI RAT Detection - System & Network Monitoring Dashboard (Linux / macOS launcher)

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"
REQ_FILE="$PROJECT_DIR/requirements.txt"
MARKER="$VENV_DIR/.deps_installed"

echo "================================================================"
echo " AI RAT Detection - System & Network Monitoring Dashboard"
echo "================================================================"
echo

cd "$PROJECT_DIR"

if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is not installed. Please install Python 3.10+."
    exit 1
fi

if [ ! -d "$VENV_DIR" ]; then
    echo "[1/3] Creating Python virtual environment..."
    python3 -m venv "$VENV_DIR"
else
    echo "[1/3] Using existing virtual environment..."
fi

PYTHON="$VENV_DIR/bin/python"
PIP="$VENV_DIR/bin/pip"

if [ ! -f "$MARKER" ] || { [ -f "$REQ_FILE" ] && [ "$REQ_FILE" -nt "$MARKER" ]; }; then
    echo "[2/3] Installing project dependencies..."
    "$PYTHON" -m pip install --upgrade pip --quiet
    if [ -f "$REQ_FILE" ]; then
        "$PIP" install -r "$REQ_FILE"
    else
        "$PIP" install streamlit psutil plotly pandas reportlab
    fi
    touch "$MARKER"
else
    echo "[2/3] Dependencies up to date (skipping pip install)."
fi

echo "[3/3] Launching AI RAT Detection Dashboard..."
echo "Dashboard URL: http://localhost:8501"
echo "Press Ctrl+C to stop."
echo

exec "$PYTHON" -m streamlit run app.py \
    --server.port 8501 \
    --server.headless false
