"""Evenimente `adsb`: interferența GNSS din jurul unui loc, din integritatea raportată de avioane, plus Kp.

    .venv/bin/python monitor.py --site constanta-terminal --once            # date reale (adsb.lol + NOAA)
    .venv/bin/python monitor.py --site constanta-terminal --interval 300    # buclă (minim 180 s: 500 cereri/zi)
    .venv/bin/python monitor.py --site constanta-terminal --sample jammed   # răspuns simulat, fără rețea

Scrie în `data/events/adsb.jsonl` (sau `--out`). Statusurile și pragurile: README.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import adsb

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_OUT = ROOT / "data" / "events" / "adsb.jsonl"
SAMPLES = HERE / "sample"
# adsb.lol fără cheie: 500 de cereri pe zi pe IP. 180 s = 480 pe zi (și pagina Watch folosește același IP).
MIN_INTERVAL_S = 180


def iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def thresholds() -> dict:
    return {"nic_min": adsb.NIC_MIN, "nacp_min": adsb.NACP_MIN, "min_with_integrity": adsb.MIN_WITH_INTEGRITY,
            "min_alert_aircraft": adsb.MIN_ALERT_AIRCRAFT, "min_alert_degraded": adsb.MIN_ALERT_DEGRADED,
            "min_warn_degraded": adsb.MIN_WARN_DEGRADED, "warn_share_adj": adsb.WARN_SHARE,
            "alert_persist_readings": adsb.ALERT_PERSIST_READINGS, "alert_share_adj": adsb.ALERT_SHARE, "kp_storm": adsb.KP_STORM}


def build_event(site: str, now: dt.datetime, aircraft: list[dict] | None, kp: dict | None, radius_nm: float,
                data_source: str, simulated: bool, error: str | None = None, error_en: str | None = None,
                kp_error: str | None = None, history: list[dict] | None = None) -> dict:
    loc = adsb.SITES[site]
    if aircraft is None:
        s = {"status": "unknown", "reason": error, "reason_en": error_en, "n_aircraft": 0, "n_with_integrity": 0,
             "n_degraded": 0, "share_degraded": None, "possible_natural_cause": False, "degraded_positions": []}
    else:
        # GPS pierdut / bun înainte / mereu degradat, din instantaneele citirilor anterioare (README, „Cum numărăm”)
        adsb.mark_history(aircraft, adsb.snapshots_from(history), now)
        s = adsb.summarize(aircraft, kp)
        # probele `--sample` sunt o citire izolată, construită ca episod deja confirmat (demo): fără persistență
        if s["status"] == "alert" and not simulated and not persistent_alert(history, now):
            # prima citire care îndeplinește condiția de alertă: `warning` până la confirmare (README, „Persistență”)
            s["status"] = "warning"
            s["reason"] += f"; condiția de alertă la prima citire, alerta cere {adsb.ALERT_PERSIST_READINGS} la rând"
            s["reason_en"] += f"; alert condition on the first reading, alert needs {adsb.ALERT_PERSIST_READINGS} in a row"
    details = {
        "alert_candidate": bool(s.get("alert_candidate")),
        "n_aircraft": s["n_aircraft"],
        "n_with_integrity": s["n_with_integrity"],
        "n_degraded": s["n_degraded"],
        "share_degraded": s["share_degraded"],
        "radius_nm": radius_nm,
        "kp": kp.get("kp") if kp else None,
        "kp_time": kp.get("time") if kp else None,
        "storm": bool(kp and kp.get("storm")),
        "possible_natural_cause": s["possible_natural_cause"],
        "degraded_positions": s["degraded_positions"],
        "n_excluded": s.get("n_excluded", 0),
        "excluded_positions": s.get("excluded_positions", []),
        "thresholds": thresholds(),
        "data_source": data_source,
        "attribution": [adsb.ATTRIBUTION_ADSB, adsb.ATTRIBUTION_KP],
        "reason_en": s["reason_en"],
    }
    if aircraft is not None:
        # zona, intensitatea, durata (din citirile anterioare ale locului), indiciul bruiaj/falsificare; README.md
        details["characterization"] = adsb.characterize(aircraft, history, kp=kp, now=now,
                                                        center=(loc["lat"], loc["lon"]))
    if s["status"] == "unknown":
        # de ce nu știm: rețeaua/adsb.lol (`fetch_error`) sau prea puține avioane (`few_aircraft`). Niciuna nu e un
        # indiciu de bruiaj; dashboard-ul nu ar trebui să numere un astfel de `unknown` ca degradare
        details["unknown_cause"] = "fetch_error" if aircraft is None else "few_aircraft"
    if s["possible_natural_cause"]:
        details["note"] = "Kp ≥ 5: cauză posibil naturală (furtună geomagnetică); alerta rămâne"
    if kp_error:
        details["kp_error"] = kp_error
    if simulated:
        details["simulated"] = True
    return {"time": iso(now), "source": "adsb", "site": site, "status": s["status"], "reason": s["reason"],
            "lat": loc["lat"], "lon": loc["lon"], "details": details}


def persistent_alert(history: list[dict] | None, now: dt.datetime) -> bool:
    """True dacă ultimele ALERT_PERSIST_READINGS - 1 citiri ale locului (fiecare la cel mult ALERT_PERSIST_MAX_GAP_S
    de următoarea) au îndeplinit condiția de alertă (`details.alert_candidate`; la liniile vechi, status `alert`)."""
    need = adsb.ALERT_PERSIST_READINGS - 1
    if need <= 0:
        return True
    prev = sorted((h for h in history or [] if isinstance(h, dict) and adsb._ptime(h.get("time"))),
                  key=lambda h: adsb._ptime(h["time"]))
    t_next = now
    for h in reversed(prev[-need:] if len(prev) >= need else []):
        t = adsb._ptime(h["time"])
        d = h.get("details") or {}
        cand = d["alert_candidate"] if "alert_candidate" in d else h.get("status") == "alert"
        if not cand or (t_next - t).total_seconds() > adsb.ALERT_PERSIST_MAX_GAP_S:
            return False
        t_next = t
    return len(prev) >= need


def load_sample(name: str) -> dict:
    p = Path(name) if name.endswith(".json") else SAMPLES / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def load_history(out: Path, site: str, now: dt.datetime, radius_nm: float | None = None,
                 max_lines: int = 2000) -> list[dict]:
    """Citirile anterioare ale locului din `out` (adsb.jsonl), din ultimele HISTORY_LOOKBACK_H ore, cele vechi primele.
    Fereastra din care `characterize` scoate durata și tiparul. Fișier lipsă sau linii stricate: ignorate."""
    try:
        lines = out.read_text(encoding="utf-8").splitlines()[-max_lines:]
    except OSError:
        return []
    start = now - dt.timedelta(hours=adsb.HISTORY_LOOKBACK_H)
    hist = []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict) or e.get("source") != "adsb" or e.get("site") != site:
            continue
        r = (e.get("details") or {}).get("radius_nm")
        if radius_nm and r and abs(r - radius_nm) > 0.25 * radius_nm:
            continue  # altă rază: alt cerc de avioane
        t = adsb._ptime(e.get("time"))
        if t is not None and start <= t < now:
            hist.append(e)
    hist.sort(key=lambda e: e["time"])
    return hist


def run_once(site: str, radius_nm: float, sample: str | None = None, now: dt.datetime | None = None,
             gpsjam: bool = False, history: list[dict] | None = None) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    loc = adsb.SITES[site]
    if sample:
        data = load_sample(sample)
        aircraft = adsb.parse_point(data["point"])
        kp = adsb.parse_kp(data["kp"])
        return build_event(site, now, aircraft, kp, radius_nm, f"sample:{sample}", simulated=True, history=history)

    kp, kp_error = None, None
    try:
        kp = adsb.fetch_kp()
    except adsb.FetchError as e:
        kp_error = str(e)
    try:
        aircraft = adsb.fetch_point(loc["lat"], loc["lon"], radius_nm)
    except adsb.FetchError as e:
        ev = build_event(site, now, None, kp, radius_nm, "adsb.lol /v2/point", simulated=False,
                         error=f"adsb.lol indisponibil: {e}", error_en=f"adsb.lol unavailable: {e}",
                         kp_error=kp_error)
        if e.retry_after:
            ev["details"]["retry_after_s"] = e.retry_after
        return ev
    ev = build_event(site, now, aircraft, kp, radius_nm, "adsb.lol /v2/point", simulated=False, kp_error=kp_error,
                     history=history)
    if gpsjam:
        yday = (now - dt.timedelta(days=1)).date()
        ev["details"]["gpsjam"] = adsb.gpsjam_region(yday, loc["lat"], loc["lon"], radius_nm * 1.852)
    return ev


def write(ev: dict, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--site", required=True, choices=sorted(adsb.SITES))
    ap.add_argument("--radius-nm", type=float, default=adsb.DEFAULT_RADIUS_NM,
                    help=f"raza în mile marine (implicit {adsb.DEFAULT_RADIUS_NM}, maxim 250); README, „Raza”")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--once", action="store_true", help="o singură citire (implicit)")
    g.add_argument("--interval", type=float, help=f"secunde între citiri (minim {MIN_INTERVAL_S} pe date reale)")
    ap.add_argument("--sample", help="`normal`, `jammed` sau calea unui fișier de probă (fără rețea)")
    ap.add_argument("--gpsjam", action="store_true", help="adaugă în details rezumatul GPSJam de ieri (cere h3)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args(argv)

    interval = a.interval
    if interval is not None and not a.sample and interval < MIN_INTERVAL_S:
        print(f"--interval {interval:g} s depășește 500 de cereri/zi la adsb.lol; folosesc {MIN_INTERVAL_S} s",
              file=sys.stderr)
        interval = MIN_INTERVAL_S

    last_gpsjam_day = None
    while True:
        today = dt.datetime.now(dt.timezone.utc).date()
        want_gj = a.gpsjam and last_gpsjam_day != today  # o dată pe zi, nu la fiecare citire
        now = dt.datetime.now(dt.timezone.utc)
        hist = load_history(a.out, a.site, now, a.radius_nm)  # fereastra: citirile anterioare din același fișier
        ev = run_once(a.site, a.radius_nm, a.sample, now=now, gpsjam=want_gj, history=hist)
        if want_gj:
            last_gpsjam_day = today
        write(ev, a.out)
        d = ev["details"]
        print(f"{ev['time']} {ev['site']} {ev['status']}: {ev['reason']} "
              f"[avioane {d['n_aircraft']}, cu integritate {d['n_with_integrity']}, degradate {d['n_degraded']}, "
              f"Kp {d['kp']}]")
        if ev["status"] in ("warning", "alert") and d.get("characterization"):
            print("  caracterizare: " + adsb.describe(d["characterization"], "ro")["brief"]
                  + " (tipul de bruiaj nu se vede din ADS-B)")
        if interval is None:
            return 0
        time.sleep(max(interval, d.get("retry_after_s") or 0))


if __name__ == "__main__":
    sys.exit(main())
