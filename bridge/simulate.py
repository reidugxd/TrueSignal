"""Generează mesaje Kineis simulate, semnate cu cheia reală, pentru teste și demo.

Scrie pe stdout câte o linie JSON {"raw", "time", "simulated": true}, bună pentru `decoder.py stdin`.
Folosește o stare separată (--state data/bridge-state-sim.json), ca simulările să nu atingă contorul plăcii reale.

  python bridge/simulate.py demo | python bridge/decoder.py stdin --state data/bridge-state-sim.json
  python bridge/simulate.py day --start 2026-11-28T06:00:00Z --hours 12 --step 15   # o zi normală (pentru CAMS)
  python bridge/simulate.py day --covered 11:00-13:00                               # senzor acoperit ziua

Scenariul `demo`: 3 mesaje bune, unul modificat, unul repetat, apoi unul bun.
Lumina din `day` e o formă simplă de zi (sinus), nu un model fizic.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decoder  # noqa: E402
import ts_payload  # noqa: E402


def iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def line(raw: bytes, t: datetime) -> str:
    return json.dumps({"raw": raw.hex().upper(), "time": iso(t), "simulated": True})


def reading(key: bytes, counter: int, light: int) -> bytes:
    return ts_payload.build(key, temperature_c=8.5, humidity=72, pressure_mbar=1012,
                            light=light, sound=40, potentiometer=128, counter=counter)


def demo(key: bytes, start: datetime, counter: int) -> list[str]:
    out = []
    t = start
    msgs = []
    for _ in range(3):
        msgs.append((reading(key, counter, 180), t))
        counter += 1
        t += timedelta(minutes=10)
    good = msgs[0][0]  # un mesaj mai vechi, capturat de atacator
    tampered = bytearray(reading(key, counter, 180))
    tampered[6] = 20  # atacatorul schimbă lumina, dar nu știe cheia
    msgs.append((bytes(tampered), t))
    t += timedelta(minutes=10)
    msgs.append((good, t))  # mesajul vechi, retrimis
    t += timedelta(minutes=10)
    msgs.append((reading(key, counter + 1, 175), t))
    for raw, when in msgs:
        out.append(line(raw, when))
    return out


def day_light(t: datetime, sunrise: float = 7.3, sunset: float = 16.7) -> int:
    hour = t.hour + t.minute / 60
    if hour <= sunrise or hour >= sunset:
        return 3
    return int(3 + 220 * math.sin(math.pi * (hour - sunrise) / (sunset - sunrise)))


def day(key: bytes, start: datetime, hours: float, step: int, counter: int,
        covered: tuple[float, float] | None) -> list[str]:
    out = []
    t = start
    end = start + timedelta(hours=hours)
    while t <= end:
        light = day_light(t)
        hour = t.hour + t.minute / 60
        if covered and covered[0] <= hour < covered[1]:
            light = 2
        out.append(line(reading(key, counter, light), t))
        counter += 1
        t += timedelta(minutes=step)
    return out


def next_counter(state_path: Path, key: bytes) -> int:
    """Continuă după ultimul contor acceptat de decodor pentru simulări, ca rulările să nu se repete."""
    try:
        state = json.loads(state_path.read_text())
        if state.get("key_id") == decoder.key_id(key):
            return int(state["last_counter"]) + 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return 1


def parse_time(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def parse_range(text: str) -> tuple[float, float]:
    a, b = text.split("-")
    to_h = lambda s: int(s.split(":")[0]) + int(s.split(":")[1]) / 60  # noqa: E731
    return to_h(a), to_h(b)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenario", choices=["demo", "day"])
    parser.add_argument("--start", type=parse_time, default=None, help="UTC, de exemplu 2026-11-28T06:00:00Z")
    parser.add_argument("--hours", type=float, default=12)
    parser.add_argument("--step", type=int, default=15, help="minute între mesaje")
    parser.add_argument("--counter", type=int, default=None,
                        help="primul contor (implicit: după ultimul acceptat din --state)")
    parser.add_argument("--state", type=Path, default=decoder.ROOT / "data" / "bridge-state-sim.json",
                        help="starea decodorului pentru simulări, din care continuă contorul")
    parser.add_argument("--covered", type=parse_range, default=None, help="interval UTC HH:MM-HH:MM cu senzorul acoperit")
    args = parser.parse_args()

    decoder.load_env()
    key = decoder.get_key()
    if args.counter is None:
        args.counter = next_counter(args.state, key)
    if args.scenario == "demo":
        start = args.start or datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=1)
        lines = demo(key, start, args.counter)
    else:
        start = args.start or datetime.now(timezone.utc).replace(hour=6, minute=0, second=0, microsecond=0)
        lines = day(key, start, args.hours, args.step, args.counter, args.covered)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
