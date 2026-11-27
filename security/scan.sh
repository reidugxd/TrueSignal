#!/usr/bin/env bash
# Scanări de securitate pentru tot repo-ul TrueSignal (inclusiv firmware/ și bridge/).
#
#   ./security/scan.sh            toate verificările
#   ./security/scan.sh --offline  fără semgrep (regulile semgrep se descarcă de pe semgrep.dev)
#
# Cere: git, gitleaks >= 8.19 (subcomenzile git/dir), semgrep, python3. Pe Mac: brew install gitleaks semgrep.
# Rapoartele complete ajung în security/reports/ (ignorat de git). Valorile secretelor sunt mereu redactate.
# Fișierele .env și secrets.h NU sunt citite: verificăm doar că sunt ignorate și că nu apar în istoricul git.
# Cod de ieșire: 0 dacă nu s-a găsit nimic grav, 1 dacă există secrete sau fișiere secrete urmărite de git.

set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
OUT=security/reports
CFG=security/.gitleaks.toml
mkdir -p "$OUT"
FAIL=0
OFFLINE=0
[ "${1:-}" = "--offline" ] && OFFLINE=1

say()  { printf '\n== %s\n' "$*"; }
ok()   { printf '  [ok]   %s\n' "$*"; }
bad()  { printf '  [FAIL] %s\n' "$*"; FAIL=1; }
note() { printf '  [info] %s\n' "$*"; }

count_json() {  # numărul de elemente dintr-o listă JSON sau din .results
  python3 -c 'import json,sys
try: d=json.load(open(sys.argv[1]))
except Exception: print("?"); sys.exit()
print(len(d["results"]) if isinstance(d,dict) else len(d))' "$1"
}

# ---------------------------------------------------------------- 1. secretele locale
say "1. Secretele locale (.env, secrets.h): ignorate și absente din istoric"
SECRET_FILES=(.env firmware/TrueSignal/secrets.h cams/.env copernicus/.env galileo/.env dashboard/.env bridge/.env)
for f in "${SECRET_FILES[@]}"; do
  if git check-ignore -q "$f"; then ok "$f e ignorat de git"; else
    if [ -e "$f" ]; then bad "$f există și NU e ignorat de git"; else note "$f nu există și nu e ignorat"; fi
  fi
  if [ -e "$f" ]; then
    perm=$(stat -f %Lp "$f" 2>/dev/null || stat -c %a "$f")
    case "$perm" in 600|400) ok "$f are permisiunile $perm";; *) note "$f are permisiunile $perm (recomandat 600)";; esac
  fi
done
tracked=$(git ls-files | grep -E '(^|/)(\.env|secrets\.h|\.cdsapirc|.*\.pem|.*\.key)$' || true)
if [ -n "$tracked" ]; then bad "fișiere secrete urmărite de git: $tracked"; else ok "niciun .env / secrets.h / .pem / .key urmărit de git"; fi
hist=$(git log --all --name-only --format= | sort -u | grep -E '(^|/)(\.env|secrets\.h|\.cdsapirc|.*\.pem|.*\.key)$' || true)
if [ -n "$hist" ]; then bad "fișiere secrete în istoricul git: $hist"; else ok "niciun .env / secrets.h / .pem / .key în istoricul git ($(git rev-list --all --count) commit-uri)"; fi

# ---------------------------------------------------------------- 2. gitleaks
if command -v gitleaks >/dev/null 2>&1; then
  say "2a. gitleaks git: tot istoricul ($(gitleaks version))"
  gitleaks git . --config "$CFG" --redact --no-banner --log-level warn \
    --report-format json --report-path "$OUT/gitleaks-git.json"
  rc=$?
  n=$(count_json "$OUT/gitleaks-git.json")
  if [ "$rc" -eq 0 ]; then ok "0 secrete în istoric"; else bad "$n posibile secrete în istoric (vezi $OUT/gitleaks-git.json, redactat)"; fi

  say "2b. gitleaks dir: fișierele curente, inclusiv cele neurmărite (fără .venv, vendor, downloads, .env)"
  gitleaks dir . --config "$CFG" --redact --no-banner --log-level warn \
    --report-format json --report-path "$OUT/gitleaks-dir.json"
  rc=$?
  n=$(count_json "$OUT/gitleaks-dir.json")
  if [ "$rc" -eq 0 ]; then ok "0 secrete în fișierele curente"; else bad "$n posibile secrete în fișiere (vezi $OUT/gitleaks-dir.json, redactat)"; fi
