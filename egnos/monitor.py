"""Monitor de integritate EGNOS: citește mesaje SBAS L1 din fișiere EMS și scrie evenimente `egnos`.

    .venv/bin/python monitor.py --ems sim/normal.ems --out sim/egnos_normal.jsonl --replace

Un eveniment pe fereastră (implicit 60 s din timpul mesajelor), după contract (`contracts/README.md`):
  alert    MT0 („Don't use”) de la un GEO evaluat, sau UDREI 15 („Do Not Use”) pe un satelit GPS relevant
  warning  un satelit relevant „Not Monitored” (UDREI 14, sau lipsă din mască), UDREI vechi/lipsă,
           sub `--min-usable` sateliți utilizabili, sau prea multe mesaje cu CRC greșit
  unknown  niciun mesaj valid, lipsește masca PRN (MT1) sau nu există niciun UDREI pentru sateliții relevanți
  ok       toți sateliții GPS relevanți sunt monitorizați și utilizabili (UDREI 0-13, proaspăt)
Niciodată `ok` fără date.
"""

from __future__ import annotations

import argparse
import bz2
import datetime as dt
import gzip
import json
import os
import sys
from collections import Counter
from pathlib import Path

import sbas
import visibility

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_OUT = ROOT / "data" / "events" / "egnos.jsonl"
SEVERITY = {"ok": 0, "unknown": 1, "warning": 2, "alert": 3}

# Aceleași coordonate ca în dashboard/verdict.py (SITES).
SITES = {"constanta-terminal": (44.155, 28.640), "dobrogea-wind": (44.580, 28.550)}
SIM_MARK = "# truesignal-simulated"


def iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _open(path: str):
    if path == "-":
        return sys.stdin
    if path.endswith(".gz"):
        return gzip.open(path, "rt", errors="replace")
    if path.endswith(".bz2"):
        return bz2.open(path, "rt", errors="replace")
    return open(path, errors="replace")


def read_ems(paths: list[str]) -> tuple[list[dict], dict]:
    """Toate mesajele L1 din fișiere, sortate după timp. meta: linii ignorate, marcaj de simulare."""
    msgs: list[dict] = []
    meta = {"lines_skipped": 0, "simulated": False, "scenario": None}
    for p in paths:
        with _open(p) as f:
            for line in f:
                if line.startswith(SIM_MARK):
                    meta["simulated"] = True
                    for tok in line.split():
                        if tok.startswith("scenario="):
                            meta["scenario"] = tok.split("=", 1)[1]
                    continue
                if not line.strip() or line.startswith("#"):
                    continue
                m = sbas.parse_ems_line(line)
                if m is None:
                    meta["lines_skipped"] += 1
                    continue
                msgs.append(m)
    msgs.sort(key=lambda m: (m["time"], m["prn"]))
    return msgs, meta


class GeoState:
    """Starea pentru un PRN GEO: masca curentă și ultimul UDREI pe fiecare poziție din mască."""

    def __init__(self, prn: int):
        self.prn = prn
        self.masks: dict[int, list[int]] = {}  # IODP -> sloturi
        self.iodp: int | None = None
        self.udrei: dict[int, tuple[int, dt.datetime, int]] = {}  # slot -> (UDREI, timp, MT)
        self.win = Counter()
        self.last_mt0: dt.datetime | None = None

    def mask(self) -> list[int] | None:
        return self.masks.get(self.iodp) if self.iodp is not None else None

    def feed(self, t: dt.datetime, d: dict) -> None:
        self.win["msgs"] += 1
        if not d["crc_ok"]:
            self.win["crc_fail"] += 1
            return
        mt = d["mt"]
        self.win[f"mt{mt}"] += 1
        if mt == 0:
            # MT0: tot ce vine de pe acest PRN se aruncă (ICAO/DO-229). Uităm și UDREI-urile primite.
            self.last_mt0 = t
            self.udrei.clear()
        elif mt == 1:
            if self.iodp is not None and self.iodp != d["iodp"]:
                self.udrei.clear()  # mască nouă: pozițiile nu mai corespund
            self.masks[d["iodp"]] = d["mask_slots"]
            self.iodp = d["iodp"]
        elif 2 <= mt <= 5:
            mask = self.masks.get(d["iodp"])
            if mask is None or d["iodp"] != self.iodp:
                self.win["iodp_mismatch"] += 1
                return
            for k, u in enumerate(d["udrei"]):
                i = d["first_index"] + k
                if i < len(mask):
                    self.udrei[mask[i]] = (u, t, mt)
        elif mt == 6:
            mask = self.mask()  # MT6 nu are IODP: se aplică ultimei măști primite
            if mask is None:
                self.win["mt6_no_mask"] += 1
                return
            for i, u in enumerate(d["udrei"][: len(mask)]):
                self.udrei[mask[i]] = (u, t, mt)


