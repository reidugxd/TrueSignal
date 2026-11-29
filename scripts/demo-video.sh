#!/usr/bin/env bash
# TrueSignal demo video: ~2 minute de produs, fara mana pe mouse, ca sa poti vorbi peste inregistrare.
#
#   ./scripts/demo-video.sh            numaratoare 5 s, apoi scenele intr-o fereastra noua de Chrome
#   ./scripts/demo-video.sh --dry-run  doar afiseaza scenele, URL-urile si duratele
#
# Inregistrare: Cmd+Shift+5, alege fereastra (sau tot ecranul), porneste, apoi ruleaza scriptul (textul: docs/demo-video.md).
# Scenele se schimba din AppleScript in fereastra deschisa de script (prima data macOS cere permisiunea
# Automation: Terminal -> Google Chrome). Fara Chrome, fiecare scena se deschide cu `open` in browserul implicit.
# Povestile avanseaza singure din pagina (/story?...&autoplay=8). Un server deja pornit pe port e refolosit;
# altfel il pornim aici si il oprim la iesire. `&v=globe` schimba URL-ul, ca globul sa se reincarce cu hash-ul lui.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PORT="${TRUESIGNAL_PORT:-8501}"
BASE="http://127.0.0.1:$PORT"
STEP=8   # secunde pe pas in povesti (4 pasi)

# scena|secunde|cale
SCENES=(
  "Sites, drill (simulated): map, timeline, alerts|14|/?mode=drill&lang=en"
  "3D globe: replay of the 28 Nov field test (real Kineis orbits)|14|/?mode=drill&lang=en&v=globe#globe=replay,full"
  "Story 1: wind farm night (simulated), 4 steps|$((4 * STEP + 1))|/story?case=wind&lang=en&autoplay=$STEP"
  "Story 2: grain cargo at sea (simulated), 4 steps|$((4 * STEP + 1))|/story?case=cargo&lang=en&autoplay=$STEP"
  "Sites, live: real public data (Galileo OSNMA, ADS-B, Copernicus)|16|/?mode=live&lang=en"
  "3D globe, live satellites|12|/?mode=live&lang=en&v=globe#globe=live,full"
)

total=0; for s in "${SCENES[@]}"; do IFS='|' read -r _ d _ <<<"$s"; total=$((total + d)); done
if [ "${1:-}" = "--dry-run" ]; then
  t=0
  for s in "${SCENES[@]}"; do
    IFS='|' read -r name d path <<<"$s"
    printf '%02d:%02d  %3ss  %-66s %s\n' $((t / 60)) $((t % 60)) "$d" "$name" "$BASE$path"
    t=$((t + d))
  done
  printf 'total %d:%02d\n' $((total / 60)) $((total % 60)); exit 0
fi

# datele povestilor (simulate, ~2 s); drill-ul doar daca lipseste (nu refacem un drill pregatit)
drill/run_stories.sh >/dev/null || { echo "drill/run_stories.sh a esuat"; exit 1; }
[ -s data/events-drill/galileo.jsonl ] || drill/run_drill.sh --fast >/dev/null || { echo "drill/run_drill.sh a esuat"; exit 1; }

# serverul: refolosim ce raspunde pe port; altfel il pornim noi si il oprim la final
up() { curl -s -o /dev/null --max-time 2 "$BASE/"; }
if ! up; then
  echo "pornesc dashboard-ul pe $PORT..."
  ./dashboard/run.sh >/dev/null 2>&1 &
  SERVER=$!
  trap 'kill "$SERVER" 2>/dev/null' EXIT
  for _ in $(seq 30); do up && break; sleep 1; done
  up || { echo "dashboard-ul nu raspunde pe $BASE"; exit 1; }
fi

CHROME=0; [ -d "/Applications/Google Chrome.app" ] && CHROME=1
WIN=""
show() { # deschide URL-ul in fereastra demo-ului
  if [ "$CHROME" = 1 ] && [ -z "$WIN" ]; then
    WIN=$(osascript -e "tell application \"Google Chrome\"
      activate
      set w to make new window
      set URL of active tab of w to \"$1\"
      return id of w
    end tell") || CHROME=0
  elif [ "$CHROME" = 1 ]; then
    osascript -e "tell application \"Google Chrome\" to set URL of active tab of window id $WIN to \"$1\"" >/dev/null || CHROME=0
  fi
  [ "$CHROME" = 1 ] || open "$1"
}

printf 'demo: %d scene, %d:%02d. Porneste inregistrarea acum (Cmd+Shift+5).\n' ${#SCENES[@]} $((total / 60)) $((total % 60))
for i in 5 4 3 2 1; do printf '\rstarting in %s… ' "$i"; sleep 1; done; echo
START=$(date +%s)
for s in "${SCENES[@]}"; do
  IFS='|' read -r name d path <<<"$s"
  e=$(( $(date +%s) - START ))
  printf '[%02d:%02d] %s (%ss)\n' $((e / 60)) $((e % 60)) "$name" "$d"
  show "$BASE$path"
  sleep "$d"
done
e=$(( $(date +%s) - START ))
printf '[%02d:%02d] gata: opreste inregistrarea (butonul din bara de meniu sau Cmd+Ctrl+Esc).\n' $((e / 60)) $((e % 60))
