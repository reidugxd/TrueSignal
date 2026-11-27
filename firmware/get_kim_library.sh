#!/usr/bin/env bash
# Aduce biblioteca KIM1 din repo-ul organizatorilor (allthingstalk/cassini-hackathons) lângă sketch.
# Se rulează o dată, înainte de compilare. Fișierele aduse nu sunt scrise de noi.
set -eu
cd "$(dirname "$0")/TrueSignal"
base="https://raw.githubusercontent.com/allthingstalk/cassini-hackathons/main/Cassini_Example_Sketch"
for f in KIM_Arduino_Library.cpp KIM_Arduino_Library.h; do
  curl -fsSL "$base/$f" -o "$f"
  echo "adus: firmware/TrueSignal/$f ($(wc -c < "$f" | tr -d ' ') octeți)"
done
