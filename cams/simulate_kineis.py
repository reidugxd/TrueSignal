"""Generator de evenimente `kineis` simulate (până vin date reale de la FW).

Scenarii:
  normal   - senzorul vede cerul: întuneric noaptea, lumină ziua, cu nori variabili.
  covered  - la fel, dar senzorul e acoperit ziua într-o fereastră (implicit 09:00-12:00 UTC).

Valoarea `light` imită citirea brută 0-255 a senzorului Grove (nu e în W/m²).
Fiecare linie are "details":{"simulated":true}.

Exemple:
  python simulate_kineis.py --scenario normal  --out sim/kineis_normal.jsonl
  python simulate_kineis.py --scenario covered --out sim/kineis_covered.jsonl
  python simulate_kineis.py --scenario normal  --install   # în data/events/kineis.jsonl, doar dacă nu are date reale
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pvlib

ROOT = Path(__file__).resolve().parent.parent
EVENTS_KINEIS = ROOT / "data" / "events" / "kineis.jsonl"

BUCHAREST = (44.43, 26.10)  # implicit DOAR pentru date simulate, când lipsesc DEVICE_LAT/DEVICE_LON


def device_location() -> tuple[tuple[float, float], str]:
    """Locul senzorului din .env-ul din rădăcină (DEVICE_LAT, DEVICE_LON, comune cu FW)."""
    import os

    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
    try:
        return (float(os.environ["DEVICE_LAT"]), float(os.environ["DEVICE_LON"])), "env DEVICE_LAT/DEVICE_LON"
    except (KeyError, ValueError):
        return BUCHAREST, "implicit București (lipsesc DEVICE_LAT/DEVICE_LON în .env)"


def has_real_events(path: Path) -> bool:
    """True dacă fișierul conține măcar o linie care nu e marcată simulată."""
    if not path.exists():
        return False
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            return True  # nu știm ce e: tratăm ca real, nu suprascriem
        if not (ev.get("details") or {}).get("simulated"):
            return True
    return False


def light_from_ghi(ghi: float, ghi_ref_max: float, rng: random.Random) -> int:
    """Model grosier de fotorezistor: răspuns sub-liniar, zgomot, saturare la 255."""
    if ghi <= 1:
        return rng.randint(0, 4)  # noapte: câteva unități de zgomot
    x = min(1.0, ghi / max(ghi_ref_max, 1.0))
    val = 6 + 244 * x**0.6 + rng.gauss(0, 4)
    return int(max(0, min(255, round(val))))


def generate(scenario: str, day: date, lat: float, lon: float, step_min: int,
             cover_start: int, cover_end: int, seed: int, counter0: int,
             location_source: str = "") -> list[dict]:
    rng = random.Random(seed)
    start = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    times = pd.date_range(start, start + timedelta(days=1), freq=f"{step_min}min", inclusive="left")
    loc = pvlib.location.Location(lat, lon, tz="UTC")
    cs = loc.get_clearsky(times, model="haurwitz")  # doar pentru a construi datele simulate
    ghi_max = float(cs["ghi"].max())

    # nori: factor de transmisie care variază lent între ~0.55 și 1.0
    cloud = 0.85
    events = []
    for i, t in enumerate(times):
        cloud = min(1.0, max(0.55, cloud + rng.gauss(0, 0.05)))
        ghi = float(cs["ghi"].iloc[i]) * cloud
        light = light_from_ghi(ghi, ghi_max, rng)
        covered = scenario == "covered" and cover_start <= t.hour < cover_end
        if covered:
            light = rng.randint(0, 6)
        events.append({
            "time": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "kineis",
            "status": "ok",
            "reason": "mesaj simulat (nu vine de la FW)",
            "lat": lat,
            "lon": lon,
            "details": {
                "light": light,
                "counter": counter0 + i,
                "simulated": True,
                "scenario": scenario,
                "location_source": location_source,
                **({"covered": True} if covered else {}),
            },
        })
    return events


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scenario", choices=["normal", "covered"], required=True)
    p.add_argument("--date", default=None, help="ziua UTC, YYYY-MM-DD (implicit: azi UTC)")
    p.add_argument("--lat", type=float, default=None, help="implicit DEVICE_LAT din .env, altfel București")
    p.add_argument("--lon", type=float, default=None, help="implicit DEVICE_LON din .env, altfel București")
    p.add_argument("--step", type=int, default=15, help="minute între mesaje (implicit 15)")
    p.add_argument("--cover-start", type=int, default=9, help="ora UTC de început a acoperirii")
    p.add_argument("--cover-end", type=int, default=12, help="ora UTC de sfârșit a acoperirii")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--counter0", type=int, default=1000)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--out", type=Path, help="fișier de ieșire (suprascris)")
    g.add_argument("--install", action="store_true",
                   help="scrie în data/events/kineis.jsonl (refuză dacă există date reale acolo)")
    a = p.parse_args()

    day = date.fromisoformat(a.date) if a.date else datetime.now(timezone.utc).date()
    if a.lat is not None and a.lon is not None:
        (lat, lon), loc_src = (a.lat, a.lon), "argumente --lat/--lon"
    else:
        (lat, lon), loc_src = device_location()
    events = generate(a.scenario, day, lat, lon, a.step, a.cover_start, a.cover_end, a.seed, a.counter0, loc_src)

    if a.install:
        if has_real_events(EVENTS_KINEIS):
            print(f"REFUZ: {EVENTS_KINEIS} conține date reale, nu scriu simulate peste ele.", file=sys.stderr)
            return 2
        out = EVENTS_KINEIS
    else:
        out = a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events))
    print(f"{len(events)} evenimente kineis simulate ({a.scenario}, {day}, {lat}, {lon}: {loc_src}) -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
