#!/usr/bin/env bash
# Exercitiul de criza pe doua locuri (docs/strategy.md, sectiunea 7), cu lanturile reale ale modulelor.
#
#   drill/run_drill.sh                  pas cu pas: Enter intre pasi (prezentare live)
#   drill/run_drill.sh --pause 20       pauza de 20 s intre pasi, fara Enter
#   drill/run_drill.sh --fast           fara pauze
#   drill/run_drill.sh --stop-after 2   se opreste dupa pasul 2 (pentru verificare pe dashboard)
#   drill/run_drill.sh --start 2026-11-26T10:00:00Z   ora T0 a exercitiului, in UTC (implicit: ieri, 10:00 UTC)
#
# Datele sunt in UTC (contractul); orele afisate aici si pe dashboard sunt ora Romaniei (Europe/Bucharest).
#
# Scrie DOAR in data/events-drill/ (sterse si refacute la fiecare rulare) si in data/bridge-state-sim.json
# (starea simularilor Kineis). Nu atinge data/events/, .env si nici placa.
# Dashboard: ./dashboard/run.sh drill  (sau „data/events-drill” din bara laterala).
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
OUT="data/events-drill"
WORK="$OUT/.work"
PY_DASH="dashboard/.venv/bin/python"
PY_GAL="galileo/.venv/bin/python"
PY_COP="copernicus/.venv/bin/python"
PY_CAMS="cams/.venv/bin/python"
PY_EGN="egnos/.venv/bin/python"
PY_MAR="maritime/.venv/bin/python"
# Produsul Sentinel-2 L1C real peste Constanta (tile T35TPJ, 673 MB) si copia lui modificata (copernicus/README.md)
P="S2A_MSIL1C_20261124T090221_N0513_R007_T35TPJ_20261124T110208"
ZIP_OK="copernicus/downloads/$P.SAFE.zip"
ZIP_BAD="copernicus/downloads/$P.tampered.SAFE.zip"
SITE_PORT="constanta-terminal"
SITE_WIND="dobrogea-wind"
# Locul declarat al kitului de teren in exercitiu (parcul eolian). Doar in mediul decodorului, nu in .env.
WIND_LAT=44.580
WIND_LON=28.550

MODE="enter"; PAUSE=0; STOP_AFTER=99; START=""
while [ $# -gt 0 ]; do
  case "$1" in
    --fast) MODE="fast"; shift;;
    --pause) MODE="sleep"; PAUSE="$2"; shift 2;;
    --stop-after) STOP_AFTER="$2"; shift 2;;
    --start) START="$2"; shift 2;;
    -h|--help) sed -n '2,13p' "$0"; exit 0;;
    *) echo "Optiune necunoscuta: $1 (vezi --help)" >&2; exit 2;;
  esac
done
if [ "$MODE" = "enter" ] && [ ! -t 0 ]; then MODE="fast"; fi

for py in "$PY_DASH" "$PY_GAL" "$PY_COP" "$PY_CAMS" "$PY_EGN" "$PY_MAR"; do
  [ -x "$py" ] || { echo "EROARE: lipseste $py (vezi README-ul modulului)" >&2; exit 1; }
done
for f in "$ZIP_OK" "$ZIP_BAD"; do
  [ -f "$f" ] || { echo "EROARE: lipseste $f (vezi copernicus/README.md: download, apoi tamper)" >&2; exit 1; }
done

# T0: implicit ieri, 10:00 UTC (zi, iar CAMS are date reale doar pana ieri).
if [ -z "$START" ]; then
  START="$(python3 -c 'from datetime import datetime,timedelta,timezone as z; print((datetime.now(z.utc)-timedelta(days=1)).strftime("%Y-%m-%dT10:00:00Z"))')"
fi
python3 -c "import sys,datetime; datetime.datetime.strptime(sys.argv[1],'%Y-%m-%dT%H:%M:%SZ')" "$START" \
  || { echo "EROARE: --start trebuie sa fie de forma 2026-11-26T10:00:00Z" >&2; exit 2; }