else
  bad "gitleaks lipsește (brew install gitleaks)"
fi

# ---------------------------------------------------------------- 3. semgrep
if [ "$OFFLINE" -eq 1 ]; then
  say "3. semgrep: sărit (--offline)"
elif command -v semgrep >/dev/null 2>&1; then
  EXCL=(--exclude .venv --exclude __pycache__ --exclude 'galileo/vendor' --exclude 'copernicus/downloads'
        --exclude 'cams/cache' --exclude 'cams/sim' --exclude data --exclude 'security/reports')
  say "3a. semgrep: Python, secrete, C ($(semgrep --version))"
  semgrep scan --metrics=off --disable-version-check --quiet \
    --config p/python --config p/secrets --config p/c \
    "${EXCL[@]}" --json --output "$OUT/semgrep.json" .
  [ $? -le 1 ] && ok "semgrep: $(count_json "$OUT/semgrep.json") rezultate (vezi $OUT/semgrep.json)" || bad "semgrep a eșuat"

  # semgrep nu recunoaște .ino; scanăm o copie .cpp a sketch-ului Arduino.
  say "3b. semgrep pe sketch-ul Arduino (.ino copiat ca .cpp)"
  TMP=$(mktemp -d)
  for ino in firmware/*/*.ino; do [ -e "$ino" ] && cp "$ino" "$TMP/$(basename "$ino" .ino).cpp"; done
  (cd "$TMP" && semgrep scan --metrics=off --disable-version-check --quiet \
    --config p/c --config p/secrets --json --output "$ROOT/$OUT/semgrep-ino.json" .)
  [ $? -le 1 ] && ok "semgrep .ino: $(count_json "$OUT/semgrep-ino.json") rezultate (vezi $OUT/semgrep-ino.json)" || bad "semgrep .ino a eșuat"
  rm -rf "$TMP"

  say "Rezumat semgrep (regulă, fișier:linie)"
  python3 - "$OUT/semgrep.json" "$OUT/semgrep-ino.json" <<'PY'
import json, sys
for p in sys.argv[1:]:
    try:
        d = json.load(open(p))
    except Exception:
        continue
    for r in d.get("results", []):
        rid = r["check_id"].split(".")[-1]
        sev = r["extra"].get("severity", "?")
        print(f"  {sev:8} {rid:55} {r['path']}:{r['start']['line']}")
    for e in d.get("errors", []):
        print(f"  [eroare semgrep] {str(e.get('message', e))[:120]}")
PY
else
  bad "semgrep lipsește (brew install semgrep)"
fi

# ---------------------------------------------------------------- 4. dependențe (opțional)
say "4. Dependențe Python (opțional, dacă pip-audit e instalat)"
if command -v pip-audit >/dev/null 2>&1; then
  for d in bridge cams copernicus dashboard galileo; do
    [ -f "$d/requirements.txt" ] && { pip-audit -r "$d/requirements.txt" --progress-spinner off && ok "$d: fără vulnerabilități cunoscute" || note "$d: vezi mai sus"; }
  done
else
  note "pip-audit nu e instalat (rulează înainte de demo). cams, copernicus, dashboard, galileo au requirements.txt cu versiuni fixe și hash-uri; bridge încă nu (folderul lui reidu)."
fi

say "Gata. Rapoarte în $OUT/ (nu intră în git)."
[ "$FAIL" -eq 0 ] && echo "REZULTAT: fără probleme grave." || echo "REZULTAT: există probleme, vezi [FAIL] mai sus."
exit "$FAIL"
