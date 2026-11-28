"""Interferență GNSS reală în jurul unui loc, din integritatea poziției raportată de avioane (ADS-B), plus Kp.

DOAR biblioteca standard: modulul e importat și de serverul dashboard-ului (pagina Watch).
Singura excepție e `gpsjam_region`, opțională, care încarcă `h3` doar când e apelată.

Interfața (folosită de pagina Watch, nu o schimba fără anunț):
    fetch_point(lat, lon, radius_nm, timeout=10) -> list[dict]
    fetch_kp(timeout=10) -> dict
    summarize(aircraft, kp) -> dict
    gpsjam_region(date, lat, lon, radius_km) -> dict          (opțional, cere pachetul h3)

Surse: adsb.lol `/v2/point` (ODbL 1.0, 500 de cereri pe zi pe IP fără cheie) și NOAA SWPC
`noaa-planetary-k-index.json` (domeniu public). Pragurile și motivarea lor sunt în README.md.
"""

from __future__ import annotations

import datetime as dt
import gzip
import io
import json
import math
import urllib.error
import urllib.request

# User-Agent generic, fără date personale.
USER_AGENT = "TrueSignal-integrity-monitor/0.1 (hackathon proof of concept)"

ADSB_POINT_URL = "https://api.adsb.lol/v2/point/{lat:.4f}/{lon:.4f}/{radius:g}"
KP_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
GPSJAM_URL = "https://gpsjam.org/data/{date}-h3_4.csv"

ATTRIBUTION_ADSB = "ADS-B data: adsb.lol (https://adsb.lol), Open Database License (ODbL) 1.0"
ATTRIBUTION_KP = "Kp index: NOAA Space Weather Prediction Center (https://www.swpc.noaa.gov)"
ATTRIBUTION_GPSJAM = "GPSJam.org (John Wiseman), daily H3 aggregate"

# Locurile monitorizate: copie a coordonatelor din dashboard/verdict.py (SITE_INFO). Nu importăm dashboard/.
SITES = {
    "constanta-terminal": {"lat": 44.155, "lon": 28.640},
    "dobrogea-wind": {"lat": 44.580, "lon": 28.550},
}

# --- Praguri (DO-260B / RTCA; motivarea în README.md) -------------------------------------------------
# NIC 7: raza de izolare Rc < 0,2 NM (370,4 m); NIC 8: Rc < 0,1 NM (185,2 m). Un avion de linie cu GNSS
# sănătos raportează de obicei NIC 8. Sub 7 integritatea poziției nu mai e cea normală pentru GNSS.
NIC_MIN = 7
# NACp 8: EPU (eroarea estimată, 95 %) < 92,6 m (0,05 NM); NACp 9: < 30 m; 10: < 10 m; 11: < 3 m.
NACP_MIN = 8
# Poziție mai veche de atât (secunde) nu contează la integritate.
MAX_SEEN_POS_S = 60
# Doar mesajele transmise chiar de avion poartă NIC/NACp proprii (nu MLAT, nu TIS-B).
INTEGRITY_TYPES = ("adsb_icao", "adsb_icao_nt", "adsr_icao", "adsb_other", "adsr_other")

MIN_WITH_INTEGRITY = 5     # sub atât: `unknown`, niciodată `ok`
MIN_ALERT_AIRCRAFT = 10    # `alert` cere cel puțin atâtea avioane cu integritate raportată...
MIN_ALERT_DEGRADED = 3     # ...și cel puțin atâtea degradate
# Pragurile GPSJam pe ponderea corectată (n_degradate - 1) / n_integritate: > 2 % „galben”, > 10 % „roșu”.
WARN_SHARE = 0.02
ALERT_SHARE = 0.10
KP_STORM = 5.0             # NOAA G1 (furtună geomagnetică minoră) = Kp 5
MAX_RADIUS_NM = 250        # adsb.lol nu documentează limita; API-ul compatibil ADSBx are 250 NM


