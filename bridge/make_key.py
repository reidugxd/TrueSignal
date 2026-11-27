"""Generează cheia HMAC comună pentru placă și decodor. Nu o afișează.

  python bridge/make_key.py            creează cheia dacă nu există
  python bridge/make_key.py --sync     rescrie doar firmware/TrueSignal/secrets.h din cheia din .env
  python bridge/make_key.py --rotate   cheie nouă în locul celei vechi (după predarea kitului sau o stare coruptă)

După --rotate placa trebuie reprogramată. Decodorul vede cheia nouă și pornește contorul de la zero;
mesajele vechi, semnate cu cheia veche, sunt respinse de HMAC.

Scrie:
  - KINEIS_HMAC_KEY=... la finalul .env din rădăcina repo-ului (ignorat de git)
  - firmware/TrueSignal/secrets.h (ignorat de git)
Pe Mac-ul de demo, .env trebuie să aibă aceeași cheie ca placa.
"""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decoder  # noqa: E402

ROOT = decoder.ROOT
ENV = ROOT / ".env"
SECRETS_H = ROOT / "firmware" / "TrueSignal" / "secrets.h"


def write_secrets_h(key: bytes) -> None:
    body = ", ".join(f"0x{b:02X}" for b in key)
    SECRETS_H.write_text(
        "// Generat de bridge/make_key.py. Nu intră în git.\n"
        "// Cheia stă în flash (PROGMEM), nu în RAM. Citește-o cu memcpy_P.\n"
        "#ifndef TS_SECRETS_H\n#define TS_SECRETS_H\n#include <stdint.h>\n"
        "#include <avr/pgmspace.h>\n"
        f"static const uint8_t TS_HMAC_KEY[{len(key)}] PROGMEM = {{ {body} }};\n"
        "#endif\n",
        encoding="utf-8",
    )
    os.chmod(SECRETS_H, 0o600)


def write_env_key(key: bytes) -> None:
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    lines = [ln for ln in lines if not ln.strip().startswith("KINEIS_HMAC_KEY=")]
    lines.append(f"KINEIS_HMAC_KEY={key.hex()}")
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(ENV, 0o600)


def main() -> int:
    decoder.load_env()
    existing = os.environ.get("KINEIS_HMAC_KEY", "")
    if "--sync" in sys.argv:
        if not existing:
            sys.exit("EROARE: nu există KINEIS_HMAC_KEY în .env")
        write_secrets_h(decoder.get_key())
        print(f"Am rescris {SECRETS_H.relative_to(ROOT)} din cheia din .env.")
        return 0
    if existing and "--rotate" not in sys.argv:
        print("Cheia există deja în .env. Nu o schimb (placa ar trebui reprogramată).")
        print("Pentru secrets.h din cheia existentă: python3 bridge/make_key.py --sync")
        print("Pentru o cheie nouă: python3 bridge/make_key.py --rotate")
        return 0
    key = secrets.token_bytes(32)
    write_env_key(key)
    write_secrets_h(key)
    what = "Cheie rotită" if existing else "Cheie nouă"
    print(f"{what}: 32 de octeți scriși în .env și în {SECRETS_H.relative_to(ROOT)}.")
    if existing:
        print("Reprogramează placa cu noul secrets.h. Pe Mac-ul de demo copiază noul .env.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
