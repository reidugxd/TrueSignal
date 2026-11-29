"""Plauzibilitate CAMS: compară lumina senzorului de teren (kineis) cu radiația solară Copernicus CAMS.

Citește evenimentele `kineis` (details.light brut 0-255, details.counter, lat/lon fixe), ia pentru
același loc și moment radiația globală orizontală (GHI) din dataset-ul ADS
`cams-solar-radiation-timeseries` și scrie câte un eveniment `cams` pentru fiecare mesaj în
data/events/cams.jsonl.

Referința (--reference):
  auto   CAMS când se poate; altfel calcul clear-sky local cu pvlib, marcat în details.ref_source
  cams   doar CAMS; fără date CAMS -> status "unknown"
  local  doar calculul local pvlib (fără rețea)

Exemplu:
  python check.py --input sim/kineis_normal.jsonl --out ../data/events/cams.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pvlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = HERE / "cache"
DATASET = "cams-solar-radiation-timeseries"
ADS_URL = "https://ads.atmosphere.copernicus.eu/api"
STEP_MIN = 15

# Praguri (vezi README, „Limite”)
DAY_REF_WM2 = 100.0      # GHI clear-sky peste care e „zi clară” și judecăm senzorul
DARK_RAW = 20            # citire brută sub care senzorul e „întunecat”
NIGHT_ELEV_DEG = -6.0    # sub crepusculul civil e noapte
NIGHT_BRIGHT_RAW = 100   # lumină puternică noaptea -> warning
RATIO_DROP = 0.35        # raport mult sub mediana zilei -> warning
CLOUDY_INDEX = 0.35      # GHI all-sky / clear-sky sub prag -> zi înnorată (explică o scădere)
MIN_PATTERN_N = 6        # minim de puncte de zi pentru corelația de tipar
MIN_RHO = 0.3            # corelație Spearman minimă lumină vs. soare


# ---------------------------------------------------------------- referința CAMS (ADS)

def load_env() -> None:
    """Secretele și locul senzorului stau într-un singur .env, în rădăcina repo-ului (ignorat de git)."""
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)


def device_location() -> tuple[float, float] | None:
    """DEVICE_LAT / DEVICE_LON din .env-ul din rădăcină (comune cu FW). None dacă lipsesc sau sunt invalide."""
    try:
        return float(os.environ["DEVICE_LAT"]), float(os.environ["DEVICE_LON"])
    except (KeyError, ValueError):
        return None


def ads_client():
    """Client cdsapi pentru ADS din CDSAPI_URL și CDSAPI_KEY (.env din rădăcină). None dacă lipsește cheia.
    Nu folosim ~/.cdsapirc: o singură sursă pentru secrete."""
    import cdsapi

    key = os.environ.get("CDSAPI_KEY")
    if not key:
        return None
    url = os.environ.get("CDSAPI_URL") or ADS_URL
    return cdsapi.Client(url=url, key=key, quiet=True, progress=False)


def parse_cams_csv(path: Path, step_min: int) -> pd.DataFrame:
    """CSV CAMS radiation: antet de comentarii '#', apoi linii 'start/end;TOA;Clear sky GHI;...'.
    Valorile sunt Wh/m² pe pas; le transformăm în W/m² medii, la mijlocul intervalului."""
    header = None
    rows = []
    for line in path.read_text().splitlines():
        if line.startswith("#"):
            if "observation period" in line.lower():
                header = [c.strip() for c in line.lstrip("#").split(";")]
            continue
        if line.strip() and header:
            rows.append([c.strip() for c in line.split(";")])
    if not header or not rows:
        raise ValueError(f"CSV CAMS fără antet sau date: {path}")
    cols = {name.lower(): i for i, name in enumerate(header)}
    i_clear = cols.get("clear sky ghi")
    i_all = cols.get("ghi")
    if i_clear is None:
        raise ValueError(f"CSV CAMS fără coloana 'Clear sky GHI': {header}")
    factor = 60.0 / step_min
    data = []
    for r in rows:
        start_s, end_s = r[0].split("/")
        t0 = pd.Timestamp(start_s, tz="UTC") if pd.Timestamp(start_s).tzinfo is None else pd.Timestamp(start_s)
        t1 = pd.Timestamp(end_s, tz="UTC") if pd.Timestamp(end_s).tzinfo is None else pd.Timestamp(end_s)

        def num(i):
            if i is None or i >= len(r):
                return math.nan
            try:
                return float(r[i]) * factor
            except ValueError:
                return math.nan

        data.append({"time": t0 + (t1 - t0) / 2, "ghi_clear": num(i_clear), "ghi_all": num(i_all)})
    return pd.DataFrame(data).set_index("time").sort_index()


def fetch_cams(lat: float, lon: float, d0: date, d1: date) -> tuple[pd.DataFrame | None, str, str, str]:
    """Întoarce (df, ref_source, motiv, motiv în engleză). df are coloanele ghi_clear și ghi_all (W/m²)."""
    yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)
    if d0 > yesterday:
        return (None, "", "CAMS ADS are date doar până ieri (latență ~1 zi)",
                "CAMS ADS only has data up to yesterday (~1 day latency)")
    d1 = min(d1, yesterday)
    try:
        client = ads_client()
    except ImportError:
        return None, "", "pachetul cdsapi lipsește", "cdsapi package missing"
    if client is None:
        return (None, "", "lipsește CDSAPI_KEY în .env din rădăcina repo-ului",
                "CDSAPI_KEY missing from .env in the repo root")
    CACHE.mkdir(exist_ok=True)
    errors, errors_en = [], []
    for sky in ("observed_cloud", "clear"):
        target = CACHE / f"{DATASET}_{sky}_{lat:.4f}_{lon:.4f}_{d0}_{d1}_{STEP_MIN}min.csv"
        if not target.exists():
            request = {
                "sky_type": sky,
                "location": {"longitude": lon, "latitude": lat},
                "altitude": ["-999"],
                "date": [f"{d0}/{d1}"],
                "time_step": f"{STEP_MIN}minute",
                "time_reference": "universal_time",
                "data_format": "csv",
            }
            try:
                client.retrieve(DATASET, request, str(target))
            except Exception as e:  # rețea, licență neacceptată, cotă etc.
                target.unlink(missing_ok=True)
                lines = [l.strip() for l in str(e).splitlines() if l.strip()]
                msg = lines[0][:120] + (f" ({lines[1][:120]})" if len(lines) > 1 else "")
                msg_en = msg
                if "licence" in str(e).lower():
                    msg += " -> acceptă licența CC-BY pe pagina setului cams-solar-radiation-timeseries, tab-ul Download"
                    msg_en += " -> accept the CC-BY licence on the cams-solar-radiation-timeseries page, Download tab"
                errors.append(f"{sky}: {msg}")
                errors_en.append(f"{sky}: {msg_en}")
                continue
        try:
            df = parse_cams_csv(target, STEP_MIN)
        except Exception as e:
            errors.append(f"{sky}: {e}")
            errors_en.append(f"{sky}: {e}")
            continue
        src = f"CAMS ADS {DATASET} ({'McClear + all-sky' if sky == 'observed_cloud' else 'McClear clear-sky'})"
        return df, src, "", ""
    return None, "", "CAMS ADS eșuat: " + " | ".join(errors), "CAMS ADS failed: " + " | ".join(errors_en)


def local_clearsky(lat: float, lon: float, times: pd.DatetimeIndex) -> tuple[pd.DataFrame, str]:
    loc = pvlib.location.Location(lat, lon, tz="UTC")
    try:
        cs = loc.get_clearsky(times, model="ineichen")
        model = "ineichen"
    except Exception:
        cs = loc.get_clearsky(times, model="haurwitz")
        model = "haurwitz"
    df = pd.DataFrame({"ghi_clear": cs["ghi"].values, "ghi_all": math.nan}, index=times)
    return df, f"LOCAL pvlib clear-sky {model} (rezervă, NU e CAMS)"


def interp_at(df: pd.DataFrame, t: pd.Timestamp, col: str) -> float:
    s = df[col].dropna()
    if s.empty or t < s.index[0] - pd.Timedelta(minutes=STEP_MIN) or t > s.index[-1] + pd.Timedelta(minutes=STEP_MIN):
        return math.nan
    # la margini (de ex. 00:00, înainte de mijlocul primului interval) luăm valoarea cea mai apropiată
    if t <= s.index[0]:
        return max(0.0, float(s.iloc[0]))
    if t >= s.index[-1]:
        return max(0.0, float(s.iloc[-1]))
    idx = s.index.union([t])
    return float(s.reindex(idx).interpolate(method="time").clip(lower=0).loc[t])


# ---------------------------------------------------------------- evaluare

def spearman(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2:
        return math.nan
    rx = pd.Series(xs).rank()
    ry = pd.Series(ys).rank()
    if rx.std() == 0 or ry.std() == 0:
        return math.nan
    return float(rx.corr(ry))


def read_jsonl(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def evaluate(kineis: list[dict], reference: str) -> list[dict]:
    # grupăm pe (lat, lon, zi UTC) ca să cerem o singură dată referința și să calculăm tiparul zilei
    groups: dict[tuple, list[dict]] = {}
    dev = device_location()
    for ev in kineis:
        if (ev.get("lat") is None or ev.get("lon") is None) and dev:
            ev["lat"], ev["lon"] = dev  # locul declarat al dispozitivului (DEVICE_LAT/LON)
        t = pd.Timestamp(ev["time"]).tz_convert("UTC") if pd.Timestamp(ev["time"]).tzinfo else pd.Timestamp(ev["time"], tz="UTC")
        ev["_t"] = t
        # `site` intră în cheie: două locuri cu aceleași coordonate nu se amestecă
        groups.setdefault((ev.get("lat"), ev.get("lon"), t.date(), ev.get("site")), []).append(ev)

    results = []
    for (lat, lon, day, _site), evs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        evs.sort(key=lambda e: e["_t"])
        ref_df, ref_src, why, why_en = None, "", "", ""
        if lat is None or lon is None:
            why = "evenimentul kineis nu are lat/lon și lipsesc DEVICE_LAT/DEVICE_LON în .env"
            why_en = "kineis event has no lat/lon and DEVICE_LAT/DEVICE_LON are missing from .env"
        else:
            if reference in ("auto", "cams"):
                ref_df, ref_src, why, why_en = fetch_cams(lat, lon, day, day)
            if ref_df is None and reference in ("auto", "local"):
                times = pd.date_range(pd.Timestamp(day, tz="UTC"), periods=24 * 60 // STEP_MIN + 1, freq=f"{STEP_MIN}min")
                ref_df, ref_src = local_clearsky(lat, lon, times)
                why = (why + "; " if why else "") + "folosesc rezerva locală"
                why_en = (why_en + "; " if why_en else "") + "using the local fallback"

        rows = []
        for ev in evs:
            d = ev.get("details") or {}
            light = d.get("light")
            row = {"ev": ev, "light": light, "ref": math.nan, "all": math.nan, "elev": math.nan}
            if ref_df is not None and lat is not None:
                row["ref"] = interp_at(ref_df, ev["_t"], "ghi_clear")
                row["all"] = interp_at(ref_df, ev["_t"], "ghi_all")
                sp = pvlib.solarposition.get_solarposition(pd.DatetimeIndex([ev["_t"]]), lat, lon)
                row["elev"] = float(sp["apparent_elevation"].iloc[0])
            rows.append(row)

        def is_day(r):
            return not math.isnan(r["ref"]) and r["ref"] >= DAY_REF_WM2

        def valid_light(r):
            return isinstance(r["light"], (int, float)) and 0 <= r["light"] <= 255

        day_rows = [r for r in rows if is_day(r) and valid_light(r) and r["light"] > DARK_RAW]
        ref_max = max([r["ref"] for r in rows if not math.isnan(r["ref"])], default=math.nan)
        ratios = [(r["light"] / 255) / (r["ref"] / ref_max) for r in day_rows]
        ratio_med = float(pd.Series(ratios).median()) if ratios else math.nan
        rho = spearman([r["ref"] for r in day_rows], [r["light"] for r in day_rows]) if len(day_rows) >= MIN_PATTERN_N else math.nan

        # fără date CAMS (de obicei ziua de azi: CAMS are date doar până ieri) referința e modelul local pvlib, și
        # eticheta o spune: „pvlib (clear-sky local)”, nu „CAMS”
        is_cams = ref_src.startswith("CAMS")
        ref_label = "CAMS" if is_cams else "pvlib (clear-sky local, fără date CAMS)"
        ref_label_en = "CAMS" if is_cams else "pvlib (local clear-sky, no CAMS data)"
        for r in rows:
            ev, light = r["ev"], r["light"]
            d = ev.get("details") or {}
            details = {
                "kineis_time": ev["time"],
                "kineis_counter": d.get("counter"),
                "light": light,
                "ref_source": ref_src or None,
                "ghi_clear_wm2": None if math.isnan(r["ref"]) else round(r["ref"], 1),
                "ghi_allsky_wm2": None if math.isnan(r["all"]) else round(r["all"], 1),
                "sun_elevation_deg": None if math.isnan(r["elev"]) else round(r["elev"], 1),
                "day_ratio_median": None if math.isnan(ratio_med) else round(ratio_med, 3),
                "day_spearman": None if math.isnan(rho) else round(rho, 3),
            }
            if why:
                details["note"] = why
            if d.get("simulated"):
                details["simulated"] = True
            if d.get("scenario"):
                details["scenario"] = d["scenario"]

            # reason (română) și reason_en (engleză) se construiesc din aceleași valori
            if not valid_light(r):
                status, reason = "unknown", "mesajul kineis nu are details.light valid"
                reason_en = "kineis message has no valid details.light"
            elif math.isnan(r["ref"]):
                status, reason = "unknown", f"date CAMS lipsă ({why or 'în afara intervalului'})"
                reason_en = f"CAMS data missing ({why_en or 'outside the time range'})"
            elif r["elev"] < NIGHT_ELEV_DEG:
                if light > NIGHT_BRIGHT_RAW:
                    status, reason = "warning", f"lumină {light}/255 noaptea (sursă artificială, senzor mutat sau date false)"
                    reason_en = f"light {light}/255 at night (artificial source, moved sensor or false data)"
                else:
                    status, reason = "ok", "noapte, senzor întunecat"
                    reason_en = "night, sensor dark"
            elif r["ref"] < DAY_REF_WM2:
                status, reason = "ok", "soare jos (răsărit/apus), comparație slabă"
                reason_en = "low sun (sunrise/sunset), weak comparison"
            elif light <= DARK_RAW:
                status, reason = "alert", f"senzor întunecat ziua: lumină {light}/255, referința {ref_label} {r['ref']:.0f} W/m²"
                reason_en = f"sensor dark during daytime: light {light}/255, reference {ref_label_en} {r['ref']:.0f} W/m²"
            else:
                ratio = (light / 255) / (r["ref"] / ref_max)
                details["ratio"] = round(ratio, 3)
                cloud_idx = r["all"] / r["ref"] if not math.isnan(r["all"]) and r["ref"] > 0 else math.nan
                if not math.isnan(cloud_idx):
                    details["cams_cloud_index"] = round(cloud_idx, 3)
                if not math.isnan(ratio_med) and ratio < RATIO_DROP * ratio_med:
                    if not math.isnan(cloud_idx) and cloud_idx < CLOUDY_INDEX:
                        status, reason = "ok", "lumină scăzută, explicată de nori (CAMS all-sky)"
                        reason_en = "low light, explained by clouds (CAMS all-sky)"
                    else:
                        status, reason = "warning", "lumină mult sub tiparul zilei (nori sau senzor parțial acoperit)"
                        reason_en = "light far below the day's pattern (clouds or partly covered sensor)"
                elif not math.isnan(rho) and rho < MIN_RHO:
                    status, reason = "warning", f"lumina nu urmează soarele în ziua asta (Spearman {rho:.2f})"
                    reason_en = f"light does not follow the sun on this day (Spearman {rho:.2f})"
                else:
                    status, reason = "ok", f"zi, lumina urmează tiparul referinței {ref_label}"
                    reason_en = f"daytime, light follows the {ref_label_en} pattern"
            details["reason_en"] = reason_en
            details["ref_label"] = ref_label_en

            res = {
                "time": ev["time"],
                "source": "cams",
                "status": status,
                "reason": reason,
                "lat": ev.get("lat"),
                "lon": ev.get("lon"),
                "details": details,
            }
            # locul vine din evenimentul kineis; fără el, evenimentul CAMS ar fi global (`contracts/README.md`) și ar intra în
            # verdictul fiecărui loc
            if ev.get("site"):
                res["site"] = ev["site"]
            results.append(res)
    return results


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", type=Path, nargs="+", default=[ROOT / "data" / "events" / "kineis.jsonl"])
    p.add_argument("--out", type=Path, default=ROOT / "data" / "events" / "cams.jsonl")
    p.add_argument("--reference", choices=["auto", "cams", "local"], default="auto")
    p.add_argument("--replace", action="store_true", help="suprascrie --out în loc să adauge")
    a = p.parse_args()
    load_env()

    kineis, skipped = [], 0
    for path in a.input:
        for ev in read_jsonl(path):
            if ev.get("source") != "kineis":
                continue
            if ev.get("status") not in ("ok", "warning"):
                skipped += 1  # mesaj respins de decodor: plauzibilitatea nu are sens
                continue
            kineis.append(ev)
    if not kineis:
        print("Niciun eveniment kineis de verificat.", file=sys.stderr)
        return 1

    def key(d: dict) -> tuple:
        return (d.get("kineis_time"), d.get("kineis_counter"), d.get("light"), d.get("scenario"))

    existing = set() if a.replace else {
        key(e.get("details") or {}) for e in read_jsonl(a.out) if e.get("source") == "cams"
    }
    results = evaluate(kineis, a.reference)
    new = [r for r in results if key(r["details"]) not in existing]

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w" if a.replace else "a") as f:
        for res in new:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")

    counts: dict[str, int] = {}
    for res in results:
        counts[res["status"]] = counts.get(res["status"], 0) + 1
    src = sorted({r["details"]["ref_source"] or "-" for r in results})
    print(f"{len(results)} verificate, {len(new)} scrise în {a.out}, {skipped} kineis respinse sărite")
    print("status:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    print("referință:", "; ".join(src))
    notes = sorted({r["details"].get("note") for r in results if r["details"].get("note")})
    for n in notes:
        print("notă:", n)
    worst = "alert" if "alert" in counts else "warning" if "warning" in counts else "unknown" if counts.get("unknown") == len(results) else "ok"
    print("rezultat serie:", worst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
