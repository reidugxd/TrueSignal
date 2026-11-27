#!/usr/bin/env bash
# Clonează OSNMAlib v3.2.5 (sparse, ~10 MB în loc de ~417 MB) și creează galileo/.venv cu Python 3.12.
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d vendor/OSNMA/osnma ]; then
  mkdir -p vendor
  git clone --depth 1 --filter=blob:none --sparse --branch v3.2.5 https://github.com/Algafix/OSNMA vendor/OSNMA
  git -C vendor/OSNMA sparse-checkout set osnma custom_run live_galmon_run
fi
[ -x .venv/bin/python ] || uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
echo "Gata. Pornește cu: galileo/.venv/bin/python galileo/run_osnma.py sbf"