# ora Romaniei pentru afisare: loc ISO_UTC [format]
loc() { python3 -c "import sys;from datetime import datetime;from zoneinfo import ZoneInfo;print(datetime.fromisoformat(sys.argv[1].replace('Z','+00:00')).astimezone(ZoneInfo('Europe/Bucharest')).strftime(sys.argv[2] if len(sys.argv)>2 else '%Y-%m-%d %H:%M'))" "$@"; }
tplus() { python3 -c "import sys;from datetime import datetime,timedelta as d;print((datetime.strptime(sys.argv[1],'%Y-%m-%dT%H:%M:%SZ')+d(minutes=float(sys.argv[2]))).strftime(sys.argv[3] if len(sys.argv)>3 else '%Y-%m-%dT%H:%M:%SZ'))" "$START" "$@"; }

# Cheie HMAC doar pentru exercitiu: aleatoare, numai in mediul acestui proces, neafisata si nescrisa pe disc.
# Decodorul o ia din mediu inaintea celei din .env. Pe date simulate merge orice cheie (bridge/README.md).
# Fiind noua la fiecare rulare, decodorul porneste contorul simularii de la zero: rulari repetabile.
KINEIS_HMAC_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
export KINEIS_HMAC_KEY

say()  { printf '\n\033[1m%s\033[0m\n' "$*"; }
run()  { printf '  \033[36m$ %s\033[0m\n' "$*"; "$@"; }
pause() {
  case "$MODE" in
    fast) ;;
    sleep) echo "  ... $PAUSE s"; sleep "$PAUSE";;
    enter) read -r -p "  [Enter] pasul urmator " _;;
  esac
}
verdict() { "$PY_DASH" drill/replay.py verdict "$OUT" --expect "$1"; }
correlations() { "$PY_DASH" drill/replay.py correlate "$OUT" --expect "$1"; }
gal_window() {  # $1 = de la minutul (exclusiv), $2 = pana la minutul (inclusiv)
  local after=()
  [ -n "$1" ] && after=(--after "$1")
  python3 drill/replay.py galileo "$WORK/galileo_clean.jsonl" "$OUT/galileo.jsonl" --t0 "$START" \
    --anchor first --anchor-at 0 ${after[@]+"${after[@]}"} --until "$2"
  python3 drill/replay.py galileo "$WORK/galileo_tamper19.jsonl" "$OUT/galileo.jsonl" --t0 "$START" \
    --anchor first-alert --anchor-at 21 ${after[@]+"${after[@]}"} --until "$2" --site "$SITE_PORT"
}
adsb_window() {  # citirile ADS-B sunt deja pe ceasul exercitiului (replay.py adsb); le dozam pe pasi, ca la EGNOS
  local after=()
  [ -n "$1" ] && after=(--after "$1")
  python3 drill/replay.py window "$WORK/adsb.jsonl" "$OUT/adsb.jsonl" --t0 "$START" \
    ${after[@]+"${after[@]}"} --until "$2" --label "adsb site=$SITE_PORT"
}
egn_window() {  # evenimentele EGNOS sunt deja pe ceasul exercitiului (simulate.py --start); le dozam pe pasi
  local after=()
  [ -n "$1" ] && after=(--after "$1")
  python3 drill/replay.py window "$WORK/egnos.jsonl" "$OUT/egnos.jsonl" --t0 "$START" \
    ${after[@]+"${after[@]}"} --until "$2" --label "egnos site=$SITE_PORT"
}
decode() {  # mesajele simulate de pe stdin -> decodorul real -> $OUT/kineis.jsonl
  DEVICE_LAT=$WIND_LAT DEVICE_LON=$WIND_LON python3 bridge/decoder.py stdin \
    --state data/bridge-state-sim.json --site "$SITE_WIND" --events "$OUT/kineis.jsonl"
}
cams_check() {  # CAMS real pe evenimentele kineis rezultate; `site` vine din mesajul kineis (vezi replay.py cams)
  run "$PY_CAMS" cams/check.py --input "$OUT/kineis.jsonl" --out "$WORK/cams_raw.jsonl" || true
  python3 drill/replay.py cams "$WORK/cams_raw.jsonl" "$OUT/kineis.jsonl" "$OUT/cams.jsonl"
}
done_step() { [ "$1" -ge "$STOP_AFTER" ] && { say "Oprit dupa pasul $1 (--stop-after)."; exit 0; }; return 0; }

