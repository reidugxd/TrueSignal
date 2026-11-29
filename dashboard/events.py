"""Citirea si validarea evenimentelor din contract (`contracts/README.md`, contracts/README.md)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

SOURCES = ["galileo", "copernicus", "kineis", "cams", "egnos", "maritime", "adsb", "scada", "cargo"]
# `scada` (legatura de monitorizare a parcului) si `cargo` (verificarea marfii) sunt propuse lui reidu pentru contract
# (docs/use-cases.md); pana atunci le scriu doar povestile simulate din drill/run_stories.sh.
# Locurile monitorizate (contracts/README.md, „Locuri”). Un eveniment fara `site` e global.
SITES = ["constanta-terminal", "dobrogea-wind", "cargo-1"]
# Locurile mobile (un container) au lat/lon pe fiecare eveniment si apar doar cand au evenimente (propus lui reidu).
MOBILE_SITES = {"cargo-1"}
STATUSES = ["ok", "warning", "alert", "unknown"]
# Ordinea de gravitate, pentru starea generala: alert > warning > unknown > ok.
SEVERITY = {"ok": 0, "unknown": 1, "warning": 2, "alert": 3}

# Toleranta pentru ceasuri usor decalate; peste ea, un `time` din viitor e respins (C2).
MAX_FUTURE = timedelta(minutes=5)

COLUMNS = ["time", "source", "site", "status", "reason", "lat", "lon", "simulated", "details", "file", "line"]


@dataclass
class LoadResult:
    events: pd.DataFrame
    rejected: list[dict] = field(default_factory=list)
    files: list[str] = field(default_factory=list)


def iso_utc(t) -> str | None:
    """Ora ca ISO UTC, „2026-11-27T01:15:00Z”; None ramane None. O ora fara fus e considerata UTC."""
    if t is None or (not isinstance(t, str) and pd.isna(t)):
        return None
    ts = pd.Timestamp(t)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def known_by(df: pd.DataFrame, now) -> pd.DataFrame:
    """Fara dovezile publicate dupa `now` (`details.available_at`, de exemplu o trecere Sentinel-1 pe care GFW o
    publica dupa 3-5 zile): pana atunci nu intra in verdict si nici in corelare (`contracts/README.md`)."""
    if df.empty:
        return df
    iso = iso_utc(now)
    avail = df["details"].map(lambda d: str((d or {}).get("available_at") or "") if isinstance(d, dict) else "")
    keep = (avail == "") | (avail <= iso)
    return df if bool(keep.all()) else df[keep]


def _parse_time(value) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:  # contractul cere UTC; o ora fara fus o consideram UTC
        t = t.replace(tzinfo=timezone.utc)
    return t.astimezone(timezone.utc)


def _coord(value, limit: float) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    v = float(value)
    return v if -limit <= v <= limit else None


def parse_line(raw: str, now: datetime | None = None) -> tuple[dict | None, str | None]:
    """Intoarce (eveniment, None) sau (None, motivul respingerii).

    Cu `now`, un eveniment cu `time` mai tarziu de now + MAX_FUTURE e respins: altfel ar ramane
    mereu „ultimul” si n-ar deveni niciodata vechi, ascunzand alertele care vin dupa el.
    """
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as e:
        return None, f"invalid JSON: {e.msg}"
    if not isinstance(obj, dict):
        return None, "line is not a JSON object"
    source = obj.get("source")
    if source not in SOURCES:
        return None, f"unknown source: {source!r}"
    status = obj.get("status")
    if status not in STATUSES:
        return None, f"unknown status: {status!r}"
    t = _parse_time(obj.get("time"))
    if t is None:
        return None, f"invalid time: {obj.get('time')!r}"
    if now is not None and t > now + MAX_FUTURE:
        return None, f"time in the future: {obj.get('time')!r} (now {now:%Y-%m-%dT%H:%M:%SZ})"
    site = obj.get("site")
    if site is not None and site not in SITES:
        # nu o tratam ca globala: alerta unui loc necunoscut nu trebuie sa se intinda peste toate locurile
        return None, f"unknown site: {site!r}"
    details = obj.get("details")
    if not isinstance(details, dict):
        details = {}
    lat, lon = _coord(obj.get("lat"), 90), _coord(obj.get("lon"), 180)
    if lat is None or lon is None:
        lat = lon = None
    reason = obj.get("reason")
    return {
        "time": t,
        "source": source,
        "site": site,
        "status": status,
        "reason": reason if isinstance(reason, str) else "",
        "lat": lat,
        "lon": lon,
        "simulated": details.get("simulated") is True,
        "details": details,
    }, None


def load_events(directory: Path, now: datetime | None = None) -> LoadResult:
    """Citeste *.jsonl din `directory`. Cu `now`, respinge evenimentele din viitor (vezi parse_line)."""
    rows: list[dict] = []
    rejected: list[dict] = []
    files = sorted(directory.glob("*.jsonl")) if directory.is_dir() else []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            rejected.append({"file": path.name, "line": 0, "reason": f"cannot read file: {e}"})
            continue
        for n, raw in enumerate(text.splitlines(), start=1):
            if not raw.strip():
                continue
            ev, why = parse_line(raw, now)
            if ev is None:
                rejected.append({"file": path.name, "line": n, "reason": why, "text": raw[:200]})
            else:
                ev["file"], ev["line"] = path.name, n
                rows.append(ev)
    df = pd.DataFrame(rows, columns=COLUMNS)
    if not df.empty:
        df["time"] = pd.to_datetime(df["time"], utc=True)
        df = df.sort_values("time", kind="stable").reset_index(drop=True)
    return LoadResult(df, rejected, [p.name for p in files])
