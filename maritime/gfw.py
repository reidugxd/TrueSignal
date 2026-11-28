"""Nave fără AIS în rada Constanța: detecțiile radar Sentinel-1 (Copernicus) potrivite cu AIS de Global Fishing Watch.

    .venv/bin/python gfw.py --days 14                 # date reale, cere GFW_API_TOKEN în mediu sau în .env
    .venv/bin/python gfw.py --sample normal --replace  # răspuns simulat: toate navele au AIS -> ok
    .venv/bin/python gfw.py --sample dark --replace    # răspuns simulat: nave fără AIS -> warning

Sursa: GFW API v3, endpointul 4Wings report, datasetul `public-global-sar-presence:latest`
(nave detectate pe imaginile Sentinel-1 și potrivite cu AIS; metoda din Paolo et al., Nature, 2024).
Se fac două cereri pe același poligon și interval: `matched='true'` (detecții potrivite cu AIS) și
`matched='false'` (detecții fără AIS). Rândurile vin pe celule de grilă (0,01°) și pe ore.
Un eveniment `maritime` pe fiecare trecere Sentinel-1 peste zonă (orele vecine se unesc într-o trecere):
  ok       toate navele detectate la trecere au AIS
  warning  cel puțin o navă detectată fără AIS (nu e automat un atac: vezi README)
  unknown  lipsește tokenul, cererea a eșuat, răspunsul nu se poate citi sau nu există nicio detecție
Niciodată `ok` fără date. Tokenul nu se afișează și nu intră în evenimente.
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_OUT = ROOT / "data" / "events" / "maritime.jsonl"
SAMPLES = HERE / "sample"

API = "https://gateway.api.globalfishingwatch.org/v3/4wings/report"
LAST_REPORT = "https://gateway.api.globalfishingwatch.org/v3/4wings/last-report"
DATASET = "public-global-sar-presence:latest"
SITE = "constanta-terminal"
ATTRIBUTION = "Powered by Global Fishing Watch. https://globalfishingwatch.org"

# Zona: portul Constanța (Nord și Sud-Agigea, cu digurile exterioare) și rada din fața lui, unde navele
# stau la ancoră până primesc dană. Dreptunghi aproximativ, 28,63–29,00° E și 44,00–44,22° N
# (≈ 30 × 24 km): la vest atinge țărmul (de la Mamaia până la Eforie), la est merge ≈ 25 km în larg, ca
# să prindă zonele de ancoraj. Coordonatele zonelor de ancoraj nu sunt verificate pe harta nautică.
# GFW nu clasifică obiectele la mai puțin de 1 km de țărm, deci bazinele portului contează puțin:
# ce vedem e în principal rada. Ordinea GeoJSON: [lon, lat], inel închis, sens trigonometric.
AREA_NAME = "constanta-port-rada-v1"
AREA_RING = [[28.63, 44.00], [29.00, 44.00], [29.00, 44.22], [28.63, 44.22], [28.63, 44.00]]
AREA_CENTER = (44.11, 28.815)  # lat, lon: centrul dreptunghiului, pus în `lat`/`lon` la eveniment
GEOJSON = {
    "type": "FeatureCollection",
    "features": [{"type": "Feature", "properties": {"name": AREA_NAME},
                  "geometry": {"type": "Polygon", "coordinates": [AREA_RING]}}],
}

# Pe 27.11.2026, `group-by=VESSEL_ID` (și `MMSI`) pe SAR dădea 404 „temporarily unavailable because of
# infrastructure constraints”. `FLAG` merge: pe fiecare celulă și oră avem pavilionul și `vesselIDs`, nu identitatea.
GROUP_BY = "FLAG"
# Pragul de avertizare (README, „Pragul”): într-o radă sunt mereu câteva detecții SAR fără AIS potrivit (nave de stat,
# remorchere, potriviri ratate). Pe 7 treceri reale (nov. 2026), 5 aveau 1–3 nave fără AIS din 5–31. `warning` cere
# cel puțin MIN_DARK_WARN nave fără AIS ȘI cel puțin MIN_DARK_SHARE din detecții; sub prag: `ok`, cu nota în motiv.
MIN_DARK_WARN = 2
MIN_DARK_SHARE = 0.10
# Un `unknown` din eroare (rețea, API, fără token, nicio trecere) nu se scrie dacă fișierul are deja o trecere mai
# nouă de atât: altfel `unknown` cu time=now ar ascunde trecerile bune (limita de vechime din dashboard e 7 zile).
KEEP_PASS_DAYS = 7

DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2})(?::(\d{2}))?)?")


def iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_token() -> str | None:
    """GFW_API_TOKEN din mediu sau din .env din rădăcină. Nu-l afișa."""
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env", override=False)
    except ImportError:
        pass
    tok = os.environ.get("GFW_API_TOKEN", "").strip()
    return tok or None


class ApiError(Exception):
    """Eroare de la API, cu un text scurt fără token."""


def _decode_body(resp) -> dict:
    """Răspunsul JSON, direct sau dintr-un zip (documentația spune că rapoartele pot veni arhivate)."""
    data = resp.content
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".json")]
            if not names:
                raise ApiError(f"arhiva nu conține JSON: {z.namelist()}")
            return json.loads(z.read(names[0]))
    return json.loads(data)


def fetch(token: str, start: dt.date, end: dt.date, matched: bool, session=None, timeout: float = 120) -> dict:
    """O cerere 4Wings report pe poligonul zonei, filtrată după `matched`. Întoarce JSON-ul brut."""
    import requests

    s = session or requests.Session()
    params = {
        "datasets[0]": DATASET,
        "filters[0]": f"matched='{'true' if matched else 'false'}'",
        "format": "JSON",
        "temporal-resolution": "HOURLY",
        "spatial-resolution": "HIGH",
        "spatial-aggregation": "false",
        "group-by": GROUP_BY,
        "date-range": f"{start.isoformat()},{end.isoformat()}",
    }
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    # Schema din documentație spune `geojson` obiect, exemplul îl dă ca text JSON: încercăm obiectul, apoi textul.
    bodies = [{"geojson": GEOJSON}, {"geojson": json.dumps(GEOJSON)}]
    last = ""
    for body in bodies:
        for attempt in range(4):
            try:
                r = s.post(API, params=params, json=body, headers=headers, timeout=timeout)
            except requests.RequestException as e:
                raise ApiError(f"rețea: {type(e).__name__}") from None
            if r.status_code == 200:
                try:
                    return _decode_body(r)
                except (ValueError, zipfile.BadZipFile) as e:
                    raise ApiError(f"răspuns ilizibil: {e}") from None
            if r.status_code == 429 and attempt < 3:  # un singur raport odată pe utilizator
                time.sleep(15 * (attempt + 1))
                continue
            if r.status_code == 524:  # raportul a durat > 100 s; rezultatul se ia cu last-report
                try:
                    r2 = s.get(LAST_REPORT, headers=headers, timeout=timeout)
                    if r2.status_code == 200:
                        return _decode_body(r2)
                except requests.RequestException as e:
                    raise ApiError(f"HTTP 524, apoi last-report: rețea: {type(e).__name__}") from None
                except (ValueError, zipfile.BadZipFile) as e:
                    raise ApiError(f"HTTP 524, apoi last-report ilizibil: {e}") from None
                raise ApiError(f"HTTP 524, apoi last-report HTTP {r2.status_code}: {_short(r2)}")
            last = f"HTTP {r.status_code}: {_short(r)}"
            break
        if not last.startswith("HTTP 422"):
            break
    raise ApiError(last)


def _short(r) -> str:
    try:
        j = r.json()
        msg = j.get("message") or j.get("detail") or j.get("error") or j
    except ValueError:
        msg = r.text
    return str(msg)[:200]


def rows(resp: dict) -> list[dict]:
    """Rândurile dintr-un răspuns 4Wings.

    Forma documentată: {"entries": [{"<dataset>:v3.0": [rânduri...]}], ...}. Acceptăm și rânduri direct în
    `entries` (exemplul din pagina report), ca să nu depindem de o singură formă neverificată live.
    """
    if not isinstance(resp, dict) or not isinstance(resp.get("entries"), list):
        raise ValueError("lipsește `entries`")
    out: list[dict] = []
    for e in resp["entries"]:
        if not isinstance(e, dict):
            continue
        if "date" in e or "detections" in e:
            out.append(e)
            continue
        for v in e.values():
            if isinstance(v, list):
                out.extend(x for x in v if isinstance(x, dict))
    return out


def row_time(row: dict) -> tuple[dt.datetime, str] | None:
    """Ora rândului (ora UTC a trecerii, rotunjită la oră) și rezoluția ei."""
    m = DATE_RE.match(str(row.get("date", "")))
    if not m:
        return None
    y, mo, d, h, mi = m.groups()
    t = dt.datetime(int(y), int(mo), int(d), int(h or 0), int(mi or 0), tzinfo=dt.timezone.utc)
    return t, ("hour" if h is not None else "day")


def _num(v) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def group_passes(matched_rows: list[dict], unmatched_rows: list[dict]) -> tuple[list[dict], int]:
    """Grupează rândurile pe treceri. Ore consecutive (≤ 1 h distanță) sunt aceeași trecere.

    Întoarce (treceri, rânduri ignorate). Fiecare trecere: start, resolution, matched[], unmatched[].
    """
    tagged = []
    skipped = 0
    for kind, rs in (("matched", matched_rows), ("unmatched", unmatched_rows)):
        for r in rs:
            rt = row_time(r)
            n = _num(r.get("detections"))
            if rt is None or n is None or n <= 0:
                skipped += 1
                continue
            # Dacă rândul spune explicit `matched`, îl credem pe el, nu filtrul.
            k = kind
            if isinstance(r.get("matched"), bool):
                k = "matched" if r["matched"] else "unmatched"
            tagged.append((rt[0], rt[1], k, r))
    tagged.sort(key=lambda x: x[0])
    passes: list[dict] = []
    for t, res, k, r in tagged:
        if passes and t - passes[-1]["last"] <= dt.timedelta(hours=1) and res == passes[-1]["resolution"]:
            p = passes[-1]
            p["last"] = t
        else:
            p = {"start": t, "last": t, "resolution": res, "matched": [], "unmatched": []}
            passes.append(p)
        p[k].append(r)
    return passes, skipped


def _cell(r: dict) -> dict:
    keep = {}
    for src, dst in (("lat", "lat"), ("lon", "lon"), ("detections", "detections"), ("flag", "flag"),
                     ("vesselIDs", "vessels"), ("vesselId", "vessel_id"), ("vessel_id", "vessel_id"),
                     ("mmsi", "mmsi"), ("shipName", "ship_name")):
        if r.get(src) not in (None, ""):
            keep[dst] = r[src]
    return keep


def base_event(t: dt.datetime, status: str, reason: str, reason_en: str, details: dict) -> dict:
    return {"time": iso(t), "source": "maritime", "site": SITE, "status": status, "reason": reason,
            "lat": AREA_CENTER[0], "lon": AREA_CENTER[1], "details": {**details, "reason_en": reason_en}}


def common_details(start: dt.date, end: dt.date, data_source: str, simulated: bool, now: dt.datetime) -> dict:
    d = {"method": "gfw", "dataset": DATASET, "group_by": GROUP_BY, "area": AREA_NAME, "area_polygon": AREA_RING,
         "interval": [start.isoformat(), end.isoformat()], "data_source": data_source,
         "fetched_at": iso(now), "attribution": ATTRIBUTION}
    if simulated:
        d["simulated"] = True
    return d


def build_events(matched_rows: list[dict], unmatched_rows: list[dict], start: dt.date, end: dt.date,
                 data_source: str, simulated: bool, now: dt.datetime) -> list[dict]:
    passes, skipped = group_passes(matched_rows, unmatched_rows)
    common = common_details(start, end, data_source, simulated, now)
    if skipped:
        common["rows_skipped"] = skipped
    if not passes:
        return [base_event(now, "unknown",
                           f"nicio detecție SAR în zonă între {start} și {end}: nu se știe dacă Sentinel-1 a trecut "
                           "sau dacă rada era goală (datele GFW întârzie ≈ 5 zile)",
                           f"no SAR detection in the area between {start} and {end}: unknown whether Sentinel-1 "
                           "passed or the anchorage was empty (GFW data lags ≈ 5 days)",
                           {**common, "detections": 0, "with_ais": 0, "without_ais": 0})]
    events = []
    for p in passes:
        with_ais = int(sum(_num(r["detections"]) for r in p["matched"]))
        without = int(sum(_num(r["detections"]) for r in p["unmatched"]))
        positions = [{"lat": _num(r.get("lat")), "lon": _num(r.get("lon")), "detections": int(_num(r["detections"]))}
                     for r in p["unmatched"]]
        details = {**common, "detections": with_ais + without, "with_ais": with_ais, "without_ais": without,
                   "pass_time": iso(p["start"]), "pass_time_resolution": p["resolution"],
                   "without_ais_positions": positions,
                   "with_ais_cells": [_cell(r) for r in p["matched"]][:50]}
        when = p["start"].strftime("%Y-%m-%d, ora %H UTC") if p["resolution"] == "hour" else p["start"].strftime("%Y-%m-%d")
        when_en = p["start"].strftime("%Y-%m-%d %H UTC") if p["resolution"] == "hour" else p["start"].strftime("%Y-%m-%d")
        total = with_ais + without
        if without and (without < MIN_DARK_WARN or without / total < MIN_DARK_SHARE):
            details["below_warning_threshold"] = True
            reason = (f"trecere Sentinel-1 {when}: {without} din {total} nave detectate fără AIS, sub pragul de "
                      f"avertizare (minim {MIN_DARK_WARN} nave și {MIN_DARK_SHARE:.0%}): normal într-o radă "
                      "(nave de stat, remorchere, potriviri ratate)")
            reason_en = (f"Sentinel-1 pass {when_en}: {without} of {total} vessels detected without AIS, below the "
                         f"warning threshold (at least {MIN_DARK_WARN} vessels and {MIN_DARK_SHARE:.0%}): normal in an "
                         "anchorage (state vessels, tugs, missed matches)")
            status = "ok"
        elif without:
            reason = (f"trecere Sentinel-1 {when}: {without} din {with_ais + without} nave detectate fără AIS "
                      "în port/radă (de verificat: AIS oprit, navă mică sau militară, ori potrivire ratată; "
                      "nu e automat un atac)")
            reason_en = (f"Sentinel-1 pass {when_en}: {without} of {with_ais + without} vessels detected without AIS "
                         "in port/anchorage (to check: AIS off, small or state vessel, or missed match; "
                         "not automatically an attack)")
            status = "warning"
        else:
            reason = (f"trecere Sentinel-1 {when}: " +
                      ("singura navă detectată are AIS" if with_ais == 1 else f"toate cele {with_ais} nave detectate au AIS"))
            reason_en = (f"Sentinel-1 pass {when_en}: " +
                         ("the only vessel detected has AIS" if with_ais == 1
                          else f"all {with_ais} vessels detected have AIS"))
            status = "ok"
        events.append(base_event(p["start"], status, reason, reason_en, details))
    return events


def unknown_event(reason: str, reason_en: str, start: dt.date, end: dt.date, data_source: str, now: dt.datetime,
                  simulated: bool = False) -> dict:
    return base_event(now, "unknown", reason, reason_en,
                      {**common_details(start, end, data_source, simulated, now),
                       "detections": None, "with_ais": None, "without_ais": None})


def load_sample(name: str) -> dict:
    p = Path(name)
    if not p.suffix:
        p = SAMPLES / f"{name}.json"
    return json.loads(p.read_text())


def run(args, now: dt.datetime | None = None, session=None) -> list[dict]:
    now = now or dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    if args.sample:
        s = load_sample(args.sample)
        meta = s.get("_truesignal", {})
        start = dt.date.fromisoformat(meta["interval"][0])
        end = dt.date.fromisoformat(meta["interval"][1])
        src = f"sample {Path(args.sample).stem}"
        sim = bool(meta.get("simulated", True))
        try:
            m, u = rows(s["matched=true"]), rows(s["matched=false"])
        except (KeyError, ValueError) as e:
            return [unknown_event(f"fișierul de probă nu se poate citi: {e}", f"sample file cannot be read: {e}",
                                  start, end, src, now, sim)]
        return build_events(m, u, start, end, src, sim, now)

    end = now.date()
    start = end - dt.timedelta(days=args.days)
    token = load_token()
    if not token:
        return [unknown_event("lipsește GFW_API_TOKEN (în mediu sau în .env): fără date SAR de la GFW",
                              "GFW_API_TOKEN missing (from environment or .env): no SAR data from GFW",
                              start, end, "GFW API", now)]
    try:
        m = rows(fetch(token, start, end, True, session=session))
        u = rows(fetch(token, start, end, False, session=session))
    except (ApiError, ValueError) as e:
        msg = str(e).replace(token, "***")
        return [unknown_event(f"cererea GFW a eșuat: {msg}", f"GFW request failed: {msg}",
                              start, end, "GFW API", now)]
    return build_events(m, u, start, end, "GFW API", False, now)


def _key(e: dict) -> tuple:
    # numărătorile și statusul intră în cheie: o trecere republicată de GFW (sau reclasificată de prag) se rescrie
    d = e.get("details", {})
    return (e.get("time"), e.get("site"), d.get("method"), d.get("pass_time"), bool(d.get("simulated")),
            d.get("with_ais"), d.get("without_ais"), e.get("status"))


def _ptime(t) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(str(t).replace("Z", "+00:00"))
    except ValueError:
        return None


def write(events: list[dict], out: Path, replace: bool, now: dt.datetime | None = None) -> int:
    """Adaugă evenimentele; o trecere deja scrisă (aceeași oră, metodă, loc, aceleași numere) nu se scrie a doua
    oară. Un `unknown` fără trecere (eroare, nicio detecție) nu se scrie dacă fișierul are o trecere mai nouă de
    KEEP_PASS_DAYS zile: se raportează doar pe stderr, ca să nu ascundă trecerile bune."""
    out.parent.mkdir(parents=True, exist_ok=True)
    now = now or dt.datetime.now(dt.timezone.utc)
    seen = set()
    last_pass = None
    if out.exists() and not replace:
        for line in out.read_text().splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(e, dict) and (e.get("details") or {}).get("pass_time"):
                seen.add(_key(e))
                t = _ptime(e.get("time"))
                if t and (last_pass is None or t > last_pass):
                    last_pass = t
    fresh = last_pass is not None and now - last_pass <= dt.timedelta(days=KEEP_PASS_DAYS)
    new = []
    for e in events:
        if e["details"].get("pass_time"):
            if _key(e) not in seen:
                new.append(e)
        elif fresh:
            print(f"nescris ({e['status']}): {e['reason']} — fișierul are o trecere din {iso(last_pass)}, "
                  f"mai nouă de {KEEP_PASS_DAYS} zile", file=sys.stderr)
        else:
            new.append(e)
    with out.open("w" if replace else "a") as f:
        for e in new:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return len(new)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=14, help="câte zile în urmă (implicit 14; datele întârzie ≈ 5 zile)")
    ap.add_argument("--sample", help="`normal`, `dark` sau calea unui fișier de probă (fără API)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--replace", action="store_true", help="rescrie fișierul în loc să adauge")
    args = ap.parse_args(argv)
    events = run(args)
    n = write(events, args.out, args.replace)
    for e in events:
        print(f"{e['time']}  {e['status']:<7}  {e['reason']}")
    print(f"{n} evenimente noi în {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