say "TrueSignal: exercitiu de criza pe doua locuri (T0 = $(loc "$START") ora Romaniei, $START; mod $MODE)"
echo "  Locuri: $SITE_PORT (terminalul din portul Constanta), $SITE_WIND (parcul eolian, kitul Kineis)"
echo "  Iesire: $OUT/  ·  dashboard: ./dashboard/run.sh drill"
rm -rf "$OUT"
mkdir -p "$WORK"

say "Pregatire: lanturile reale ruleaza o data, iesirea lor e pusa pe ceasul exercitiului"
echo "  Galileo: OSNMAlib pe inregistrarea reala Septentrio, curata (global) si cu E19 modificat (simulat, terminalul)."
run "$PY_GAL" galileo/run_osnma.py sbf --out "$WORK/galileo_clean.jsonl" | tail -1
run "$PY_GAL" galileo/run_osnma.py sbf --tamper-svid 19 --out "$WORK/galileo_tamper19.jsonl" | tail -1
echo "  Kineis: simulatorul lui reidu semneaza 6 mesaje (3 bune, 1 modificat, 1 repetat, 1 bun), la 10 min."
printf '  \033[36m$ %s\033[0m\n' "python3 bridge/simulate.py demo --start $START > $WORK/kineis_demo_msgs.jsonl"
python3 bridge/simulate.py demo --start "$START" > "$WORK/kineis_demo_msgs.jsonl"

echo "  EGNOS: mesaje EMS simulate (fara cont EDAS inca), decodate de monitorul real, la terminal."
run "$PY_EGN" egnos/simulate.py --scenario normal --start "$START" --minutes 25 --out "$WORK/egnos_normal.ems" | tail -1
run "$PY_EGN" egnos/simulate.py --scenario lost --start "$(tplus 25)" --minutes 50 --out "$WORK/egnos_lost.ems" | tail -1
run "$PY_EGN" egnos/monitor.py --ems "$WORK/egnos_normal.ems" "$WORK/egnos_lost.ems" --site "$SITE_PORT" \
  --out "$WORK/egnos.jsonl" --replace | tail -1

echo "  ADS-B: adsb/monitor.py pe raspunsurile adsb.lol de proba (simulate, fara retea): normal, apoi bruiaj."
echo "  O citire la 5 min, ca monitorul cu --interval 300: normal T0..T0+25, bruiaj de la T0+29 pana la final."
run "$PY_DASH" adsb/monitor.py --site "$SITE_PORT" --sample normal --out "$WORK/adsb_normal.jsonl" | tail -1
run "$PY_DASH" adsb/monitor.py --site "$SITE_PORT" --sample jammed --out "$WORK/adsb_jammed.jsonl" | tail -2
python3 drill/replay.py adsb "$WORK/adsb_normal.jsonl" "$WORK/adsb.jsonl" --t0 "$START" --from 0 --until 25 --every 5
python3 drill/replay.py adsb "$WORK/adsb_jammed.jsonl" "$WORK/adsb.jsonl" --t0 "$START" --from 29 --until 69 --every 5

echo "  Nave fara AIS: maritime/gfw.py pe raspunsurile GFW de proba (simulate; fara retea si fara token)."
run "$PY_MAR" maritime/gfw.py --sample normal --out "$WORK/maritime_normal.jsonl" --replace | tail -1
run "$PY_MAR" maritime/gfw.py --sample dark --out "$WORK/maritime_dark.jsonl" --replace | tail -1

