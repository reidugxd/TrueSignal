"""Interferență GNSS reală în jurul unui loc, din integritatea poziției raportată de avioane (ADS-B), plus Kp.

DOAR biblioteca standard: modulul e importat și de serverul dashboard-ului (pagina Watch).
Singura excepție e `gpsjam_region`, opțională, care încarcă `h3` doar când e apelată.

Interfața (folosită de pagina Watch, nu o schimba fără anunț):
    fetch_point(lat, lon, radius_nm, timeout=10) -> list[dict]
    fetch_kp(timeout=10) -> dict
    summarize(aircraft, kp) -> dict
    characterize(aircraft, history=None, *, kp=None, now=None, center=None, prev=None) -> dict
    pattern(readings, now=None) -> dict                       (durata și tiparul, din citirile unui loc)
    describe(characterization, lang) -> dict                  (textele „Caracterizare”, ro/en)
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

# --- Ce avion degradat numărăm (README, „Cum numărăm”) -------------------------------------------------
# `jam` al unui avion degradat: gps_lost (readsb a văzut GPS bun, apoi l-a pierdut: gpsOkBefore), was_good (NIC bun
# într-o citire anterioară din ultimele 6 h), degraded (degradat acum, fără alt indiciu), avionics (SIL 0 = sursă
# GNSS necalificată, sau ADS-B v0/v1, unde NIC/NACp 0 e normal), always (degradat la toate citirile anterioare,
# cel puțin ALWAYS_MIN_READINGS pe ALWAYS_MIN_MIN minute și ALWAYS_MIN_KM de traseu). Ultimele două NU se numără.
COUNTED_KINDS = ("gps_lost", "was_good", "degraded")
EXCLUDED_KINDS = ("avionics", "always")
ALWAYS_MIN_READINGS = 3
ALWAYS_MIN_MIN = 45
ALWAYS_MIN_KM = 300

MIN_WITH_INTEGRITY = 5     # sub atât: `unknown`, niciodată `ok`
MIN_WARN_DEGRADED = 3      # `warning` cere cel puțin atâtea avioane degradate numărate (2 răzlețe = zgomot)...
MIN_ALERT_AIRCRAFT = 10    # `alert` cere cel puțin atâtea avioane cu integritate raportată...
MIN_ALERT_DEGRADED = 3     # ...și cel puțin atâtea degradate
# Pragurile pe ponderea corectată (n_degradate - 1) / n_integritate. Pragurile GPSJam (2 % „galben”, 10 % „roșu”)
# sunt pentru o zi întreagă pe un hexagon; pe o singură citire, în cercul locului, sunt prea mici (2 din 33 = warning
# toată ziua). Le-am ridicat după simularea pe istoricul real din 28.11.2026 (README, „Pragurile pe zonă”).
WARN_SHARE = 0.10
ALERT_SHARE = 0.20
# `alert` cere și persistență: atâtea citiri la rând care îndeplinesc condiția de alertă (monitor.py), fiecare la cel
# mult ALERT_PERSIST_MAX_GAP_S de precedenta. Prima citire de alertă rămâne `warning`.
ALERT_PERSIST_READINGS = 2
ALERT_PERSIST_MAX_GAP_S = 15 * 60
# Raza implicită a cercului locului (mile marine): 80 NM = 148 km. Bruiajul care contează pentru port e cel din
# apropiere (hexagoanele GPSJam cele mai rele sunt la 65–150 km SE); la 150 NM intrau avioane bruiate la 200–275 km.
DEFAULT_RADIUS_NM = 80
# „Mereu degradat” se exclude doar dacă, în citirea de acum, există avioane curate la cel mult atâția km de el:
# altfel e probabil un avion care traversează o zonă bruiată persistentă, nu avionica lui.
ALWAYS_CLEAN_NEAR_KM = 50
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
    sil, version = _int(raw.get("sil")), _int(raw.get("version"))
    gok = raw.get("gpsOkBefore")
    gok = gok if isinstance(gok, (int, float)) and not isinstance(gok, bool) and gok > 0 else None
    jam = None
    if degraded:
        if gok is not None:
            jam = "gps_lost"
        elif sil == 0 or version in (0, 1):
            jam = "avionics"
            why += "; SIL 0 sau ADS-B v0/v1: sursă GNSS necalificată, nu se numără"
        else:
            jam = "degraded"
    return {
        "hex": raw.get("hex"),
        "flight": (raw.get("flight") or "").strip() or None,
        "lat": raw.get("lat"),
        "lon": raw.get("lon"),
        "alt_baro": raw.get("alt_baro"),
        "alt_geom": raw.get("alt_geom"),
        "track": _num(raw.get("track")) if _num(raw.get("track")) is not None else _num(raw.get("true_heading")),
        "nic": nic,
        "nac_p": nac_p,
        "seen_pos": seen_pos,
        "degraded": degraded,
        "why": why,
        "sil": sil,
        "version": version,
        "gps_ok_before": _iso(dt.datetime.fromtimestamp(gok, dt.timezone.utc)) if gok is not None else None,
        "gps_ok_lat": raw.get("gpsOkLat") if gok is not None else None,
        "gps_ok_lon": raw.get("gpsOkLon") if gok is not None else None,
        "jam": jam,
    }


def snapshots_from(history) -> list[dict]:
    """Instantaneele ({time, ac: [[hex, lat, lon, nic, nac_p?], ...]}) din citirile anterioare (evenimente adsb)."""
    out = []
    for h in history or []:
        snap = (((h or {}).get("details") or {}).get("characterization") or {}).get("snapshot") if isinstance(h, dict) else None
        if isinstance(snap, dict) and _ptime(snap.get("time")) is not None:
            out.append(snap)
    return out


def mark_history(aircraft: list[dict], snapshots, now=None) -> dict:
    """Rafinează `jam` la avioanele degradate cu citirile anterioare (cele din ultimele HISTORY_LOOKBACK_H ore):
    bun înainte -> `was_good` (se numără, chiar cu SIL 0); degradat la toate, destul de mult timp și traseu ->
    `always` (nu se numără). `gps_lost` (readsb) rămâne. Modifică lista; întoarce numărul pe tipuri."""
    now = _ptime(now) or dt.datetime.now(dt.timezone.utc)
    seen: dict = {}
    for snap in snapshots or []:
        t = _ptime(snap.get("time")) if isinstance(snap, dict) else None
        if t is None or not (now - dt.timedelta(hours=HISTORY_LOOKBACK_H) <= t < now):
            continue
        for r in snap.get("ac") or []:
            if not isinstance(r, list) or len(r) < 4 or not r[0] or _num(r[1]) is None or _num(r[2]) is None:
                continue
            nic, nacp = r[3], (r[4] if len(r) > 4 else None)
            good = nic is not None and nic >= NIC_MIN and (nacp is None or nacp >= NACP_MIN)
            seen.setdefault(r[0], []).append((t, r[1], r[2], good))
    clean_now = [a for a in aircraft if a.get("degraded") is False and _num(a.get("lat")) is not None
                 and _num(a.get("lon")) is not None]
    for a in aircraft:
        if not a.get("degraded") or a.get("jam") == "gps_lost":
            continue
        obs = sorted(seen.get(a.get("hex"), []))
        if any(o[3] for o in obs):
            a["jam"] = "was_good"
        elif (len(obs) >= ALWAYS_MIN_READINGS and (now - obs[0][0]).total_seconds() / 60 >= ALWAYS_MIN_MIN
              and _haversine_km(obs[0][1], obs[0][2], a["lat"], a["lon"]) >= ALWAYS_MIN_KM
              and any(_haversine_km(c["lat"], c["lon"], a["lat"], a["lon"]) <= ALWAYS_CLEAN_NEAR_KM
                      for c in clean_now)):
            # degradat mereu, deși lângă el sunt acum avioane curate: avionica lui, nu zona
            a["jam"] = "always"
    kinds: dict = {}
    for a in aircraft:
        if a.get("degraded"):
            kinds[a.get("jam") or "degraded"] = kinds.get(a.get("jam") or "degraded", 0) + 1
    return kinds


def counted(a: dict) -> bool:
    """Avion degradat care intră în status (nu avionică necalificată, nu „mereu degradat”)."""
    return bool(a.get("degraded")) and (a.get("jam") or "degraded") in COUNTED_KINDS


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
            try:
                ti, ki = hdr.index("time_tag"), hdr.index("Kp")
                rows = [(r[ti], r[ki]) for r in data[1:]]
            except (ValueError, IndexError, TypeError, KeyError):
                # NOAA a schimbat coloanele sau un rând e scurt: `kp_error`, nu oprirea monitorului
                raise FetchError("produsul Kp are alt format (coloane time_tag/Kp lipsă)") from None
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
    # avioanele degradate „necalificate” (SIL 0, ADS-B v0/v1) sau „mereu degradate” nu intră nici la numărător,
    # nici la numitor: altfel un avion care raportează mereu 0 ar ridica zona (README, „Cum numărăm”)
    excluded = [a for a in aircraft if a.get("degraded") and not counted(a)]
    with_int = [a for a in aircraft if a.get("degraded") is not None and not (a.get("degraded") and not counted(a))]
    bad = [a for a in with_int if a["degraded"]]
    nw, nb = len(with_int), len(bad)
    n_lost_gps = sum(1 for a in bad if a.get("jam") in ("gps_lost", "was_good"))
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
    elif nb >= MIN_WARN_DEGRADED and share_adj > WARN_SHARE:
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

    n_always = sum(1 for a in excluded if a.get("jam") == "always")
    if status == "ok" and n_always >= MIN_ALERT_DEGRADED:
        # multe avioane „mereu degradate” la un loc: poate fi o zonă bruiată persistentă, nu avionica; nu spunem `ok`
        status = "warning"
        reason = f"{n_always} avioane degradate la toate citirile (excluse din pondere): posibilă zonă bruiată persistentă"
        reason_en = f"{n_always} aircraft degraded at every reading (left out of the share): possible persistent jammed area"
    if excluded:
        reason += f"; {len(excluded)} excluse (SIL 0, ADS-B v0/v1 sau mereu degradate: probabil avionica)"
        reason_en += f"; {len(excluded)} excluded (SIL 0, ADS-B v0/v1 or always degraded: likely avionics)"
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
        # condiția de alertă e îndeplinită în citirea asta; `alert` în eveniment cere și persistență (monitor.py)
        "alert_candidate": status == "alert",
        "reason": reason,
        "reason_en": reason_en,
        "kp": kp_val,
        "storm": storm,
        "possible_natural_cause": natural,
        "n_excluded": len(excluded),
        "n_gps_lost": n_lost_gps,
        "kinds": {k: sum(1 for a in aircraft if a.get("degraded") and (a.get("jam") or "degraded") == k)
                  for k in COUNTED_KINDS + EXCLUDED_KINDS},
        "degraded_positions": [{"lat": a["lat"], "lon": a["lon"], "nic": a["nic"], "nac_p": a["nac_p"],
                                "flight": a["flight"], "kind": a.get("jam") or "degraded", "track": a.get("track")} for a in bad],
        "excluded_positions": [{"lat": a["lat"], "lon": a["lon"], "nic": a["nic"], "nac_p": a["nac_p"],
                                "flight": a["flight"], "kind": a.get("jam"), "track": a.get("track")} for a in excluded],
    }


# --- Caracterizarea efectului: unde, cât durează, cât de grav ------------------------------------------
# Din ADS-B vedem EFECTUL asupra receptoarelor GNSS ale avioanelor, nu emițătorul. Tipul bruiajului
# (spot / sweep / barrage, adică forma semnalului în frecvență și timp) cere un senzor radio la sol.
# Zona e un indiciu brut despre unde se termină efectul, NU localizarea sursei. Toate pragurile de mai jos
# sunt euristice declarate, nu calibrate pe istoric.

TYPE_NOTE = {
    "ro": "Tipul de bruiaj (spot/sweep/barrage) cere un senzor la sol: din ADS-B vedem doar efectul asupra "
          "avioanelor, nu semnalul. Zona nu localizează sursa.",
    "en": "The jamming type (spot/sweep/barrage) needs a ground sensor: ADS-B shows only the effect on aircraft, "
          "not the signal. The area does not locate the source.",
}
HISTORY_LOOKBACK_H = 6        # durata și tiparul se caută în ultimele 6 ore de citiri ale locului
RUN_MAX_GAP_MIN = 20          # două citiri degradate mai departe de atât nu mai fac aceeași perioadă
JUMP_MAX_GAP_S = 15 * 60      # salturile se verifică doar față de o citire de cel mult 15 min
JUMP_SPEED_KMH = 1300         # peste orice avion de linie, chiar cu jet stream din spate (~700 kt)
JUMP_MIN_KM = 20              # sub atât, poziția sare din motive banale (latență, receptoare diferite)
GEOM_BARO_MAX_FT = 3000       # alt_geom (GNSS) - alt_baro: de obicei sub ~1 500 ft; peste 3 000 ft e ciudat
ALT_BANDS = ((0, 10000, "<10k ft"), (10000, 25000, "10-25k ft"), (25000, 10 ** 6, "≥25k ft"))
ALT_TREND_DIFF = 0.25         # diferența de pondere între benzi ca să spunem „depinde de altitudine”
SNAPSHOT_MAX = 300
_COMPASS = {"ro": ["N", "NE", "E", "SE", "S", "SV", "V", "NV"], "en": ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]}


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _ptime(t) -> dt.datetime | None:
    if isinstance(t, dt.datetime):
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    if hasattr(t, "to_pydatetime"):  # pandas.Timestamp, fără să importăm pandas
        return _ptime(t.to_pydatetime())
    if isinstance(t, str) and t:
        try:
            return _ptime(dt.datetime.fromisoformat(t.replace("Z", "+00:00")))
        except ValueError:
            return None
    return None


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _bearing(lat1, lon1, lat2, lon2) -> float:
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def _lost(a: dict) -> bool:
    """Poziție GNSS pierdută: NACp 0 (eroare necunoscută) și NIC 0 sau lipsă. Semnătura tipică a bruiajului."""
    return a.get("nac_p") == 0 and a.get("nic") in (0, None)


def pattern(readings, now=None, lookback_h: float = HISTORY_LOOKBACK_H, max_gap_min: float = RUN_MAX_GAP_MIN) -> dict:
    """Durata și tiparul din citirile unui loc: [{time, status}] (evenimente adsb sau eșantioane), în orice ordine.

    O perioadă = citiri `warning`/`alert` fără un `ok` între ele. Doar un `ok` văzut o încheie: lipsa citirilor
    nu spune că efectul s-a oprit. `unknown` nu încheie și nu prelungește. În perioada de acum, `run_since` e
    începutul ultimei porțiuni fără pauze mai lungi de `max_gap_min` (acolo continuitatea e sigură).
    `pattern`: no_history, none, new (prima citire degradată), continuous, continuous_gaps (degradat la fiecare
    citire, dar cu pauze fără citiri), intermittent (mai multe perioade, despărțite de `ok`), ended (ultima
    citire cunoscută e `ok`), stale (ultima citire degradată e mai veche de `max_gap_min` și nu a urmat nimic)."""
    rs = []
    for r in readings or []:
        t = _ptime(r.get("time")) if isinstance(r, dict) else None
        st = r.get("status") if isinstance(r, dict) else None
        if t is not None and st in ("ok", "warning", "alert", "unknown"):
            rs.append((t, st))
    rs.sort(key=lambda x: x[0])
    now = _ptime(now) or (rs[-1][0] if rs else None)
    if now is not None:
        rs = [r for r in rs if now - dt.timedelta(hours=lookback_h) <= r[0] <= now]
    out = {"pattern": "no_history", "window_h": lookback_h, "n_readings_window": len(rs), "n_degraded_window": 0,
           "n_episodes": 0, "since": None, "last_degraded": None, "n_readings": 0, "minutes": None,
           "run_since": None, "run_readings": 0, "gaps": 0, "since_is_window_start": False}
    if not rs:
        return out
    known = [r for r in rs if r[1] != "unknown"]
    episodes, cur = [], None
    for t, st in known:
        if st in ("warning", "alert"):
            if cur is None:
                cur = {"start": t, "last": t, "n": 1, "run_start": t, "run_n": 1, "gaps": 0}
                episodes.append(cur)
            else:
                if (t - cur["last"]).total_seconds() / 60 > max_gap_min:
                    cur["gaps"] += 1
                    cur["run_start"], cur["run_n"] = t, 0
                cur["last"], cur["n"], cur["run_n"] = t, cur["n"] + 1, cur["run_n"] + 1
        else:
            cur = None
    out["n_degraded_window"] = sum(1 for r in known if r[1] in ("warning", "alert"))
    out["n_episodes"] = len(episodes)
    if not episodes:
        out["pattern"] = "none"
        return out
    ep = episodes[-1]
    if known[-1][1] == "ok":
        out["pattern"] = "ended"
    elif (now - ep["last"]).total_seconds() / 60 > max_gap_min:
        out["pattern"] = "stale"
    elif len(episodes) >= 2:
        out["pattern"] = "intermittent"
    elif ep["n"] == 1:
        out["pattern"] = "new"
    else:
        out["pattern"] = "continuous_gaps" if ep["gaps"] else "continuous"
    out.update(since=_iso(ep["start"]), last_degraded=_iso(ep["last"]), n_readings=ep["n"],
               minutes=round((ep["last"] - ep["start"]).total_seconds() / 60),
               run_since=_iso(ep["run_start"]), run_readings=ep["run_n"], gaps=ep["gaps"],
               since_is_window_start=ep["start"] == rs[0][0] and ep["n"] > 1)
    return out


def _zone(bad: list[dict], clean: list[dict], center) -> dict | None:
    """Centrul ponderat al avioanelor degradate (poziție pierdută = 1, ușor degradat = 0,5), raza care le cuprinde,
    aria și comparația cu avioanele curate. Cere cel puțin 2 avioane degradate."""
    pts = [(a["lat"], a["lon"], 1.0 if _lost(a) else 0.5) for a in bad
           if _num(a.get("lat")) is not None and _num(a.get("lon")) is not None]
    if len(pts) < 2:
        return None
    w = sum(p[2] for p in pts)
    clat, clon = sum(p[0] * p[2] for p in pts) / w, sum(p[1] * p[2] for p in pts) / w
    dist = [_haversine_km(clat, clon, p[0], p[1]) for p in pts]
    radius = round(max(max(dist), 5.0))
    cd = sorted(_haversine_km(clat, clon, a["lat"], a["lon"]) for a in clean
                if _num(a.get("lat")) is not None and _num(a.get("lon")) is not None)
    inside = sum(1 for d in cd if d <= radius)
    outside = [d for d in cd if d > radius]
    # compactă: în cerc sunt cel puțin tot atâtea avioane degradate cât curate; altfel avioane degradate răzlețe
    z = {"compact": len(pts) >= inside, "lat": round(clat, 3), "lon": round(clon, 3), "radius_km": radius, "area_km2": round(math.pi * radius ** 2, -2 if radius >= 20 else 0),
         "n_degraded": len(pts), "n_clean_inside": inside,
         "share_inside": round(len(pts) / (len(pts) + inside), 3),
         "nearest_clean_outside_km": round(outside[0]) if outside else None,
         "median_degraded_km": round(sorted(dist)[len(dist) // 2])}
    if center is not None:
        z["from_site_km"] = round(_haversine_km(center[0], center[1], clat, clon))
        z["from_site_bearing_deg"] = round(_bearing(center[0], center[1], clat, clon))
    return z


def _altitude(with_int: list[dict]) -> dict | None:
    bands = []
    for lo, hi, name in ALT_BANDS:
        sub = [a for a in with_int if _num(a.get("alt_baro")) is not None and lo <= a["alt_baro"] < hi]
        if sub:
            nb = sum(1 for a in sub if a["degraded"])
            bands.append({"band": name, "n": len(sub), "n_degraded": nb, "share": round(nb / len(sub), 3)})
    if not bands:
        return None
    usable = [b for b in bands if b["n"] >= 2]
    trend = None
    if len(usable) >= 2 and any(b["n_degraded"] for b in usable):
        diff = usable[0]["share"] - usable[-1]["share"]
        trend = "low_more" if diff >= ALT_TREND_DIFF else "high_more" if diff <= -ALT_TREND_DIFF else "flat"
    return {"bands": bands, "trend": trend}


def _spoof_cues(with_int: list[dict], prev: dict | None, now: dt.datetime) -> dict:
    """Indicii de falsificare la avioanele cu NIC bun (≥ NIC_MIN): salturi de poziție față de citirea anterioară
    și altitudine GNSS (alt_geom) incoerentă cu cea barometrică. Euristică declarată, nu dovadă."""
    good = [a for a in with_int if a.get("nic") is not None and a["nic"] >= NIC_MIN]
    jumps, checked, gap_s = [], False, None
    pt = _ptime(prev.get("time")) if isinstance(prev, dict) else None
    if pt is not None:
        gap_s = (now - pt).total_seconds()
        if 0 < gap_s <= JUMP_MAX_GAP_S:
            checked = True
            old = {r[0]: r for r in prev.get("ac") or [] if isinstance(r, list) and len(r) >= 3 and r[0]}
            for a in good:
                o = old.get(a.get("hex"))
                if not o or _num(o[1]) is None or _num(o[2]) is None:
                    continue
                km = _haversine_km(o[1], o[2], a["lat"], a["lon"])
                kmh = km / (gap_s / 3600)
                if km > JUMP_MIN_KM and kmh > JUMP_SPEED_KMH:
                    jumps.append({"flight": a.get("flight") or a.get("hex"), "km": round(km), "kmh": round(kmh),
                                  "nic": a["nic"], "lat": a["lat"], "lon": a["lon"]})
    alt = []
    for a in good:
        g, b = _num(a.get("alt_geom")), _num(a.get("alt_baro"))
        if g is not None and b is not None and abs(g - b) > GEOM_BARO_MAX_FT:
            alt.append({"flight": a.get("flight") or a.get("hex"), "alt_geom": g, "alt_baro": b,
                        "diff_ft": round(g - b), "nic": a["nic"]})
    n = len({x["flight"] for x in jumps} | {x["flight"] for x in alt})
    return {"jumps_checked": checked, "prev_gap_s": round(gap_s) if gap_s is not None else None,
            "position_jumps": jumps[:10], "alt_mismatch": alt[:10], "n_aircraft": n}


def characterize(aircraft: list[dict], history=None, *, kp: dict | None = None, now=None, center=None,
                 prev: dict | None = None) -> dict:
    """Caracterizarea efectului GNSS văzut din avioane: zona, intensitatea, durata și tiparul, indiciul
    bruiaj/falsificare, Kp. Nu spune tipul bruiajului și nu localizează sursa (vezi TYPE_NOTE).

    `history`: citirile anterioare ale locului ([{time, status, details?}], de ex. liniile din adsb.jsonl), fără
    citirea de acum. `center`: (lat, lon) ale locului, pentru distanța și direcția zonei. `prev`: instantaneul
    citirii anterioare ({time, ac: [[hex, lat, lon, nic], ...]}); lipsă, se ia din ultima citire din `history`
    care îl are (`details.characterization.snapshot`)."""
    now = _ptime(now) or dt.datetime.now(dt.timezone.utc)
    hist = [h for h in (history or []) if isinstance(h, dict)]
    kinds = mark_history(aircraft, snapshots_from(hist) + ([prev] if isinstance(prev, dict) else []), now)
    s = summarize(aircraft, kp)
    all_int = [a for a in aircraft if a.get("degraded") is not None]
    with_int = [a for a in all_int if not (a["degraded"] and not counted(a))]  # fără cele excluse (summarize)
    bad = [a for a in with_int if a["degraded"]]
    clean = [a for a in with_int if not a["degraded"]]
    n_lost = sum(1 for a in bad if _lost(a))
    n_int_only = sum(1 for a in bad if not _lost(a) and (a.get("nac_p") or 0) >= NACP_MIN)
    nics = sorted(a["nic"] for a in bad if a.get("nic") is not None)
    nacps = sorted(a["nac_p"] for a in bad if a.get("nac_p") is not None)
    lost_at = [{"flight": a.get("flight") or a.get("hex"), "lat": a["gps_ok_lat"], "lon": a["gps_ok_lon"],
                "before": a["gps_ok_before"]} for a in bad
               if a.get("jam") == "gps_lost" and _num(a.get("gps_ok_lat")) is not None and _num(a.get("gps_ok_lon")) is not None]
    if prev is None:
        for h in reversed(hist):
            snap = ((h.get("details") or {}).get("characterization") or {}).get("snapshot")
            if isinstance(snap, dict):
                prev = snap
                break
    spoof = _spoof_cues(all_int, prev, now)
    nb = len(bad)
    if spoof["n_aircraft"] and n_lost >= 2:
        hint = "mixed"
    elif spoof["n_aircraft"]:
        hint = "possible_spoofing"
    elif nb >= 2 and n_lost >= max(2, (nb + 1) // 2):
        hint = "jamming"
    elif nb:
        hint = "inconclusive"
    else:
        hint = "none"
    level = ("none" if not nb else "lost" if n_lost == nb else "mixed" if n_lost else "mild")
    return {
        "method": "heuristic",
        "status": s["status"],
        "time": _iso(now),
        "zone": _zone(bad, clean, center),
        "intensity": {"n_with_integrity": len(with_int), "n_degraded": nb, "share_degraded": s["share_degraded"],
                      "n_lost": n_lost, "n_integrity_only": n_int_only, "n_mild": nb - n_lost - n_int_only,
                      "level": level, "nic_min": nics[0] if nics else None,
                      # cum am numărat: pierdut GPS (readsb) sau bun înainte (istoric) față de degradat acum fără
                      # alt indiciu; excluse: avionică necalificată (SIL 0, v0/v1) și „mereu degradate”
                      "n_gps_lost": kinds.get("gps_lost", 0), "n_was_good": kinds.get("was_good", 0),
                      "n_degraded_only_now": kinds.get("degraded", 0),
                      "n_excluded_avionics": kinds.get("avionics", 0), "n_excluded_always": kinds.get("always", 0),
                      "gps_lost_at": lost_at[:10],
                      "nic_median": nics[len(nics) // 2] if nics else None,
                      "nacp_median": nacps[len(nacps) // 2] if nacps else None,
                      "altitude": _altitude(with_int)},
        "duration": pattern(hist + [{"time": _iso(now), "status": s["status"]}], now),
        "spoofing": spoof,
        "hint": hint,
        "natural": {"kp": s["kp"], "storm": s["storm"], "possible_natural_cause": s["possible_natural_cause"]},
        "type_known": False,
        "type_note": TYPE_NOTE["ro"], "type_note_en": TYPE_NOTE["en"],
        "snapshot": {"time": _iso(now),
                     "ac": [[a["hex"], round(a["lat"], 4), round(a["lon"], 4), a.get("nic"), a.get("nac_p")]
                            for a in all_int if a.get("hex")][:SNAPSHOT_MAX]},
    }


def _pl(n, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _hm(iso: str | None) -> str:
    return iso[11:16] if isinstance(iso, str) and len(iso) >= 16 else "–"


def describe(c: dict | None, lang: str = "ro") -> dict:
    """Textele scurte ale caracterizării, în română sau engleză: {lines: [{key, label, text}], brief, type_note}.
    Primește ieșirea lui characterize() (sau `details.characterization` dintr-un eveniment)."""
    en = lang == "en"
    c = c if isinstance(c, dict) else {}
    lines = []

    def add(key, ro_label, en_label, ro, en_text):
        lines.append({"key": key, "label": en_label if en else ro_label, "text": en_text if en else ro})

    it = c.get("intensity") or {}
    nb, nw = it.get("n_degraded") or 0, it.get("n_with_integrity") or 0
    z = c.get("zone")
    if z:
        where_ro = where_en = ""
        if z.get("from_site_km") is not None:
            k = int(((z.get("from_site_bearing_deg") or 0) + 22.5) // 45) % 8
            where_ro = f", la {z['from_site_km']} km {_COMPASS['ro'][k]} de loc"
            where_en = f", {z['from_site_km']} km {_COMPASS['en'][k]} of the site"
        out_ro = (f"; cel mai apropiat avion curat din afară, la {z['nearest_clean_outside_km']} km de centru"
                  if z.get("nearest_clean_outside_km") is not None else "")
        out_en = (f"; nearest clean aircraft outside it at {z['nearest_clean_outside_km']} km from the centre"
                  if z.get("nearest_clean_outside_km") is not None else "")
        area_en = f"{int(z['area_km2']):,d}"
        area_ro = area_en.replace(",", " ")
        add("zone", "Zona", "Area",
            f"centrul avioanelor degradate la {z['lat']:.2f}° N {z['lon']:.2f}° E{where_ro}; raza ~{z['radius_km']} km "
            f"(~{area_ro} km²) cuprinde {z['n_degraded']} avioane degradate și {z['n_clean_inside']} "
            f"{'curat' if z['n_clean_inside'] == 1 else 'curate'}{out_ro}. "
            + ("Arată unde se termină efectul, nu unde e sursa." if z.get("compact", True) else
             "Zonă difuză: în cerc sunt mai multe avioane curate decât degradate, deci avioane degradate răzlețe, "
             "nu o zonă compactă."),
            f"centre of the degraded aircraft at {z['lat']:.2f}° N {z['lon']:.2f}° E{where_en}; a ~{z['radius_km']} km "
            f"radius (~{area_en} km²) holds {z['n_degraded']} degraded and {z['n_clean_inside']} clean aircraft{out_en}. "
            + ("It shows where the effect ends, not where the source is." if z.get("compact", True) else
             "Diffuse: the circle holds more clean than degraded aircraft, so scattered degraded aircraft, "
             "not a compact area."))
    elif nb == 1:
        add("zone", "Zona", "Area", "un singur avion degradat: fără zonă (poate fi avionica lui)",
            "a single degraded aircraft: no area (could be its avionics)")
    elif it:
        add("zone", "Zona", "Area", "niciun avion degradat: fără zonă afectată", "no degraded aircraft: no affected area")

    if it:
        share = it.get("share_degraded")
        pct = f" ({100 * share:.0f}%)" if isinstance(share, (int, float)) else ""
        ro = f"{nb} din {_pl(nw, 'avion', 'avioane')}{pct}"
        en_t = f"{nb} of {nw} aircraft{pct}"
        if nb:
            ro += (f": {_pl(it.get('n_lost', 0), 'avion', 'avioane')} cu poziția GNSS pierdută (NIC/NACp 0), {_pl(it.get('n_mild', 0), 'ușor degradat', 'ușor degradate')}"
                   + (f", {it['n_integrity_only']} doar fără rază de integritate (NACp bun)" if it.get("n_integrity_only") else ""))
            en_t += (f": {it.get('n_lost', 0)} with GNSS position lost (NIC/NACp 0), {it.get('n_mild', 0)} mildly degraded"
                     + (f", {it['n_integrity_only']} only missing the integrity radius (good NACp)" if it.get("n_integrity_only") else ""))
        alt = it.get("altitude") or {}
        if len(alt.get("bands") or []) >= 2 and nb:  # o singură bandă nu spune nimic despre altitudine
            b = ", ".join(f"{x['band']} {x['n_degraded']}/{x['n']}" for x in alt["bands"])
            tr_ro = {"low_more": "; mai afectate jos", "high_more": "; mai afectate sus", "flat": "; fără diferență clară"}
            tr_en = {"low_more": "; lower aircraft more affected", "high_more": "; higher aircraft more affected",
                     "flat": "; no clear difference"}
            ro += f". Pe altitudini: {b}{tr_ro.get(alt.get('trend'), '')}"
            en_t += f". By altitude: {b}{tr_en.get(alt.get('trend'), '')}"
        add("intensity", "Intensitatea", "Intensity", ro, en_t)
        g, w, o = it.get("n_gps_lost", 0), it.get("n_was_good", 0), it.get("n_degraded_only_now", 0)
        xa, xw = it.get("n_excluded_avionics", 0), it.get("n_excluded_always", 0)
        if nb or xa or xw:
            la = it.get("gps_lost_at") or []
            at_ro = (f"; ultima poziție GPS bună: {la[0]['flight']} la {la[0]['lat']:.2f}° N {la[0]['lon']:.2f}° E"
                     if la else "")
            at_en = (f"; last good GPS position: {la[0]['flight']} at {la[0]['lat']:.2f}° N {la[0]['lon']:.2f}° E"
                     if la else "")
            add("counting", "Cum numărăm", "How we count",
                f"numărate {nb}: {g} cu GPS bun pierdut acum (semnalat de adsb.lol), {_pl(w, 'bun', 'bune')} la o citire "
                f"anterioară, {_pl(o, 'degradat', 'degradate')} acum fără istoric. Excluse: {xa} cu sursă GNSS necalificată "
                f"(SIL 0 sau ADS-B v0/v1, raportează des 0 oricum), {_pl(xw, 'degradat', 'degradate')} la toate citirile "
                f"din ultimele ore (probabil avionica){at_ro}",
                f"counted {nb}: {g} lost a good GPS now (flagged by adsb.lol), {w} good at an earlier reading, "
                f"{o} degraded now with no history. Excluded: {xa} with an unqualified GNSS source (SIL 0 or ADS-B "
                f"v0/v1, often report 0 anyway), {xw} degraded at every reading of the last hours (likely avionics){at_en}")

    d = c.get("duration") or {}
    p = d.get("pattern")
    if p:
        at_least_ro = "cel puțin " if d.get("since_is_window_start") else ""
        at_least_en = "at least " if d.get("since_is_window_start") else ""
        wh = d.get("window_h", HISTORY_LOOKBACK_H)
        txt = {
            "no_history": ("fără istoric: o singură citire", "no history: a single reading"),
            "none": (f"nicio citire degradată în ultimele {wh:g} h", f"no degraded reading in the last {wh:g} h"),
            "new": (f"prima citire degradată, la {_hm(d.get('since'))} UTC: durata se vede de la citirea următoare",
                    f"first degraded reading, at {_hm(d.get('since'))} UTC: duration shows from the next reading"),
            "continuous": (f"continuu {at_least_ro}din {_hm(d.get('since'))} UTC: {d.get('n_readings')} citiri la rând, "
                           f"{d.get('minutes')} min",
                           f"continuous {at_least_en}since {_hm(d.get('since'))} UTC: {d.get('n_readings')} readings in a row, "
                           f"{d.get('minutes')} min"),
            "continuous_gaps": (f"degradat la fiecare citire {at_least_ro}din {_hm(d.get('since'))} UTC "
                                f"({_pl(d.get('n_readings'), 'citire', 'citiri')}), dar cu {_pl(d.get('gaps'), 'pauză', 'pauze')} fără citiri; continuu sigur "
                                f"din {_hm(d.get('run_since'))} UTC ({_pl(d.get('run_readings'), 'citire', 'citiri')})",
                                f"degraded at every reading {at_least_en}since {_hm(d.get('since'))} UTC "
                                f"({_pl(d.get('n_readings'), 'reading', 'readings')}), with {_pl(d.get('gaps'), 'gap', 'gaps')} without readings; surely "
                                f"continuous since {_hm(d.get('run_since'))} UTC ({_pl(d.get('run_readings'), 'reading', 'readings')})"),
            "stale": (f"ultima citire degradată la {_hm(d.get('last_degraded'))} UTC; de atunci fără citiri",
                      f"last degraded reading at {_hm(d.get('last_degraded'))} UTC; no readings since"),
            "intermittent": (f"intermitent: {_pl(d.get('n_episodes'), 'perioadă', 'perioade')} în ultimele {wh:g} h; cea de acum din "
                             f"{_hm(d.get('since'))} UTC, {_pl(d.get('n_readings'), 'citire', 'citiri')}",
                             f"intermittent: {d.get('n_episodes')} periods in the last {wh:g} h; the current one since "
                             f"{_hm(d.get('since'))} UTC, {d.get('n_readings')} readings"),
            "ended": (f"oprit (citirea următoare a fost normală): ultima citire degradată la {_hm(d.get('last_degraded'))} UTC "
                      f"({_pl(d.get('n_readings'), 'citire', 'citiri')}, {_pl(d.get('n_episodes'), 'perioadă', 'perioade')} în {wh:g} h)",
                      f"stopped (the next reading was normal): last degraded reading at {_hm(d.get('last_degraded'))} UTC "
                      f"({_pl(d.get('n_readings'), 'reading', 'readings')}, {_pl(d.get('n_episodes'), 'period', 'periods')} in {wh:g} h)"),
        }.get(p)
        if txt:
            add("duration", "Durata", "Duration", txt[0], txt[1])

    h = c.get("hint")
    sp = c.get("spoofing") or {}
    if h:
        js, am = sp.get("position_jumps") or [], sp.get("alt_mismatch") or []
        cue_ro = ", ".join(([f"{_pl(len(js), 'salt', 'salturi')} de poziție (până la {max(x['km'] for x in js)} km)"] if js else [])
                           + ([f"{len(am)} cu altitudinea GNSS diferită de cea barometrică cu peste {GEOM_BARO_MAX_FT} ft"] if am else []))
        cue_en = ", ".join(([f"{_pl(len(js), 'position jump', 'position jumps')} (up to {max(x['km'] for x in js)} km)"] if js else [])
                           + ([f"{len(am)} with GNSS altitude off the barometric one by over {GEOM_BARO_MAX_FT} ft"] if am else []))
        txt = {
            "jamming": (f"compatibil cu bruiajul: NIC/NACp prăbușite la {it.get('n_lost')} din {nb} avioane degradate",
                        f"consistent with jamming: NIC/NACp collapsed on {it.get('n_lost')} of {nb} degraded aircraft"),
            "possible_spoofing": (f"posibilă falsificare: avioane cu NIC bun, dar {cue_ro}",
                                  f"possible spoofing: aircraft with good NIC, but {cue_en}"),
            "mixed": (f"amestec: {it.get('n_lost')} avioane cu NIC/NACp 0 (bruiaj) și indicii de falsificare: {cue_ro}",
                      f"mixed: {it.get('n_lost')} aircraft at NIC/NACp 0 (jamming) and spoofing cues: {cue_en}"),
            "inconclusive": ("neconcludent: degradare ușoară sau la prea puține avioane",
                             "inconclusive: mild degradation or too few aircraft"),
            "none": ("fără indicii de bruiaj sau falsificare", "no jamming or spoofing cues"),
        }[h]
        ro, en_t = txt
        if not sp.get("jumps_checked"):
            ro += "; salturile de poziție nu au fost verificate (fără citire anterioară apropiată)"
            en_t += "; position jumps not checked (no recent previous reading)"
        add("hint", "Bruiaj sau falsificare", "Jamming or spoofing", ro + ". Euristică, nu dovadă.",
            en_t + ". A heuristic, not proof.")

    nat = c.get("natural") or {}
    if "natural" in c:
        kpv = nat.get("kp")
        if kpv is None:
            add("kp", "Kp", "Kp", "indisponibil (NOAA)", "unavailable (NOAA)")
        elif nat.get("possible_natural_cause"):
            add("kp", "Kp", "Kp", f"{kpv:g}: furtună geomagnetică, cauză posibil naturală; starea nu scade",
                f"{kpv:g}: geomagnetic storm, possibly natural cause; the status is not lowered")
        else:
            add("kp", "Kp", "Kp", f"{kpv:g}: " + ("furtună geomagnetică" if nat.get("storm") else "fără furtună geomagnetică"),
                f"{kpv:g}: " + ("geomagnetic storm" if nat.get("storm") else "no geomagnetic storm"))

    brief = []
    if z and not z.get("compact", True):
        brief.append("scattered aircraft, no compact area" if en else "avioane răzlețe, fără zonă compactă")
    elif z:
        k = int(((z.get("from_site_bearing_deg") or 0) + 22.5) // 45) % 8
        dirn = _COMPASS["en" if en else "ro"][k]
        brief.append(f"{'area' if en else 'zona'} ~{z['radius_km']} km"
                     + (f" {'at' if en else 'la'} {z['from_site_km']} km {dirn}" if z.get("from_site_km") is not None else ""))
    if p in ("continuous", "continuous_gaps", "intermittent", "new"):
        brief.append({"continuous": f"{'continuous since' if en else 'continuu din'} {_hm(d.get('since'))}",
                      "continuous_gaps": f"{'since' if en else 'din'} {_hm(d.get('since'))}"
                                         f"{', with gaps' if en else ', cu pauze'}",
                      "intermittent": f"{'intermittent' if en else 'intermitent'} ({d.get('n_episodes')})",
                      "new": f"{'since' if en else 'din'} {_hm(d.get('since'))}"}[p])
    if nb:
        brief.append(f"{it.get('n_lost')}/{nw} " + ("lost GNSS" if en else "cu GNSS pierdut"))
    if h in ("jamming", "possible_spoofing", "mixed"):
        brief.append({"jamming": "consistent with jamming" if en else "compatibil cu bruiajul",
                      "possible_spoofing": "possible spoofing" if en else "posibilă falsificare",
                      "mixed": "jamming + spoofing cues" if en else "bruiaj + indicii de falsificare"}[h])
    return {"lines": lines, "brief": " · ".join(brief), "type_note": TYPE_NOTE["en" if en else "ro"]}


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
