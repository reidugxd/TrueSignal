"""TrueSignal: reimprospateaza TLE-urile pentru globul cu sateliti (web/globe.js), de pe CelesTrak.

Folosire (din radacina repo-ului sau din dashboard/):
  dashboard/.venv/bin/python dashboard/tle.py          descarca doar daca copia locala are peste 20 h
  dashboard/.venv/bin/python dashboard/tle.py --force  descarca acum

Scrie web/tle/kineis.txt (cei 25 de sateliti Kineis), web/tle/sentinel1.txt (doar Sentinel-1C si 1D, singurii
Sentinel-1 activi; 1A si 1B sunt retrasi) si web/tle/meta.json (cand s-au adus si de unde). Pe scena, fara retea,
pagina foloseste copia locala si arata varsta ei. Un raspuns gresit (HTML, linii stricate, suma de control gresita)
nu suprascrie copia buna. Doar biblioteca standard.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent / "web" / "tle"
BASE = "https://celestrak.org/NORAD/elements/gp.php"
# fisier -> (URL, filtru pe nume sau None, cati sateliti ne asteptam cel putin)
FEEDS = {
    "kineis.txt": (f"{BASE}?NAME=KINEIS&FORMAT=TLE", None, 20),
    "sentinel1.txt": (f"{BASE}?NAME=SENTINEL-1&FORMAT=TLE", {"SENTINEL-1C", "SENTINEL-1D"}, 2),
}
MAX_AGE_H = 20
UA = "TrueSignal-dashboard/1.0 (TLE refresh, once a day)"


def checksum_ok(line: str) -> bool:
    s = sum(int(c) if c.isdigit() else (1 if c == "-" else 0) for c in line[:68])
    return line[68:69].isdigit() and s % 10 == int(line[68])


def parse(text: str) -> list[tuple[str, str, str]]:
    lines = [l.rstrip() for l in text.replace("\r", "").split("\n") if l.strip()]
    out = []
    for i in range(0, len(lines) - 2, 3):
        name, l1, l2 = lines[i].strip(), lines[i + 1], lines[i + 2]
        if not (l1.startswith("1 ") and l2.startswith("2 ") and len(l1) >= 69 and len(l2) >= 69):
            raise ValueError(f"bad TLE block at line {i + 1}")
        if not (checksum_ok(l1) and checksum_ok(l2)):
            raise ValueError(f"bad checksum for {name}")
        out.append((name, l1, l2))
    return out


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(200_000).decode("ascii")


def main(force: bool) -> int:
    OUT.mkdir(parents=True, exist_ok=True)  # OUT e citit la apel (testele il schimba)
    meta_path = OUT / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    fetched = meta.get("fetched_utc")
    if fetched and not force:
        age_h = (datetime.now(timezone.utc) - datetime.fromisoformat(fetched.replace("Z", "+00:00"))).total_seconds() / 3600
        if age_h < MAX_AGE_H:
            print(f"TLE: local copy is {age_h:.1f} h old (< {MAX_AGE_H} h), nothing to do. Use --force to refresh.")
            return 0
    new = {}
    for fname, (url, keep, min_n) in FEEDS.items():
        try:
            sats = parse(fetch(url))
        except Exception as e:  # retea sau raspuns stricat: copia veche ramane
            print(f"TLE: {fname}: {e}; keeping the local copy", file=sys.stderr)
            return 1
        if keep:
            sats = [s for s in sats if s[0] in keep]
        if len(sats) < min_n:
            print(f"TLE: {fname}: only {len(sats)} satellites (expected >= {min_n}); keeping the local copy", file=sys.stderr)
            return 1
        new[fname] = sats
        time.sleep(1)  # CelesTrak cere cereri rare
    for fname, sats in new.items():
        tmp = OUT / (fname + ".tmp")
        tmp.write_text("".join(f"{n}\n{a}\n{b}\n" for n, a, b in sats), encoding="ascii")
        tmp.replace(OUT / fname)
    meta = {"fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": "CelesTrak GP (celestrak.org)",
            "files": {f: {"url": FEEDS[f][0], "satellites": [s[0] for s in new[f]]} for f in new}}
    tmp = OUT / "meta.json.tmp"
    tmp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    tmp.replace(meta_path)
    print(f"TLE: wrote {', '.join(f'{f} ({len(s)})' for f, s in new.items())} to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main("--force" in sys.argv[1:]))
