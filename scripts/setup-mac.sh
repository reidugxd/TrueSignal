#!/usr/bin/env bash
# Instalează pe macOS (Apple Silicon sau Intel) tot ce trebuie pentru TrueSignal.
# Se poate rula de mai multe ori: sare peste ce e deja instalat.
#
#   ./scripts/setup-mac.sh           instalează
#   ./scripts/setup-mac.sh --check   doar arată ce lipsește, nu instalează nimic
#   ./scripts/setup-mac.sh --extras  instalează și unelte opționale (ffmpeg, b3sum)
set -u
cd "$(dirname "$0")/.." || exit 1

CHECK=0; EXTRAS=0
for a in "$@"; do
  case "$a" in
    --check) CHECK=1;;
    --extras) EXTRAS=1;;
    -h|--help) sed -n '2,8p' "$0"; exit 0;;
    *) echo "Opțiune necunoscută: $a" >&2; exit 1;;
  esac
done

ok()   { printf '  \033[32mOK\033[0m     %s\n' "$1"; }
miss() { printf '  \033[33mLIPSĂ\033[0m  %s\n' "$1"; MISSING=$((MISSING+1)); }
step() { printf '\n\033[1m%s\033[0m\n' "$1"; }
run()  { if [ "$CHECK" = 1 ]; then miss "$1"; else echo "  -> $1"; shift; "$@" || { echo "  EROARE la: $*" >&2; FAILED=$((FAILED+1)); }; fi; }
MISSING=0; FAILED=0
TODO=()

[ "$(uname -s)" = Darwin ] || { echo "Scriptul e doar pentru macOS." >&2; exit 1; }

# ---------------------------------------------------------------- sistem
step "1. Sistem"
if xcode-select -p >/dev/null 2>&1; then ok "Xcode Command Line Tools"
else
  miss "Xcode Command Line Tools"
  [ "$CHECK" = 1 ] || xcode-select --install
  TODO+=("Termină instalarea Xcode Command Line Tools (fereastra deschisă), apoi rulează din nou scriptul.")
fi

if ! command -v brew >/dev/null 2>&1; then
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && break; done
fi
if command -v brew >/dev/null 2>&1; then ok "Homebrew"
else
  miss "Homebrew"
  echo "  Instalează-l de pe https://brew.sh, apoi rulează din nou scriptul."
  exit 1
fi

# avr-gcc și avrdude din core-ul Arduino există doar pentru Intel, deci pe Apple Silicon trebuie Rosetta.
if [ "$(uname -m)" = arm64 ]; then
  if arch -x86_64 /usr/bin/true >/dev/null 2>&1; then ok "Rosetta 2 (pentru compilatorul AVR)"
  else run "Rosetta 2 (îți cere să accepți licența Apple)" softwareupdate --install-rosetta
  fi
fi

# ---------------------------------------------------------------- brew
step "2. Programe (Homebrew)"
# Arduino IDE 2 aduce propriul arduino-cli: daca nu e in PATH, il folosim pe acela (si in sub-shell-uri).
IDE_CLI_DIR="/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources"
if ! command -v arduino-cli >/dev/null 2>&1 && [ -x "$IDE_CLI_DIR/arduino-cli" ]; then export PATH="$PATH:$IDE_CLI_DIR"; fi
FORMULAE=(git gh jq uv arduino-cli gitleaks semgrep)
[ "$EXTRAS" = 1 ] && FORMULAE+=(ffmpeg b3sum)
for f in "${FORMULAE[@]}"; do
  if brew list --formula "$f" >/dev/null 2>&1 || command -v "$f" >/dev/null 2>&1; then ok "$f"
  else run "brew install $f" brew install "$f"
  fi
done

# ---------------------------------------------------------------- python
step "3. Python 3.12 (prin uv; python3 din sistem e prea vechi)"
if command -v uv >/dev/null 2>&1 && uv python find 3.12 >/dev/null 2>&1; then ok "Python 3.12 ($(uv python find 3.12))"
elif command -v uv >/dev/null 2>&1; then run "uv python install 3.12" uv python install 3.12
else miss "Python 3.12 (instalează întâi uv)"
fi

# Mediu separat pentru fiecare modul cu requirements.txt (cele cerute de scripts/live.sh și drill/run_drill.sh).
# Unde requirements.txt are hash-uri, uv le verifică (--require-hashes). security/ nu are requirements.txt.
for d in adsb maritime cams egnos copernicus dashboard bridge; do
  [ -f "$d/requirements.txt" ] || continue
  if [ -x "$d/.venv/bin/python" ] && [ "$CHECK" = 1 ]; then ok "$d/.venv"; continue; fi
  if [ "$CHECK" = 1 ]; then miss "$d/.venv (din $d/requirements.txt)"; continue; fi
  hashes=(); grep -q -- '--hash' "$d/requirements.txt" && hashes=(--require-hashes)
  echo "  -> $d/.venv"
  { [ -x "$d/.venv/bin/python" ] || uv venv -q --python 3.12 "$d/.venv"; } &&
    uv pip install -q --python "$d/.venv/bin/python" ${hashes[@]+"${hashes[@]}"} -r "$d/requirements.txt" ||
    { echo "  EROARE la $d/requirements.txt" >&2; FAILED=$((FAILED+1)); }
