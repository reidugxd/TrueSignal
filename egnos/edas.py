"""Verifică dacă datele de acces EDAS sunt în `.env` din rădăcină, fără să le afișeze.

    .venv/bin/python edas.py

Chei: EDAS_USERNAME, EDAS_PASSWORD (obligatorii); EDAS_SISNET_HOST, EDAS_SISNET_PORT (dacă pachetul SISNeT le cere).
Clientul SISNeT/FTP nu e scris încă: protocolul de acces EDAS vine în pachetul de după înregistrare (egnos/docs/).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REQUIRED = ("EDAS_USERNAME", "EDAS_PASSWORD")
OPTIONAL = ("EDAS_SISNET_HOST", "EDAS_SISNET_PORT")


def credentials() -> dict[str, str] | None:
    """Datele de acces din mediu sau din .env; None dacă lipsesc cele obligatorii. Nu le afișa."""
    try:
        from dotenv import load_dotenv

        load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
    except ImportError:
        pass
    vals = {k: os.environ.get(k, "") for k in REQUIRED + OPTIONAL}
    return vals if all(vals[k] for k in REQUIRED) else None


def main() -> int:
    credentials()
    for k in REQUIRED + OPTIONAL:
        print(f"{k}: {'setat' if os.environ.get(k) else 'lipsă'}")
    docs = Path(__file__).resolve().parent / "docs"
    n = len([p for p in docs.iterdir() if p.is_file()]) if docs.is_dir() else 0
    print(f"egnos/docs: {n} fișiere")
    return 0 if all(os.environ.get(k) for k in REQUIRED) else 1


if __name__ == "__main__":
    sys.exit(main())
