"""Ce sateliți GPS sunt deasupra orizontului la un loc dat (din elementele orbitale publice CelesTrak).

Fără receptor nu știm ce sateliți „vede” locul. Îi calculăm din orbite: SGP4 pe elementele GP ale
constelației GPS operaționale. Precizia (câțiva km) ajunge pentru o mască de elevație.
Dacă nu avem elementele, `visible_prns` întoarce None și monitorul consideră relevanți toți sateliții GPS din mască.
"""

from __future__ import annotations

import datetime as dt
import math
import re
import time
import urllib.request
from pathlib import Path

CELESTRAK_GPS = "https://celestrak.org/NORAD/elements/gp.php?GROUP=gps-ops&FORMAT=tle"
CACHE = Path(__file__).resolve().parent / "cache" / "gps-ops.tle"
MAX_AGE_S = 24 * 3600

_PRN = re.compile(r"\(PRN\s*(\d+)\)")
_WGS84_A = 6378137.0
_WGS84_E2 = 6.69437999014e-3


def load_tle(mode: str = "auto", path: Path | None = None) -> dict[int, tuple[str, str]] | None:
    """mode: `auto` (cache de cel mult o zi, altfel descarcă), `cache` (doar fișierul local), `none`."""
    if mode == "none":
        return None
    p = path or CACHE
    if mode == "auto" and (not p.exists() or time.time() - p.stat().st_mtime > MAX_AGE_S):
        try:
            req = urllib.request.Request(CELESTRAK_GPS, headers={"User-Agent": "truesignal-egnos/0.1"})
            with urllib.request.urlopen(req, timeout=20) as r:
                text = r.read().decode("ascii", "replace")
            if "1 " in text and "(PRN" in text:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)
        except OSError:
            pass  # rămânem pe cache, dacă există
    if not p.exists():
        return None
    lines = [ln.rstrip() for ln in p.read_text().splitlines() if ln.strip()]
    out: dict[int, tuple[str, str]] = {}
    for i in range(len(lines) - 2):
        m = _PRN.search(lines[i])
        if m and lines[i + 1].startswith("1 ") and lines[i + 2].startswith("2 "):
            out[int(m.group(1))] = (lines[i + 1], lines[i + 2])
    return out or None


def _gmst(jd_ut1: float) -> float:
    t = (jd_ut1 - 2451545.0) / 36525.0
    g = 67310.54841 + (876600.0 * 3600 + 8640184.812866) * t + 0.093104 * t * t - 6.2e-6 * t ** 3
    return math.radians((g % 86400) / 240.0)


def _ecef_site(lat: float, lon: float, h: float = 0.0) -> tuple[float, float, float]:
    la, lo = math.radians(lat), math.radians(lon)
    n = _WGS84_A / math.sqrt(1 - _WGS84_E2 * math.sin(la) ** 2)
    return ((n + h) * math.cos(la) * math.cos(lo), (n + h) * math.cos(la) * math.sin(lo),
            (n * (1 - _WGS84_E2) + h) * math.sin(la))


def elevations(tles: dict[int, tuple[str, str]], when: dt.datetime, lat: float, lon: float) -> dict[int, float]:
    from sgp4.api import Satrec, jday

    jd, fr = jday(when.year, when.month, when.day, when.hour, when.minute, when.second + when.microsecond / 1e6)
    th = _gmst(jd + fr)
    sx, sy, sz = _ecef_site(lat, lon)
    la, lo = math.radians(lat), math.radians(lon)
    up = (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))
    out: dict[int, float] = {}
    for prn, (l1, l2) in tles.items():
        err, r, _v = Satrec.twoline2rv(l1, l2).sgp4(jd, fr)
        if err:
            continue
        x, y, z = (c * 1000.0 for c in r)  # TEME, km -> m; rotire cu GMST spre ECEF (fără mișcarea polului)
        ex, ey = x * math.cos(th) + y * math.sin(th), -x * math.sin(th) + y * math.cos(th)
        dx, dy, dz = ex - sx, ey - sy, z - sz
        rng = math.sqrt(dx * dx + dy * dy + dz * dz)
        out[prn] = math.degrees(math.asin((dx * up[0] + dy * up[1] + dz * up[2]) / rng))
    return out


def visible_prns(tles, when: dt.datetime, lat: float, lon: float, mask_deg: float) -> set[int] | None:
    if not tles:
        return None
    return {p for p, e in elevations(tles, when, lat, lon).items() if e >= mask_deg}