# ---------------------------------------------------------------- pasul 0
say "Pasul 0 · T0 .. T0+20 min · ambele locuri · totul normal"
gal_window "" 20
egn_window "" 20
adsb_window "" 20
python3 drill/replay.py maritime "$WORK/maritime_normal.jsonl" "$OUT/maritime.jsonl" --t0 "$START" --at 0
run "$PY_COP" copernicus/cop_verify.py verify "$ZIP_OK" --no-write > "$WORK/cop_original.txt" || true
python3 drill/replay.py copernicus "$WORK/cop_original.txt" "$OUT/copernicus.jsonl" --t0 "$START" --at 1 --global
printf '  \033[36m$ %s\033[0m\n' "head -3 kineis_demo_msgs.jsonl | python3 bridge/decoder.py stdin --state data/bridge-state-sim.json --site $SITE_WIND --events $OUT/kineis.jsonl"
head -3 "$WORK/kineis_demo_msgs.jsonl" | decode
cams_check
verdict "$SITE_PORT=ok,$SITE_PORT.egnos=ok,$SITE_PORT.maritime=ok,$SITE_PORT.adsb=ok,$SITE_WIND.maritime=absent,$SITE_PORT.kineis=absent,$SITE_PORT.cams=absent,$SITE_WIND=ok,$SITE_WIND.egnos=absent,$SITE_WIND.adsb=absent"
done_step 0; pause

# ---------------------------------------------------------------- pasul 1
say "Pasul 1 · T0+21 min · $SITE_PORT · OSNMA nu mai verifica tag-urile lui E19 (falsificare simulata)"
gal_window 20 22
egn_window 20 22
adsb_window 20 22
verdict "$SITE_PORT=alert,$SITE_PORT.galileo=alert,$SITE_PORT.egnos=ok,$SITE_WIND=ok,$SITE_WIND.galileo=ok"
done_step 1; pause

# ---------------------------------------------------------------- pasul 2
say "Pasul 2 · T0+24 min · $SITE_PORT · imaginea Sentinel-2 primita pentru raport e modificata"
gal_window 22 24
egn_window 22 24
adsb_window 22 24
run "$PY_COP" copernicus/cop_verify.py verify "$ZIP_BAD" --no-write > "$WORK/cop_tampered.txt" || true
python3 drill/replay.py copernicus "$WORK/cop_tampered.txt" "$OUT/copernicus.jsonl" --t0 "$START" --at 24 \
  --site "$SITE_PORT" --simulated
verdict "$SITE_PORT=alert,$SITE_PORT.copernicus=alert,$SITE_PORT.egnos=ok,$SITE_WIND=ok,$SITE_WIND.copernicus=ok"
done_step 2; pause

# ---------------------------------------------------------------- pasul 3 (EGNOS, extra)
say "Pasul 3 · T0+28 .. T0+30 min · $SITE_PORT · EGNOS: GEO-ul PRN 136 emite MT0, apoi UDREI 15 pe sateliti GPS (simulat)"
gal_window 24 30
egn_window 24 30
adsb_window 24 28
verdict "$SITE_PORT=alert,$SITE_PORT.egnos=alert,$SITE_PORT.adsb=ok,$SITE_PORT.maritime=ok,$SITE_WIND=ok,$SITE_WIND.egnos=absent"
done_step 3; pause

# ---------------------------------------------------------------- pasul 3b (ADS-B, extra)
say "Pasul 3b · T0+29 min · $SITE_PORT · ADS-B: 8 din 26 avioane din jurul portului raporteaza GNSS degradat (NIC/NACp 0; simulat)"
echo "  Masuratoarea e reala ca metoda (integritatea raportata de avioane, adsb.lol); aici raspunsul adsb.lol e de proba."
echo "  Caracterizarea (adsb.characterize): zona avioanelor degradate (unde se termina efectul, nu unde e sursa),"
echo "  intensitatea (NIC/NACp 0 = pozitie pierduta), durata din citirile anterioare, indiciul bruiaj/falsificare."
echo "  Tipul de bruiaj (spot/sweep/barrage) nu se vede din ADS-B: cere un senzor la sol."
adsb_window 28 30
verdict "$SITE_PORT=alert,$SITE_PORT.adsb=alert,$SITE_PORT.egnos=alert,$SITE_WIND=ok,$SITE_WIND.adsb=absent"

# ---------------------------------------------------------------- pasul 4 (nave fara AIS, extra)
say "Pasul 4 · T0+30 min · $SITE_PORT · GFW publica o trecere Sentinel-1 de acum 3 zile: 2 nave fara AIS in rada (simulat)"
python3 drill/replay.py maritime "$WORK/maritime_dark.jsonl" "$OUT/maritime.jsonl" --t0 "$START" --at 30 --last-only
verdict "$SITE_PORT=alert,$SITE_PORT.maritime=warning,$SITE_WIND=ok,$SITE_WIND.maritime=absent"

