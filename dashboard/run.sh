#!/usr/bin/env bash
# Porneste dashboard-ul. Folosire:
#   ./dashboard/run.sh [mock|drill]                     pagina HTML, http://127.0.0.1:8501 (TRUESIGNAL_PORT schimba portul)
#   ./dashboard/run.sh streamlit [mock|drill] [optiuni]  vechea interfata Streamlit, ca rezerva, http://127.0.0.1:8502
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/streamlit ]; then
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python --require-hashes -r requirements.txt
fi
ui=html
if [ "${1:-}" = streamlit ]; then ui=streamlit; shift; fi
case "${1:-}" in mock|drill) export TRUESIGNAL_SOURCE="$1"; shift;; esac
# Doar pe 127.0.0.1: pe Wi-Fi-ul hackathonului nu trebuie sa vada nimeni dashboard-ul (C3).
if [ "$ui" = html ]; then
  exec .venv/bin/python server.py
fi
exec .venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true \
  --browser.gatherUsageStats false "$@"
