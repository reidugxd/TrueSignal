#!/usr/bin/env bash
# Porneste dashboard-ul. Folosire: ./dashboard/run.sh [mock] [alte optiuni streamlit]
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -x .venv/bin/streamlit ]; then
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python -r requirements.txt
fi
if [ "${1:-}" = "mock" ]; then export TRUESIGNAL_SOURCE=mock; shift; fi
exec .venv/bin/streamlit run app.py --server.headless true --browser.gatherUsageStats false "$@"