class FetchError(Exception):
    """Cerere eșuată. `status` e codul HTTP (sau None), `retry_after` secundele cerute la 429."""

    def __init__(self, msg: str, status: int | None = None, retry_after: float | None = None):
        super().__init__(msg)
        self.status = status
        self.retry_after = retry_after


def _get(url: str, timeout: float) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                               "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            if (r.headers.get("Content-Encoding") or "").lower() == "gzip" or body[:2] == b"\x1f\x8b":
                body = gzip.decompress(body)
            return body
    except urllib.error.HTTPError as e:
        ra = e.headers.get("Retry-After") if e.headers else None
        try:
            ra = float(ra) if ra is not None else None
        except ValueError:
            ra = None
        raise FetchError(f"HTTP {e.code} de la {url.split('/')[2]}", status=e.code, retry_after=ra) from None
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        reason = getattr(e, "reason", e)
        raise FetchError(f"rețea: {reason} ({url.split('/')[2]})") from None


def _int(v):
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def classify(nic, nac_p) -> tuple[bool | None, str]:
    """(degraded, why) după pragurile DO-260B. Fără NIC și fără NACp: (None, ...)."""
    if nic is None and nac_p is None:
        return None, "fără NIC/NACp"
    bad = []
    if nic is not None and nic < NIC_MIN:
        bad.append(f"NIC {nic} < {NIC_MIN}")
    if nac_p is not None and nac_p < NACP_MIN:
        bad.append(f"NACp {nac_p} < {NACP_MIN}")
    if bad:
        return True, ", ".join(bad)
    if nic is None or nac_p is None:
        return False, f"NIC {nic}, NACp {nac_p} (parțial)"
    return False, f"NIC {nic}, NACp {nac_p}"


def parse_aircraft(raw: dict) -> dict:
    """Un avion din răspunsul adsb.lol, redus la câmpurile din interfață."""
    nic, nac_p = _int(raw.get("nic")), _int(raw.get("nac_p"))
    seen_pos = raw.get("seen_pos")
    typ = raw.get("type")
    if raw.get("lat") is None or raw.get("lon") is None:
        degraded, why = None, "fără poziție"
    elif typ is not None and typ not in INTEGRITY_TYPES:
        degraded, why = None, f"sursă {typ}: fără integritate proprie"
    elif seen_pos is not None and seen_pos > MAX_SEEN_POS_S:
        degraded, why = None, f"poziție veche ({seen_pos:.0f} s)"
    else:
        degraded, why = classify(nic, nac_p)
    return {
        "hex": raw.get("hex"),
        "flight": (raw.get("flight") or "").strip() or None,
        "lat": raw.get("lat"),
        "lon": raw.get("lon"),
        "alt_baro": raw.get("alt_baro"),
        "nic": nic,
        "nac_p": nac_p,
        "seen_pos": seen_pos,
        "degraded": degraded,
        "why": why,
    }


def parse_point(body: dict) -> list[dict]:
    return [parse_aircraft(a) for a in (body.get("ac") or []) if isinstance(a, dict)]


def fetch_point(lat: float, lon: float, radius_nm: float, timeout: float = 10) -> list[dict]:
    """Avioanele din raza `radius_nm` (mile marine) în jurul punctului, de la adsb.lol. Ridică FetchError."""
    radius = max(1.0, min(float(radius_nm), MAX_RADIUS_NM))
    body = _get(ADSB_POINT_URL.format(lat=lat, lon=lon, radius=radius), timeout)
    try:
        data = json.loads(body)
    except ValueError:
        raise FetchError("răspuns adsb.lol ilizibil (nu e JSON)") from None
    if not isinstance(data, dict):
        raise FetchError("răspuns adsb.lol neașteptat")
    return parse_point(data)


