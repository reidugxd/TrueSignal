#!/usr/bin/env bash
# Porneste dashboard-ul. Folosire:
#   ./dashboard/run.sh [mock|drill]    pagina HTML, http://127.0.0.1:8501 (TRUESIGNAL_PORT schimba portul)
set -euo pipefail
cd "$(dirname "$0")"
if ! .venv/bin/python -c "import pandas" 2>/dev/null; then
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python --require-hashes -r requirements.txt
fi
case "${1:-}" in mock|drill) export TRUESIGNAL_SOURCE="$1"; shift;; esac
# server.py asculta doar pe 127.0.0.1: pe Wi-Fi-ul hackathonului nu trebuie sa vada nimeni dashboard-ul (C3).
exec .venv/bin/python server.py
