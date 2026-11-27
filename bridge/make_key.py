"""Generează cheia HMAC comună pentru placă și decodor. Nu o afișează.

  python bridge/make_key.py            creează cheia dacă nu există
  python bridge/make_key.py --sync     rescrie doar firmware/TrueSignal/secrets.h din cheia din .env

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
        "#ifndef TS_SECRETS_H\n#define TS_SECRETS_H\n#include <stdint.h>\n"
        f"static const uint8_t TS_HMAC_KEY[{len(key)}] = {{ {body} }};\n"
        "#endif\n",
        encoding="utf-8",
    )
    os.chmod(SECRETS_H, 0o600)


def main() -> int:
    decoder.load_env()
    existing = os.environ.get("KINEIS_HMAC_KEY", "")
    if "--sync" in sys.argv:
        if not existing:
            sys.exit("EROARE: nu există KINEIS_HMAC_KEY în .env")
        write_secrets_h(decoder.get_key())
        print(f"Am rescris {SECRETS_H.relative_to(ROOT)} din cheia din .env.")
        return 0
    if existing:
        print("Cheia există deja în .env. Nu o schimb (placa ar trebui reprogramată).")
        print("Pentru secrets.h din cheia existentă: python bridge/make_key.py --sync")
        return 0
    key = secrets.token_bytes(32)
    prefix = ""
    if ENV.exists() and ENV.read_text(encoding="utf-8") and not ENV.read_text(encoding="utf-8").endswith("\n"):
        prefix = "\n"
    with ENV.open("a", encoding="utf-8") as f:
        f.write(f"{prefix}KINEIS_HMAC_KEY={key.hex()}\n")
    os.chmod(ENV, 0o600)
    write_secrets_h(key)
    print(f"Cheie nouă de 32 de octeți scrisă în .env și în {SECRETS_H.relative_to(ROOT)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
