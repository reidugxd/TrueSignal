"""Piese comune pentru povestile use case-urilor (drill/run_stories.sh): ceasul, scrierea, decodorul REAL.

Ceasul: evenimentele sunt in UTC (contractul). Orele povestii (03:00 la Mihai, 22:40-23:55 la Ana) sunt ORA ROMANIEI
(Europe/Bucharest, EET iarna, EEST vara), cum le arata dashboard-ul: T0 implicit se alege in ora Romaniei.

Mesajele cutiei se construiesc cu formatul real (bridge/ts_payload.py, v1, 23 de octeti, semnat HMAC) si trec
prin decodorul real (bridge/decoder.py), cu o cheie doar pentru exercitiu (KINEIS_HMAC_KEY din mediu, pusa de
run_stories.sh). bridge/ e al lui reidu: aici doar il importam, nu il schimbam.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "bridge"))
import decoder as kdecoder  # noqa: E402
import ts_payload  # noqa: E402


def parse_t(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


TZ = ZoneInfo("Europe/Bucharest")
TZ_LABEL = {"ro": "ora României", "en": "Bucharest time"}


def _dt(t) -> datetime:
    return parse_t(t) if isinstance(t, str) else t


def local(t, fmt: str = "%H:%M") -> str:
    """Ora Romaniei, pentru afisare (t: datetime sau ISO UTC cu Z)."""
    return _dt(t).astimezone(TZ).strftime(fmt)


def both(t, lang: str, fmt: str = "%H:%M") -> str:
    """„23:40 ora României (21:40 UTC)”: in motivele evenimentelor, care ajung si in exporturi."""
    return f"{local(t, fmt)} {TZ_LABEL[lang]} ({_dt(t).astimezone(timezone.utc).strftime(fmt)} UTC)"


def local_t0(days_ago: int, hour: int) -> datetime:
    """T0 implicit: acum `days_ago` zile, la ora `hour` in Romania (nu in UTC), intors in UTC."""
    d = (datetime.now(TZ) - timedelta(days=days_ago)).replace(hour=hour, minute=0, second=0, microsecond=0)
    return datetime(d.year, d.month, d.day, hour, tzinfo=TZ).astimezone(timezone.utc)


def at(t0: datetime, minutes: float) -> datetime:
    return t0 + timedelta(minutes=minutes)


def write_jsonl(path: Path, events: list[dict], mode: str = "a") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode, encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip().startswith("{")]


def story_key() -> bytes:
    """Cheia exercitiului, din mediu (run_stories.sh o genereaza la fiecare rulare). Nu se afiseaza, nu se scrie."""
    if not os.environ.get("KINEIS_HMAC_KEY"):
        sys.exit("EROARE: lipseste KINEIS_HMAC_KEY din mediu (porneste prin drill/run_stories.sh)")
    return kdecoder.get_key()


def new_decoder(key: bytes, out: Path, site: str, lat: float, lon: float) -> kdecoder.Decoder:
    """Decodorul real, cu o stare noua in out/.work (cheia e noua la fiecare rulare, deci contorul porneste de la 0)."""
    state = out / ".work" / f"bridge-state-{site}.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.unlink(missing_ok=True)
    dec = kdecoder.Decoder(key, state, out / "kineis.jsonl", site=site, clock=lambda: 0.0)
    dec.lat, dec.lon = lat, lon
    return dec


def decode(dec: kdecoder.Decoder, raw: bytes, t: datetime, lat: float | None = None,
           lon: float | None = None) -> dict | None:
    """Un mesaj prin decodorul real; pozitia (nesemnata in v1) e cea raportata de cutie la acel moment."""
    if lat is not None:
        dec.lat, dec.lon = lat, lon
    # ceasul decodorului: ora mesajului, ca fereastra de duplicate si cea de sondare sa mearga pe ceasul povestii
    dec.clock = lambda: t.timestamp()
    with contextlib.redirect_stdout(io.StringIO()):
        return dec.handle(raw.hex().upper(), iso(t), simulated=True)


def build(key: bytes, counter: int, **kw) -> bytes:
    base = dict(temperature_c=8.0, humidity=70, pressure_mbar=1015, light=3, sound=40, potentiometer=0, osnma=1)
    base.update(kw)
    return ts_payload.build(key, counter=counter, **base)


def write_story(out: Path, case: str, t0: datetime, steps: list[tuple[str, datetime]], extra: dict) -> None:
    (out / "story.json").write_text(json.dumps({
        "case": case, "t0": iso(t0), "simulated": True,
        "steps": [{"id": sid, "at": iso(t)} for sid, t in steps], **extra,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
