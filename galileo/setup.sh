#!/usr/bin/env bash
# Clonează OSNMAlib v3.2.5 (sparse, ~10 MB în loc de ~417 MB) și creează galileo/.venv cu Python 3.12.
set -euo pipefail
cd "$(dirname "$0")"
# Commit-ul tag-ului v3.2.5, verificat pe 27 noiembrie 2026 (git ls-remote). Un tag se poate muta,
# deci după clonare comparăm SHA-ul; altă valoare oprește instalarea (C10).
OSNMA_COMMIT=25aa61de15ea0ffc0bf1bc62ff8214d5898e89e2
if [ ! -d vendor/OSNMA/osnma ]; then
  mkdir -p vendor
  git clone --depth 1 --filter=blob:none --sparse --branch v3.2.5 https://github.com/Algafix/OSNMA vendor/OSNMA
  git -C vendor/OSNMA sparse-checkout set osnma custom_run live_galmon_run
fi
head=$(git -C vendor/OSNMA rev-parse HEAD)
if [ "$head" != "$OSNMA_COMMIT" ]; then
  echo "EROARE: vendor/OSNMA e la $head, nu la $OSNMA_COMMIT (v3.2.5). Șterge vendor/OSNMA și verifică tag-ul." >&2
  exit 1
fi
[ -x .venv/bin/python ] || uv venv --python 3.12 .venv
# requirements.txt e generat cu hash-uri (vezi requirements.in); uv refuză pachetele cu alt hash (C11).
uv pip install --python .venv/bin/python --require-hashes -r requirements.txt
echo "Gata. Pornește cu: galileo/.venv/bin/python galileo/run_osnma.py sbf"