def evaluate(g: GeoState, t: dt.datetime, args, visible: set[int] | None) -> tuple[str, str, str, dict]:
    """Întoarce (status, reason, reason_en, details); reason_en e același motiv, în engleză."""
    w = g.win
    det: dict = {"geo_prn": g.prn, "msgs": w["msgs"], "crc_fail": w["crc_fail"],
                 "mt_counts": {k[2:]: v for k, v in sorted(w.items()) if k.startswith("mt") and k[2:].isdigit()}}
    if w["msgs"] == 0:
        return ("unknown", f"PRN {g.prn}: niciun mesaj în ultimele {args.interval} s",
                f"PRN {g.prn}: no message in the last {args.interval} s", det)
    valid = w["msgs"] - w["crc_fail"]
    if valid == 0:
        return ("unknown", f"PRN {g.prn}: toate cele {w['msgs']} mesaje au CRC greșit",
                f"PRN {g.prn}: all {w['msgs']} messages have a bad CRC", det)
    if w["mt0"]:
        return ("alert", f"PRN {g.prn}: MT0 „Don't use” ({w['mt0']} mesaje), datele EGNOS de pe acest GEO nu se folosesc",
                f"PRN {g.prn}: MT0 \"Don't use\" ({w['mt0']} messages), EGNOS data from this GEO must not be used", det)
    mask = g.mask()
    if mask is None:
        return "unknown", f"PRN {g.prn}: lipsește masca PRN (MT1)", f"PRN {g.prn}: PRN mask (MT1) missing", det
    det["iodp"] = g.iodp
    gps_mask = sorted(s for s in mask if 1 <= s <= 37)  # sloturile 1-37 sunt GPS, slotul = PRN
    det["gps_in_mask"] = len(gps_mask)
    if visible is not None:
        relevant = sorted(visible)
        det["relevance"] = f"GPS vizibili la ≥{args.elev_mask:g}° (CelesTrak + SGP4)"
    else:
        relevant = gps_mask
        det["relevance"] = "toți sateliții GPS din mască (vizibilitate necunoscută)"
    usable, nm, dont, missing = [], [], [], []
    for prn in relevant:
        if prn not in gps_mask:
            nm.append(prn)  # nu e în mască = Not Monitored (ICAO)
            continue
        rec = g.udrei.get(prn)  # slotul GPS = PRN
        if rec is None or (t - rec[1]).total_seconds() > args.udrei_timeout:
            missing.append(prn)
        elif rec[0] == sbas.UDREI_DONT_USE:
            dont.append(prn)
        elif rec[0] == sbas.UDREI_NOT_MONITORED:
            nm.append(prn)
        else:
            usable.append(prn)
    fmt = lambda xs: [f"G{p:02d}" for p in xs]  # noqa: E731
    det.update({"relevant": fmt(relevant), "usable": fmt(usable), "not_monitored": fmt(nm),
                "dont_use": fmt(dont), "udrei_missing": fmt(missing)})
    if not relevant:
        return "unknown", f"PRN {g.prn}: niciun satelit GPS relevant", f"PRN {g.prn}: no relevant GPS satellite", det
    if dont:
        return ("alert", f"PRN {g.prn}: UDREI 15 „Do Not Use” pe {', '.join(fmt(dont))}",
                f"PRN {g.prn}: UDREI 15 \"Do Not Use\" on {', '.join(fmt(dont))}", det)
    if len(missing) == len(relevant):
        return ("unknown", f"PRN {g.prn}: niciun UDREI proaspăt (≤{args.udrei_timeout:g} s) pentru sateliții relevanți",
                f"PRN {g.prn}: no fresh UDREI (≤{args.udrei_timeout:g} s) for the relevant satellites", det)
    problems, problems_en = [], []
    if nm:
        problems.append(f"neMonitorizați: {', '.join(fmt(nm))}")
        problems_en.append(f"Not Monitored: {', '.join(fmt(nm))}")
    if missing:
        problems.append(f"fără UDREI proaspăt: {', '.join(fmt(missing))}")
        problems_en.append(f"no fresh UDREI: {', '.join(fmt(missing))}")
    if len(usable) < args.min_usable:
        problems.append(f"doar {len(usable)} sateliți utilizabili (< {args.min_usable})")
        problems_en.append(f"only {len(usable)} usable satellites (< {args.min_usable})")
    if w["crc_fail"] / w["msgs"] > args.max_crc_fail:
        problems.append(f"{w['crc_fail']}/{w['msgs']} mesaje cu CRC greșit")
        problems_en.append(f"{w['crc_fail']}/{w['msgs']} messages with bad CRC")
    if problems:
        return "warning", f"PRN {g.prn}: " + "; ".join(problems), f"PRN {g.prn}: " + "; ".join(problems_en), det
    return ("ok", f"PRN {g.prn}: {len(usable)} sateliți GPS relevanți, toți monitorizați și utilizabili",
            f"PRN {g.prn}: {len(usable)} relevant GPS satellites, all monitored and usable", det)


