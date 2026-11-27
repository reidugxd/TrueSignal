#!/usr/bin/env bash
# Aduce biblioteca KIM1 din repo-ul organizatorilor (allthingstalk/cassini-hackathons) lângă sketch.
# Fixată la un commit și verificată cu SHA-256: un fișier schimbat nu ajunge în firmware.
# Se rulează o dată, înainte de compilare. Fișierele aduse nu sunt scrise de noi.
set -eu
cd "$(dirname "$0")/TrueSignal"
commit="2aaf37d5ca81ccc940c3f2b0dd24e8efaa7bd8c3"
base="https://raw.githubusercontent.com/allthingstalk/cassini-hackathons/$commit/Cassini_Example_Sketch"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
for f in KIM_Arduino_Library.cpp KIM_Arduino_Library.h; do
  curl -fsSL "$base/$f" -o "$tmp/$f"
done
(cd "$tmp" && shasum -a 256 -c - <<'SUMS'
9f78b9fd8242be2f15f8c41bbf2a8831c29240fc05744d4faf0f5c37ed44a071  KIM_Arduino_Library.cpp
82d9bc90902b3612d8c12a9992825361730ba412a58c8b811a745d4d2e81459e  KIM_Arduino_Library.h
SUMS
) || { echo "EROARE: hash diferit, nu copiez biblioteca" >&2; exit 1; }
cp "$tmp"/KIM_Arduino_Library.cpp "$tmp"/KIM_Arduino_Library.h .
echo "Biblioteca KIM1 verificată și copiată în firmware/TrueSignal/ (commit ${commit:0:7})."
