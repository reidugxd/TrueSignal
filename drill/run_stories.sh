#!/usr/bin/env bash
# Povestile celor doua use case-uri, pe date SIMULATE, pentru pagina /story a dashboard-ului.
#
#   drill/run_stories.sh                   ambele povesti (~2 s, fara retea)
#   drill/run_stories.sh wind|cargo        doar una
#   drill/run_stories.sh --wind-t0 2026-11-27T02:00:00Z --cargo-t0 2026-11-26T22:00:00Z
#
# Scrie DOAR in data/events-wind/ si data/events-cargo/ (sterse si refacute la fiecare rulare). Nu atinge
# data/events/, data/events-drill/, .env si nici placa. Dashboard: ./dashboard/run.sh, apoi /story?case=wind.
#
# 1. Noaptea lui Mihai (dobrogea-wind): SCADA tace la 03:00, cutia Kineis semnata continua (~12 MW);
#    timpul GPS al statiei e tras de la 03:03 cu ~1 µs/min fata de timpul Galileo autentificat, pana la ~30 µs.
# 2. Graul Anei (cargo-1): vrachierul paraseste ruta, opreste AIS-ul, apoi il falsifica, bruiaza GNSS la bord si
#    transborda pe mare ~3.000 t; cutia de pe capacul magaziei trimite semnat prin Kineis: furt probabil in curs.
# Dupa fiecare pas, verdictul e calculat cu dashboard/verdict.py la ora pasului; altfel VERIFICARE ESUATA.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
PY_DASH="dashboard/.venv/bin/python"
WIND_OUT="data/events-wind"
CARGO_OUT="data/events-cargo"
WIND_T0=""; CARGO_T0=""; ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    wind|cargo) ONLY="$1"; shift;;
    --wind-t0) WIND_T0="$2"; shift 2;;
    --cargo-t0) CARGO_T0="$2"; shift 2;;
    --fast) shift;;  # compatibil cu run_drill.sh; aici nu exista pauze
    -h|--help) sed -n '2,16p' "$0"; exit 0;;
    *) echo "Optiune necunoscuta: $1 (vezi --help)" >&2; exit 2;;
  esac
done
[ -x "$PY_DASH" ] || { echo "EROARE: lipseste $PY_DASH (vezi dashboard/README.md)" >&2; exit 1; }

# Cheie HMAC doar pentru povesti: aleatoare, numai in mediul acestui proces, neafisata si nescrisa pe disc.
KINEIS_HMAC_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
export KINEIS_HMAC_KEY

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
step_at() { python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(next(s['at'] for s in d['steps'] if s['id']==sys.argv[2]))" "$1/story.json" "$2"; }
check() {  # $1 dir, $2 pas, $3 verdicte asteptate, [$4 corelari asteptate]
  local at; at="$(step_at "$1" "$2")"
  echo "  pasul $2 ($at):"
  "$PY_DASH" drill/replay.py verdict "$1" --at "$at" --expect "$3" | sed 's/^/  /'
  if [ -n "${4:-}" ]; then "$PY_DASH" drill/replay.py correlate "$1" --at "$at" --expect "$4" | sed 's/^/  /'; fi
}

if [ -z "$ONLY" ] || [ "$ONLY" = wind ]; then
  say "Povestea 1 · noaptea lui Mihai · parcul eolian din Dobrogea (simulat)"
  rm -rf "$WIND_OUT"; mkdir -p "$WIND_OUT"
  python3 drill/story_wind.py --out "$WIND_OUT" ${WIND_T0:+--t0 "$WIND_T0"}
  W=dobrogea-wind
  check "$WIND_OUT" normal  "$W=ok,$W.scada=ok,$W.kineis=ok,$W.galileo=ok"
  check "$WIND_OUT" attack  "$W=ok,$W.scada=ok,$W.kineis=ok,$W.galileo=ok"
  check "$WIND_OUT" detect  "$W=alert,$W.scada=unknown,$W.kineis=ok,$W.galileo=alert" "$W=monitoring_blind:medium:scada+kineis"
  check "$WIND_OUT" respond "$W=alert,$W.scada=unknown,$W.kineis=ok,$W.galileo=alert" "$W=monitoring_blind:medium"
fi

if [ -z "$ONLY" ] || [ "$ONLY" = cargo ]; then
  say "Povestea 2 · graul Anei · furt pe mare, de la nava la nava (simulat)"
  rm -rf "$CARGO_OUT"; mkdir -p "$CARGO_OUT"
  python3 drill/story_cargo.py --out "$CARGO_OUT" ${CARGO_T0:+--t0 "$CARGO_T0"}
  R=cargo-1
  check "$CARGO_OUT" normal  "$R=ok,$R.kineis=ok,$R.cargo=ok"
  check "$CARGO_OUT" attack  "$R=warning,$R.kineis=ok,$R.cargo=warning"
  check "$CARGO_OUT" detect  "$R=alert,$R.kineis=ok,$R.cargo=alert" "$R=probable_theft:high:cargo+kineis"
  check "$CARGO_OUT" respond "$R=warning,$R.kineis=ok,$R.cargo=warning,$R.maritime=absent"
fi

say "Gata. Totul e simulat (details.simulated). Real: formatul semnat si decodorul Kineis, regulile si verdictul."
echo "  Dashboard: ./dashboard/run.sh, apoi http://127.0.0.1:8501/story?case=wind si /story?case=cargo"