def parse_kp(data) -> dict:
    """Ultima valoare Kp din produsul NOAA. Acceptă forma nouă (listă de obiecte) și cea veche (listă de liste)."""
    rows = []
    if isinstance(data, list) and data:
        if isinstance(data[0], dict):
            rows = [(r.get("time_tag"), r.get("Kp", r.get("kp_index"))) for r in data]
        elif isinstance(data[0], list):
            hdr = [str(h) for h in data[0]]
            ti, ki = hdr.index("time_tag"), hdr.index("Kp")
            rows = [(r[ti], r[ki]) for r in data[1:]]
    for t, k in reversed(rows):
        try:
            kp = float(k)
        except (TypeError, ValueError):
            continue
        t = str(t).replace(" ", "T")
        if not t.endswith("Z"):
            t = t.split(".")[0] + "Z"
        return {"time": t, "kp": kp, "storm": kp >= KP_STORM}
    raise FetchError("produsul Kp nu conține valori")


def fetch_kp(timeout: float = 10) -> dict:
    """Ultimul Kp planetar (NOAA SWPC, interval de 3 ore). `storm` = Kp ≥ 5 (G1). Ridică FetchError."""
    try:
        data = json.loads(_get(KP_URL, timeout))
    except ValueError:
        raise FetchError("răspuns Kp ilizibil (nu e JSON)") from None
    return parse_kp(data)


def _pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def summarize(aircraft: list[dict], kp: dict | None) -> dict:
    """Starea zonei: ok / warning / alert / unknown, cu motiv în română (`reason`) și engleză (`reason_en`).

    Ponderea folosită la status e cea corectată ca la GPSJam, (n_degradate - 1) / n_integritate, ca un singur
    avion cu avionică ciudată să nu ridice zona. `share_degraded` e ponderea brută.
    """
    n = len(aircraft)
    with_int = [a for a in aircraft if a.get("degraded") is not None]
    bad = [a for a in with_int if a["degraded"]]
    nw, nb = len(with_int), len(bad)
    share = nb / nw if nw else None
    share_adj = max(nb - 1, 0) / nw if nw else None
    storm = bool(kp and kp.get("storm"))
    kp_val = kp.get("kp") if kp else None

    if nw < MIN_WITH_INTEGRITY:
        status = "unknown"
        reason = f"prea puține avioane cu integritate raportată ({nw} din {n}, minim {MIN_WITH_INTEGRITY})"
        reason_en = f"too few aircraft reporting integrity ({nw} of {n}, minimum {MIN_WITH_INTEGRITY})"
    elif nb == 0:
        status = "ok"
        reason = f"{nw} avioane cu integritate raportată, niciunul degradat"
        reason_en = f"{nw} aircraft reporting integrity, none degraded"
    elif nw >= MIN_ALERT_AIRCRAFT and nb >= MIN_ALERT_DEGRADED and share_adj > ALERT_SHARE:
        status = "alert"
        reason = f"GNSS degradat la {nb} din {nw} avioane ({_pct(share)}): posibilă interferență GNSS în zonă"
        reason_en = f"GNSS degraded on {nb} of {nw} aircraft ({_pct(share)}): possible GNSS interference in the area"
    elif share_adj > WARN_SHARE:
        status = "warning"
        reason = f"GNSS degradat la {nb} din {nw} avioane ({_pct(share)}): de urmărit"
        reason_en = f"GNSS degraded on {nb} of {nw} aircraft ({_pct(share)}): watch"
    elif nb == 1:
        status = "ok"
        reason = f"un singur avion degradat din {nw} (izolat, posibil avionica lui)"
        reason_en = f"a single degraded aircraft of {nw} (isolated, possibly its avionics)"
    else:
        status = "ok"
        reason = f"{nb} avioane degradate din {nw}, sub pragul de semnificație"
        reason_en = f"{nb} degraded aircraft of {nw}, below the significance threshold"

    natural = storm and status in ("warning", "alert")
    if natural:
        reason += f"; Kp {kp_val:g} (furtună geomagnetică): cauză posibil naturală"
        reason_en += f"; Kp {kp_val:g} (geomagnetic storm): possibly natural cause"

    return {
        "n_aircraft": n,
        "n_with_integrity": nw,
        "n_degraded": nb,
        "share_degraded": round(share, 3) if share is not None else None,
        "share_degraded_adj": round(share_adj, 3) if share_adj is not None else None,
        "status": status,
        "reason": reason,
        "reason_en": reason_en,
        "kp": kp_val,
        "storm": storm,
        "possible_natural_cause": natural,
        "degraded_positions": [{"lat": a["lat"], "lon": a["lon"], "nic": a["nic"], "nac_p": a["nac_p"],
                                "flight": a["flight"]} for a in bad],
    }


