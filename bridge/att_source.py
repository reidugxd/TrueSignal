"""Citește mesajele Kineis de pe platforma Verhaert Connect (AllThingsTalk), fără copiere de mână.

Convertorul ABCL de pe platformă pune toți cei 23 de octeți în valoarea `raw` (tip `hexstring`).
Modulul acesta întreabă API-ul platformei la câteva secunde, ia valoarea `raw` cu ora ei (`at`)
și o trimite în decodor. Fiecare `at` e trimis o singură dată, chiar după repornire, ca același
mesaj citit de mai multe ori să nu apară ca „repetat”.

Configurare în .env (secrete, nu în git sau chat):
  ATT_DEVICE_ID=...   ID-ul dispozitivului „TrueSignal Field Box” (din adresa paginii lui)
  ATT_TOKEN=...       Device Token: DEVICE SETTINGS > Authentication
  ATT_API_URL=...     pentru Verhaert: https://verhaert.allthingstalk.io (implicit api.allthingstalk.io dă 403)
API: GET {ATT_API_URL}/device/{id}/assets, antet Authorization: Bearer <token>
(docs.allthingstalk.com/developers/api/get-started/).
"""

from __future__ import annotations

import json
import os
import time as _time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_API = "https://api.allthingstalk.io"
USER_AGENT = "TrueSignal-bridge/1.0"


class AttError(Exception):
    pass


def config() -> tuple[str, str, str]:
    device = os.environ.get("ATT_DEVICE_ID", "").strip()
    token = os.environ.get("ATT_TOKEN", "").strip()
    api = os.environ.get("ATT_API_URL", "").strip() or DEFAULT_API
    if not device or not token:
        raise AttError("lipsesc ATT_DEVICE_ID sau ATT_TOKEN în .env")
    if not api.startswith("https://"):
        raise AttError("ATT_API_URL trebuie să înceapă cu https://")
    return api.rstrip("/"), device, token


def fetch_raw(api: str, device: str, token: str, asset: str = "raw", timeout: float = 20) -> tuple[str, str] | None:
    """Întoarce (raw_hex, at) pentru ultima valoare a lui `asset`, sau None dacă nu are încă valoare."""
    req = urllib.request.Request(
        f"{api}/device/{device}/assets",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            assets = json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        raise AttError(f"platforma a răspuns {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise AttError(f"nu pot citi platforma ({exc})") from None
    for item in assets if isinstance(assets, list) else []:
        if item.get("name") != asset:
            continue
        state = item.get("state") or {}
        value, at = state.get("value"), state.get("at")
        if not value or not at:
            return None
        return str(value), str(at)
    raise AttError(f"dispozitivul nu are valoarea „{asset}” (creeaz-o pe platformă, tip String)")


def normalize_time(at: str) -> str:
    """Ora platformei în formatul contractului (UTC, secunde, sufix Z). Dacă nu o înțelege, o lasă cum e."""
    from datetime import datetime, timezone
    try:
        t = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError:
        return at
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class SeenAt:
    """Ține minte ultimul `at` trimis în decodor, ca să nu trimitem același mesaj de două ori."""

    def __init__(self, path: Path):
        self.path = path
        self.last = ""
        if path.exists():
            try:
                self.last = str(json.loads(path.read_text()).get("last_at", ""))
            except (ValueError, AttributeError):
                self.last = ""

    def is_new(self, at: str) -> bool:
        return at != self.last

    def mark(self, at: str) -> None:
        self.last = at
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"last_at": at}))
        tmp.replace(self.path)


def poll(handle, seen: SeenAt, interval: float = 20, once: bool = False, fetch=None, sleep=_time.sleep) -> int:
    """Bucla de citire. `handle(raw, at)` primește fiecare mesaj nou. Întoarce câte mesaje noi au intrat."""
    if fetch is None:
        api, device, token = config()
        fetch = lambda: fetch_raw(api, device, token)  # noqa: E731
    count = 0
    failed = False
    while True:
        try:
            got = fetch()
            failed = False
            if got and seen.is_new(got[1]):
                handle(got[0], got[1])
                seen.mark(got[1])
                count += 1
            elif once:
                print("Legătura cu platforma merge; niciun mesaj nou." if got else
                      "Legătura cu platforma merge; valoarea raw nu are încă niciun mesaj.", flush=True)
        except AttError as exc:
            if not failed or once:
                print(f"ATENȚIE: {exc}", flush=True)
            failed = True
        if once:
            return count
        sleep(interval)
