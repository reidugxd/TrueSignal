#!/usr/bin/env bash
# Porneste dashboard-ul. Folosire: ./dashboard/run.sh [mock|drill] [alte optiuni streamlit]
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/streamlit ]; then
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python --require-hashes -r requirements.txt
fi
case "${1:-}" in mock|drill) export TRUESIGNAL_SOURCE="$1"; shift;; esac
# Doar pe 127.0.0.1: pe Wi-Fi-ul hackathonului nu trebuie sa vada nimeni dashboard-ul (C3).
exec .venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.headless true \
  --browser.gatherUsageStats false "$@"