done

# Galileo: galileo/setup.sh clonează OSNMAlib la commit-ul fixat (verifică SHA-ul) și instalează cu --require-hashes.
if [ -x galileo/.venv/bin/python ] && [ -d galileo/vendor/OSNMA/osnma ]; then ok "galileo/.venv + OSNMAlib"
elif [ "$CHECK" = 1 ]; then miss "galileo/.venv + OSNMAlib (galileo/setup.sh)"
else run "galileo/setup.sh (OSNMAlib v3.2.5, commit fixat)" galileo/setup.sh
fi

# ---------------------------------------------------------------- arduino
step "4. Arduino (placa Grove/Seeeduino Lotus și Uno se compilează ca arduino:avr:uno)"
if command -v arduino-cli >/dev/null 2>&1; then
  CFG="$HOME/Library/Arduino15/arduino-cli.yaml"
  [ -f "$CFG" ] || run "arduino-cli config init" arduino-cli config init

  if arduino-cli core list 2>/dev/null | grep -q '^arduino:avr '; then ok "core arduino:avr"
  else run "core arduino:avr" sh -c 'arduino-cli core update-index && arduino-cli core install arduino:avr'
  fi

  # Bibliotecile din codul exemplu allthingstalk/cassini-hackathons, plus HMAC-SHA256 pentru FW.
  # SPA06 e senzorul de presiune din kiturile noi (după oct. 2025), în locul BMP280.
  LIBS=("Grove Temperature And Humidity Sensor@2.0.2"
        "Grove - Barometer Sensor BMP280@1.0.1"
        "Seeed Arduino SPA06@1.0.1"
        "Crypto@0.4.0")
  INSTALLED="$(arduino-cli lib list 2>/dev/null)"
  NEED=()
  for l in "${LIBS[@]}"; do
    name="${l%@*}"
    if printf '%s\n' "$INSTALLED" | grep -qF "$name"; then ok "biblioteca $name"
    else NEED+=("$l")
    fi
  done
  if [ "${#NEED[@]}" -gt 0 ]; then
    run "biblioteci: ${NEED[*]}" sh -c 'arduino-cli lib update-index && arduino-cli lib install "$@"' _ "${NEED[@]}"
  fi
  # Biblioteca KIM1 vine ca fișiere lângă .ino în codul exemplu, nu se instalează separat.
else
  miss "arduino-cli (pasul 2 trebuia să-l instaleze)"
fi

# ---------------------------------------------------------------- verificări
step "5. Verificări"
if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then ok "gh autentificat ($(gh api user --jq .login 2>/dev/null))"
else miss "gh nu e autentificat"; TODO+=("Rulează: gh auth login  (GitHub.com, HTTPS, cu acces la repo)")
fi
if git config user.name >/dev/null && git config user.email >/dev/null; then ok "git user.name / user.email"
else miss "git user.name / user.email"; TODO+=("Setează git config --global user.name și user.email")
fi
if [ -f board.conf ] && command -v gh >/dev/null 2>&1 && ./board.sh whoami >/dev/null 2>&1; then ok "board: rol $(./board.sh whoami)"
else miss "board.sh nu merge încă (gh, invitația la repo sau board.conf)"
fi
# Fluxul galmon folosit de OSNMAlib. Unele rețele Wi-Fi blochează portul.
if nc -z -G 5 86.82.68.237 10000 >/dev/null 2>&1; then ok "flux galmon accesibil (86.82.68.237:10000)"
else miss "flux galmon blocat de rețea; folosește hotspot sau înregistrarea din OSNMAlib"
fi

# ---------------------------------------------------------------- final
step "Rezumat"
if [ "$CHECK" = 1 ]; then echo "  Lipsesc $MISSING elemente. Rulează fără --check ca să le instalezi."
elif [ "$FAILED" -gt 0 ]; then echo "  $FAILED pași au eșuat (vezi EROARE mai sus)."
else echo "  Instalarea s-a terminat."
fi
cat <<'TXT'

Pași pe care îi face omul (scriptul nu îi poate face):
  - Cont gratuit Copernicus Data Space: https://dataspace.copernicus.eu
    Datele de acces în copernicus/.env (CDSE_USERNAME, CDSE_PASSWORD), niciodată în git.
  - Acces la https://verhaert.allthingstalk.com: se cere pe Discord, canalul satellite-iot-support.
  - Uită-te la kit: senzor de temperatură negru = DHT20 (kit nou, cu SPA06), altfel DHT11 + BMP280.
  - La prima conectare a plăcii, macOS poate întreba dacă permiți accesoriul: Allow.
  - Pentru video: Cmd+Shift+5 (cere permisiunea Screen Recording).
TXT
for t in "${TODO[@]+"${TODO[@]}"}"; do echo "  - $t"; done
[ "$FAILED" = 0 ]