# --- GPSJam (opțional) ---------------------------------------------------------------------------------

def _haversine_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def _gpsjam_level(good: int, bad: int) -> tuple[float, str]:
    """Formula din FAQ-ul GPSJam: 100 * (bad - 1) / (good + bad); > 10 % roșu, > 2 % galben."""
    tot = good + bad
    pct = max(0.0, 100.0 * (bad - 1) / tot) if tot else 0.0
    return pct, ("red" if pct > 10 else "yellow" if pct > 2 else "green")


def parse_gpsjam(csv_text: str, lat: float, lon: float, radius_km: float, cell_to_latlng) -> dict:
    hexes, good_sum, bad_sum = [], 0, 0
    for line in io.StringIO(csv_text):
        parts = line.strip().split(",")
        if len(parts) != 3 or parts[0] == "hex":
            continue
        try:
            good, bad = int(parts[1]), int(parts[2])
            hlat, hlon = cell_to_latlng(parts[0])
        except (ValueError, TypeError):
            continue
        d = _haversine_km(lat, lon, hlat, hlon)
        if d > radius_km:
            continue
        pct, level = _gpsjam_level(good, bad)
        good_sum += good
        bad_sum += bad
        hexes.append({"hex": parts[0], "lat": round(hlat, 3), "lon": round(hlon, 3), "dist_km": round(d),
                      "good": good, "bad": bad, "pct_bad": round(pct, 1), "level": level})
    hexes.sort(key=lambda h: -h["pct_bad"])
    return {
        "n_hexes": len(hexes),
        "n_red": sum(h["level"] == "red" for h in hexes),
        "n_yellow": sum(h["level"] == "yellow" for h in hexes),
        "aircraft_good": good_sum,
        "aircraft_bad": bad_sum,
        "worst_hexes": [h for h in hexes if h["level"] != "green"][:10],
    }


def gpsjam_region(date, lat: float, lon: float, radius_km: float, timeout: float = 30) -> dict:
    """Rezumatul zilei `date` (dt.date sau „AAAA-LL-ZZ”) din GPSJam pentru hexagoanele H3 (rez. 4) din rază.

    Cere pachetul `h3` (din requirements.txt al modulului). Fără el, sau dacă fișierul nu există încă
    (GPSJam publică ziua după miezul nopții UTC), întoarce `available: False` și motivul. Nu ridică excepții.
    """
    day = date.isoformat() if isinstance(date, dt.date) else str(date)
    base = {"date": day, "radius_km": radius_km, "source": GPSJAM_URL.format(date=day),
            "attribution": ATTRIBUTION_GPSJAM}
    try:
        import h3  # noqa: PLC0415 (opțional, doar aici)
    except ImportError:
        return {**base, "available": False, "error": "pachetul h3 lipsește (pip install h3)"}
    to_ll = getattr(h3, "cell_to_latlng", None) or getattr(h3, "h3_to_geo")
    try:
        text = _get(GPSJAM_URL.format(date=day), timeout).decode("utf-8", errors="replace")
    except FetchError as e:
        return {**base, "available": False, "error": str(e)}
    return {**base, "available": True, **parse_gpsjam(text, lat, lon, radius_km, to_ll)}
