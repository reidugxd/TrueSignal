#!/usr/bin/env bash
# TrueSignal live: porneste sursele care pot rula pe date reale si dashboard-ul pe datele live.
#
#   ./scripts/live.sh                 sursele live + dashboard-ul (http://127.0.0.1:8501, modul Live)
#   ./scripts/live.sh --no-dashboard  doar sursele (dashboard-ul ruleaza deja in alt terminal)
#   ./scripts/live.sh --status        ultimul eveniment al fiecarei surse din data/events/
#
# Ce porneste (fiecare se reporneste singur daca se opreste):
#   galileo     OSNMA pe fluxul live galmon, continuu                         -> data/events/galileo.jsonl
#   adsb        integritatea GNSS din avioane, la 5 min, 80 NM in jurul Constantei (288 de cereri/zi din limita adsb.lol
#               de 500 pe IP: restul ramane pentru pagina Watch, care foloseste acelasi IP) -> data/events/adsb.jsonl
#   maritime    nave fara AIS din GFW, la fiecare ora (GFW_API_TOKEN din .env) -> data/events/maritime.jsonl
#   copernicus  reverificarea celui mai nou produs Sentinel-2 T35TPJ descarcat, la 6 ore (CDSE din .env)
# Nu porneste: EGNOS (simulat pana la EDAS), Kineis si CAMS (cer cutia de teren).
# Jurnalele: data/live/<sursa>.log (data/ nu intra in git). Ctrl+C opreste tot.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
LOGS="$ROOT/data/live"
PORT="${TRUESIGNAL_PORT:-8501}"

status() {
  dashboard/.venv/bin/python - <<'EOF'
import json, pathlib, datetime as dt
now = dt.datetime.now(dt.timezone.utc)
for f in sorted(pathlib.Path("data/events").glob("*.jsonl")):
    last = None
    for line in f.read_text(encoding="utf-8").splitlines():
        try: last = json.loads(line)
        except ValueError: pass
    if not last:
        continue
    t = dt.datetime.fromisoformat(last["time"].replace("Z", "+00:00"))
    age = now - t
    sim = " (simulat)" if (last.get("details") or {}).get("simulated") else ""
    print(f"{f.stem:11s} {last['status']:8s} acum {str(age).split('.')[0]:>16s}  {last.get('site') or 'global'}{sim}")
EOF
}

if [ "${1:-}" = "--status" ]; then status; exit 0; fi
WITH_DASHBOARD=1
[ "${1:-}" = "--no-dashboard" ] && WITH_DASHBOARD=0

# mediile modulelor trebuie sa existe (le creeaza README-ul fiecarui modul sau scripts/setup-mac.sh)
missing=0
for m in galileo adsb maritime copernicus dashboard; do
  if [ ! -x "$m/.venv/bin/python" ]; then echo "lipseste $m/.venv (vezi $m/README.md)"; missing=1; fi
done
[ "$missing" = 1 ] && exit 1

mkdir -p "$LOGS"
trap 'echo; echo "opresc sursele live..."; trap - INT TERM EXIT; kill 0 2>/dev/null; exit 0' INT TERM EXIT

# ruleaza o comanda la nesfarsit: dupa fiecare oprire asteapta $2 secunde si o reporneste
forever() {
  local name="$1" pause="$2"; shift 2
  while true; do
    echo "[$(date -u +%FT%TZ)] start: $*" >>"$LOGS/$name.log"
    "$@" >>"$LOGS/$name.log" 2>&1
    echo "[$(date -u +%FT%TZ)] oprit (cod $?), repornesc in ${pause}s" >>"$LOGS/$name.log"
    sleep "$pause"
  done
}

latest_t35tpj() { ls -t copernicus/downloads/*T35TPJ*.SAFE.zip 2>/dev/null | grep -v tampered | head -1; }

forever galileo 30 galileo/.venv/bin/python galileo/run_osnma.py galmon &
forever adsb 30 adsb/.venv/bin/python adsb/monitor.py --site constanta-terminal --interval 300 &
forever maritime 3600 sh -c 'cd maritime && .venv/bin/python gfw.py --days 14' &
if [ -n "$(latest_t35tpj)" ]; then
  forever copernicus 21600 sh -c "copernicus/.venv/bin/python copernicus/cop_verify.py verify '$(latest_t35tpj)'" &
else
  echo "copernicus: niciun produs T35TPJ in copernicus/downloads/ (vezi copernicus/README.md); sar peste el"
fi

echo "Surse live pornite: galileo (galmon), adsb (5 min), maritime (1 h), copernicus (6 h). Jurnale: data/live/"
echo "Starea: ./scripts/live.sh --status    Oprire: Ctrl+C"

if [ "$WITH_DASHBOARD" = 1 ]; then
  if lsof -iTCP:"$PORT" -sTCP:LISTEN -n -P >/dev/null 2>&1; then
    echo "Dashboard-ul ruleaza deja pe portul $PORT: deschide http://127.0.0.1:$PORT/?mode=live"
  else
    echo "Dashboard: http://127.0.0.1:$PORT/?mode=live"
    dashboard/run.sh >>"$LOGS/dashboard.log" 2>&1 &
  fi
fi
wait