def load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(ROOT / ".env", override=False)


def location(args) -> tuple[float | None, float | None, str]:
    if args.lat is not None and args.lon is not None:
        return args.lat, args.lon, "--lat/--lon"
    if args.site:
        la, lo = SITES[args.site]
        return la, lo, f"site {args.site}"
    try:
        la, lo = float(os.environ["DEVICE_LAT"]), float(os.environ["DEVICE_LON"])
        return la, lo, ".env DEVICE_LAT/DEVICE_LON"
    except (KeyError, ValueError):
        return None, None, "necunoscut"


# GEO-uri EGNOS pe platforma de test (pot emite MT0 „nu folosi” în mod normal): excluse din verdict, implicit
TEST_GEOS = {123}


def run(args) -> list[dict]:
    msgs, meta = read_ems(args.ems)
    simulated = args.simulated or meta["simulated"]
    lat, lon, loc_src = location(args)
    tles = visibility.load_tle(args.tle) if lat is not None else None
    geo_filter = {int(x) for x in args.geo.split(",")} if args.geo else None
    geos: dict[int, GeoState] = {}
    events: list[dict] = []
    if not msgs:
        now = dt.datetime.now(dt.timezone.utc)
        ev = {"time": iso(now), "source": "egnos"}
        if args.site:
            ev["site"] = args.site
        ev.update({"status": "unknown", "reason": "niciun mesaj EGNOS L1 în intrare"})
        if lat is not None:
            ev["lat"], ev["lon"] = lat, lon
        ev["details"] = {"input": [Path(p).name for p in args.ems], "lines_skipped": meta["lines_skipped"],
                         "data_source": args.data_source, "reason_en": "no EGNOS L1 message in the input"}
        if simulated:
            ev["details"]["simulated"] = True
        return [ev]

    step = dt.timedelta(seconds=args.interval)
    t0 = msgs[0]["time"]
    win_end = t0 + step
    i = 0

    def emit(at: dt.datetime) -> None:
        vis = visibility.visible_prns(tles, at, lat, lon, args.elev_mask) if tles else None
        per_geo, test_geo = [], []
        for prn in sorted(geos):
            if geo_filter and prn not in geo_filter:
                continue
            res = evaluate(geos[prn], at, args, vis)
            # GEO-ul de test (PRN 123) poate emite MT0 normal: îl raportăm, dar nu intră în verdict (README)
            if prn in TEST_GEOS and not geo_filter and not getattr(args, "include_test_geo", False):
                test_geo.append(res)
            else:
                per_geo.append(res)
        for g in geos.values():
            g.win = Counter()
        if geo_filter:
            for prn in sorted(geo_filter - set(geos)):
                per_geo.append(("unknown", f"PRN {prn}: niciun mesaj", f"PRN {prn}: no message",
                                {"geo_prn": prn, "msgs": 0}))
        if not per_geo:
            return
        status = max((s for s, _, _, _ in per_geo), key=SEVERITY.__getitem__)
        reasons = [r for s, r, _, _ in per_geo if s == status]
        reasons_en = [r for s, _, r, _ in per_geo if s == status]
        details = {"window_s": args.interval, "geos": [d for _, _, _, d in per_geo],
                   "geo_status": {str(d["geo_prn"]): s for s, _, _, d in per_geo},
                   "location_source": loc_src, "input": [Path(p).name for p in args.ems],
                   "data_source": args.data_source}
        if test_geo:
            details["test_geos_excluded"] = {str(d["geo_prn"]): st for st, _, _, d in test_geo}
        if simulated:
            details["simulated"] = True
            if meta["scenario"]:
                details["scenario"] = meta["scenario"]
        ev = {"time": iso(at), "source": "egnos"}
        if args.site:
            ev["site"] = args.site
        ev.update({"status": status, "reason": "; ".join(reasons)})
        if lat is not None:
            ev["lat"], ev["lon"] = lat, lon
        details["reason_en"] = "; ".join(reasons_en)
        ev["details"] = details
        events.append(ev)

    while i < len(msgs):
        m = msgs[i]
        if m["time"] >= win_end:
            emit(win_end)
            win_end += step
            continue
        g = geos.setdefault(m["prn"], GeoState(m["prn"]))
        try:
            g.feed(m["time"], sbas.decode(m["bits"]))
        except sbas.DecodeError:
            g.win["msgs"] += 1
            g.win["crc_fail"] += 1
        i += 1
    emit(min(win_end, msgs[-1]["time"] + dt.timedelta(seconds=1)))  # ultima fereastră poate fi parțială
    return events


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ems", nargs="+", required=True, help="fișiere EMS (.ems, .gz, .bz2) sau - pentru stdin")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--replace", action="store_true", help="rescrie fișierul de ieșire (altfel adaugă)")
    ap.add_argument("--interval", type=int, default=60, help="fereastra de evaluare, secunde")
    ap.add_argument("--geo", default="", help="PRN-urile GEO evaluate, de exemplu 121,136 (implicit: toate, fără "
                    "GEO-ul de test PRN 123, care e doar raportat în details.test_geos_excluded)")
    ap.add_argument("--include-test-geo", action="store_true",
                    help="include în verdict și GEO-ul de test (PRN 123); implicit nu")
    ap.add_argument("--site", choices=sorted(SITES))
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--tle", choices=["auto", "cache", "none"], default="auto",
                    help="vizibilitatea GPS din CelesTrak (auto descarcă dacă cache-ul e mai vechi de o zi)")
    ap.add_argument("--elev-mask", type=float, default=10.0)
    ap.add_argument("--udrei-timeout", type=float, default=12.0, help="secunde; 12 s ca în modul PA")
    ap.add_argument("--min-usable", type=int, default=4)
    ap.add_argument("--max-crc-fail", type=float, default=0.10)
    ap.add_argument("--simulated", action="store_true", help="marchează evenimentele ca simulate")
    ap.add_argument("--data-source", default="EMS file", help="text în details.data_source")
    args = ap.parse_args(argv)
    load_env()
    events = run(args)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w" if args.replace else "a", encoding="utf-8") as f:
        for ev in events:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    c = Counter(ev["status"] for ev in events)
    print(f"{len(events)} evenimente -> {out}: " + ", ".join(f"{k}={v}" for k, v in sorted(c.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