# ---------------------------------------------------------------- pasul 4b (corelare)
say "Pasul 4b · T0+21 .. T0+30 min · $SITE_PORT · Galileo, EGNOS, avioanele (ADS-B) si navele fara AIS s-au degradat in aceeasi fereastra: un singur incident"
echo "  Luate separat, fiecare sursa pare explicabila. Impreuna: interferenta GNSS probabila (ca la Novorossiysk, 2017)."
echo "  Corelarea nu schimba verdictul (e deja alert); il explica si il ridica la nivel de incident (plan:gnss-interference)."
correlations "$SITE_PORT=gnss_interference:high:galileo+maritime+adsb"  # EGNOS: explicatie alternativa (alt_cause), nu vot
done_step 4; pause

# ---------------------------------------------------------------- pasul 5 (Kineis)
say "Pasul 5 · T0+30 .. T0+40 min · $SITE_WIND · un mesaj Kineis modificat, apoi unul vechi retrimis"
gal_window 30 40
egn_window 30 40
adsb_window 30 40
printf '  \033[36m$ %s\033[0m\n' "sed -n 4,5p kineis_demo_msgs.jsonl | python3 bridge/decoder.py stdin ... --site $SITE_WIND"
sed -n 4,5p "$WORK/kineis_demo_msgs.jsonl" | decode
cams_check
verdict "$SITE_PORT=alert,$SITE_PORT.egnos=alert,$SITE_PORT.adsb=alert,$SITE_PORT.maritime=warning,$SITE_WIND=alert,$SITE_WIND.kineis=alert"
done_step 5; pause

# ---------------------------------------------------------------- pasul 6 (CAMS)
COVER="$(tplus 55 %H:%M)-$(tplus 85 %H:%M)"  # in UTC, pentru bridge/simulate.py
COVER_LOC="$(loc "$(tplus 55)" %H:%M)-$(loc "$(tplus 85)" %H:%M)"
say "Pasul 6 · T0+50 .. T0+70 min · $SITE_WIND · senzorul e acoperit ziua ($COVER_LOC ora Romaniei, $COVER UTC), desi mesajele sunt autentice"
gal_window 40 70
egn_window 40 70
adsb_window 40 70
printf '  \033[36m$ %s\033[0m\n' "sed -n 6p kineis_demo_msgs.jsonl | python3 bridge/decoder.py stdin ... --site $SITE_WIND"
sed -n 6p "$WORK/kineis_demo_msgs.jsonl" | decode
printf '  \033[36m$ %s\033[0m\n' "python3 bridge/simulate.py day --start $(tplus 60) --hours 0.17 --step 10 --covered $COVER | python3 bridge/decoder.py stdin ... --site $SITE_WIND"
python3 bridge/simulate.py day --start "$(tplus 60)" --hours 0.17 --step 10 --covered "$COVER" | decode
cams_check
verdict "$SITE_PORT=alert,$SITE_PORT.egnos=alert,$SITE_PORT.adsb=alert,$SITE_PORT.cams=absent,$SITE_WIND=alert,$SITE_WIND.kineis=ok,$SITE_WIND.cams=alert"
done_step 6; pause

# ---------------------------------------------------------------- pasul 7
say "Pasul 7 · ambele locuri · operatorul urmeaza planul de raspuns (docs/response-plan.md)"
"$PY_DASH" drill/replay.py plan "$OUT"
verdict "$SITE_PORT=alert,$SITE_WIND=alert"

say "Gata. Simulat: falsificarea E19, copia Sentinel modificata, mesajele EGNOS, raspunsurile GFW si adsb.lol si toate mesajele Kineis. Real: OSNMAlib pe o"
echo "  inregistrare reala, verificarea Copernicus pe un produs real, decodorul HMAC, CAMS/pvlib pe ora si locul mesajelor,"
echo "  pragurile NIC/NACp din adsb/adsb.py."
echo "  Fisa verdictului per loc: butoanele de export din dashboard."
