"""TrueSignal Watch: urmarirea unei tinte in timp (o nava, un punct sau o zona, cutia de teren).

Apelurile externe (Global Fishing Watch, adsb.lol, NOAA) se fac DOAR aici, pe server, cu cache scurt si timeout.
Browserul vede doar /api/watch/*: tokenul GFW nu iese din acest proces si nu apare in raspunsuri sau in erori.
Logica verdictului ramane in verdict.py; aici doar adunam semnalele unei tinte, nu dam verdicte noi.

  vessel  GFW API v3: /v3/vessels/search (identitatea), POST /v3/events (port visits, AIS gaps, loitering,
          encounters). Traseul e cel al pozitiilor din evenimente: raportul 4Wings pe vessel_id (singura cale
          documentata spre pozitiile AIS ale unei nave) raspunde 404 „temporarily unavailable” (verificat 28.11.2026).
  point   adsb/adsb.py (fetch_point, fetch_kp, summarize) + evenimentele locale din raza + navele fara AIS.
  site    evenimentele kineis si cams ale locului: seriile senzorilor, raportul CAMS, semnatura HMAC, repetarile.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

# ---------- adsb/adsb.py (scris de modulul adsb; il importam prin sys.path, fara copie) ----------
try:
    sys.path.insert(0, str(REPO / "adsb"))
    import adsb as ADSB  # noqa: E402
    ADSB_STUB = False
except ImportError:  # modulul lipseste: aceeasi interfata, fara retea, spune ce lipseste
    ADSB_STUB = True

    class ADSB:  # type: ignore[no-redef]
        MAX_RADIUS_NM = 250
        ATTRIBUTION_ADSB = ATTRIBUTION_KP = ""

        class FetchError(Exception):
            status = None

        @staticmethod
        def fetch_point(lat, lon, radius_nm, timeout=10):
            raise ADSB.FetchError("adsb/adsb.py missing")

        @staticmethod
        def fetch_kp(timeout=10):
            raise ADSB.FetchError("adsb/adsb.py missing")

        @staticmethod
        def summarize(aircraft, kp):
            return {"n_aircraft": len(aircraft), "n_with_integrity": 0, "n_degraded": 0, "status": "unknown",
                    "reason": "adsb/adsb.py lipseste", "reason_en": "adsb/adsb.py missing", "kp": None}
finally:
    if sys.path and sys.path[0] == str(REPO / "adsb"):
        sys.path.pop(0)

GFW_API = "https://gateway.api.globalfishingwatch.org"
USER_AGENT = "TrueSignal-dashboard/0.1"  # Cloudflare-ul GFW refuza User-Agent-ul implicit al urllib (1010)
IDENTITY_DS = "public-global-vessel-identity:latest"
EVENT_DS = {
    "port_visit": "public-global-port-visits-events:latest",
    "gap": "public-global-gaps-events:latest",
    "loitering": "public-global-loitering-events:latest",
    "encounter": "public-global-encounters-events:latest",
}
GFW_ATTRIBUTION = "Powered by Global Fishing Watch. https://globalfishingwatch.org"
GFW_TIMEOUT = 20
GFW_TTL = 600          # datele GFW intarzie zile; 10 min de cache nu ascund nimic
ERR_TTL = 30           # o eroare se repeta cel mult o data la 30 s
ADSB_TTL = 20
KP_TTL = 600
MAX_RADIUS_NM = min(250, getattr(ADSB, "MAX_RADIUS_NM", 250))
DEFAULT_RADIUS_NM = 150
DAYS = (7, 30, 90)
DEFAULT_DAYS = 30
NEAR_NM = 10           # o nava fara AIS la cel mult 10 NM de un punct al traseului e „langa traseu”
DARK_DAYS = 14         # treceri Sentinel-1 luate in seama pe punct
HISTORY_MAX = 720      # esantioane ADS-B tinute in memorie pe punct (≈ 6 h la 30 s)
EARTH_NM = 3440.065


class BadParam(ValueError):
    """Parametru invalid: `code` e cheia mesajului (w_bad_<code>)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


# ---------- validare ----------
MMSI_RE = re.compile(r"^\d{9}$")
IMO_RE = re.compile(r"^(?:imo\s*)?(\d{7})$", re.I)
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .'&/-]{2,39}$")
GFW_ID_RE = re.compile(r"^[0-9a-f]{9}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def parse_vessel_query(q: str | None) -> tuple[str, str]:
    """(fel, valoare): MMSI (9 cifre), IMO (7 cifre, cu sau fara „IMO”) sau nume (3–40 caractere)."""
    q = (q or "").strip()
    if not q:
        raise BadParam("vessel_empty")
    if q.isdigit():
        if MMSI_RE.match(q):
            return "mmsi", q
        if len(q) == 7:
            return "imo", q
        raise BadParam("vessel_digits")
    m = IMO_RE.match(q)
    if m:
        return "imo", m.group(1)
    if NAME_RE.match(q):
        return "name", re.sub(r"\s+", " ", q).upper()
    raise BadParam("vessel_name")


def parse_gfw_id(s: str | None) -> str | None:
    if s in (None, ""):
        return None
    if not GFW_ID_RE.match(s):
        raise BadParam("vessel_id")
    return s


def _num(s, lo: float, hi: float, code: str, default: float | None = None) -> float:
    if s in (None, ""):
        if default is None:
            raise BadParam(code)
        return default
    try:
        v = float(s)
    except (TypeError, ValueError):
        raise BadParam(code) from None
    if not math.isfinite(v) or not lo <= v <= hi:
        raise BadParam(code)
    return v


def parse_point(lat, lon, r) -> tuple[float, float, float]:
    """Coordonate in limite, raza in NM intre 1 si MAX_RADIUS_NM (fara valoare: 150)."""
    return (round(_num(lat, -90, 90, "lat"), 5), round(_num(lon, -180, 180, "lon"), 5),
            round(_num(r, 1, MAX_RADIUS_NM, "radius", DEFAULT_RADIUS_NM), 1))


def parse_days(d) -> int:
    try:
        v = int(d) if d not in (None, "") else DEFAULT_DAYS
    except ValueError:
        raise BadParam("days") from None
    if v not in DAYS:
        raise BadParam("days")
    return v


# ---------- geometrie si timp ----------
def _track(v):
    """Directia de zbor (grade de la nord, 0-360) sau None: doar un numar finit, ca pagina sa nu primeasca altceva."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return round(x % 360, 1) if math.isfinite(x) else None


def dist_nm(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_NM * math.asin(min(1.0, math.sqrt(a)))


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_t(s) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def _f(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


# ---------- cache (o cerere externa pe cheie odata; erorile se tin scurt) ----------
CACHE_MAX = 300  # chei in cache (puncte, nave); peste, se scot cele expirate si cele mai vechi


class Cache:
    def __init__(self):
        self._d: dict = {}
        self._lock = threading.Lock()
        self._keys: dict = {}

    def get(self, key, ttl: float, fn):
        now = time.monotonic()
        hit = self._d.get(key)
        if hit and hit[0] > now:
            return hit[1], True
        with self._lock:
            klock = self._keys.setdefault(key, threading.Lock())
        with klock:  # doua cereri simultane pentru aceeasi cheie fac un singur apel extern
            hit = self._d.get(key)
            if hit and hit[0] > time.monotonic():
                return hit[1], True
            try:
                val = fn()
            except Exception as e:
                self._d[key] = (time.monotonic() + ERR_TTL, e)
                raise
            self._d[key] = (time.monotonic() + ttl, val)
            self._trim()
            return val, False

    def _trim(self):
        """Cel mult CACHE_MAX chei: intai cele expirate, apoi cele mai vechi (o pagina straina nu umple memoria)."""
        if len(self._d) <= CACHE_MAX:
            return
        with self._lock:
            now = time.monotonic()
            for k in [k for k, (exp, _) in list(self._d.items()) if exp <= now]:
                self._d.pop(k, None)
                self._keys.pop(k, None)
            for k in list(self._d)[:max(len(self._d) - CACHE_MAX, 0)]:
                self._d.pop(k, None)
                self._keys.pop(k, None)

    def clear(self):
        self._d.clear()


CACHE = Cache()


def cached(key, ttl, fn):
    """Valoarea din cache; o eroare tinuta in cache se ridica din nou."""
    val, hit = CACHE.get(key, ttl, fn)
    if isinstance(val, Exception):
        raise val
    return val, hit


# ---------- GFW ----------
class GfwError(Exception):
    """Eroare GFW cu `code` (w_err_<code>) si un text scurt, fara token."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(detail or code)
        self.code, self.detail = code, detail


def gfw_token() -> str | None:
    tok = os.environ.get("GFW_API_TOKEN", "").strip()
    if not tok:
        env = REPO / ".env"
        try:
            for line in env.read_text(encoding="utf-8").splitlines():
                k, _, v = line.partition("=")
                if k.strip() == "GFW_API_TOKEN":
                    tok = v.strip().strip('"').strip("'")
        except OSError:
            pass
    return tok or None


def http_json(method: str, url: str, body=None, headers=None, timeout: float = GFW_TIMEOUT):
    """(status, JSON) sau (status, text scurt). Inlocuita in teste: fara retea."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                                          "Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        raw = e.read()[:2000]
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode("utf-8", "replace")[:200]


def _gfw(method: str, path: str, body=None):
    tok = gfw_token()
    if not tok:
        raise GfwError("no_token")
    try:
        status, j = http_json(method, GFW_API + path, body, {"Authorization": f"Bearer {tok}"})
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise GfwError("network", type(e).__name__) from None
    except ValueError:
        raise GfwError("bad_response") from None
    if status in (200, 201) and isinstance(j, dict):
        return j
    detail = ""
    if isinstance(j, dict):
        msgs = j.get("messages") or []
        detail = (msgs[0].get("detail") if msgs and isinstance(msgs[0], dict) else None) or j.get("message") or j.get("error") or ""
    elif isinstance(j, str):
        detail = j
    detail = str(detail).replace(tok, "***")[:200]
    code = {401: "auth", 403: "auth", 404: "not_found_api", 422: "bad_request", 429: "rate_limit"}.get(status, "http")
    raise GfwError(code, f"HTTP {status}" + (f": {detail}" if detail else ""))


def _identity(entry: dict) -> dict | None:
    """O intrare din vessels/search: identitatea cea mai recenta, plus toate id-urile AIS ale navei."""
    sri = entry.get("selfReportedInfo") or []
    if isinstance(sri, dict):
        sri = [sri]
    sri = [s for s in sri if isinstance(s, dict) and s.get("id")]
    if not sri:
        return None
    sri.sort(key=lambda s: s.get("transmissionDateTo") or "", reverse=True)
    top = sri[0]
    shiptype = None
    for c in entry.get("combinedSourcesInfo") or []:
        for st in (c.get("shiptypes") or [])[-1:]:
            shiptype = st.get("name")
    reg = (entry.get("registryInfo") or [{}])[0] if entry.get("registryInfo") else {}
    return {"id": top["id"], "ids": [s["id"] for s in sri][:10], "name": top.get("shipname"),
            "mmsi": top.get("ssvid"), "imo": top.get("imo") or reg.get("imo"), "callsign": top.get("callsign"),
            "flag": top.get("flag"), "type": (shiptype or "").lower() or None,
            "length_m": reg.get("lengthM"), "tonnage_gt": reg.get("tonnageGt"),
            "first": top.get("transmissionDateFrom"), "last": top.get("transmissionDateTo"),
            "n_identities": len(sri)}


def gfw_search(kind: str, value: str) -> list[dict]:
    def go():
        q = urllib.parse.urlencode({"query": value, "datasets[0]": IDENTITY_DS, "limit": 20})
        j = _gfw("GET", "/v3/vessels/search?" + q)
        out = [i for i in (_identity(e) for e in j.get("entries") or [] if isinstance(e, dict)) if i]
        if kind == "mmsi":
            out = [i for i in out if i["mmsi"] == value]
        elif kind == "imo":
            out = [i for i in out if i["imo"] == value]
        out.sort(key=lambda i: i["last"] or "", reverse=True)
        return out[:12]
    return cached(("search", kind, value), GFW_TTL, go)[0]


def gfw_vessel(vid: str) -> dict:
    def go():
        j = _gfw("GET", f"/v3/vessels/{vid}?" + urllib.parse.urlencode({"dataset": IDENTITY_DS}))
        ident = _identity(j)
        if not ident:
            raise GfwError("not_found")
        return ident
    return cached(("vessel", vid), GFW_TTL, go)[0]


def _pos(d) -> tuple[float, float] | None:
    if isinstance(d, dict):
        la, lo = _f(d.get("lat")), _f(d.get("lon"))
        if la is not None and lo is not None:
            return la, lo
    return None


def norm_event(e: dict) -> dict | None:
    """Un eveniment GFW, redus la ce desenam. Pozitiile: centrul evenimentului si, unde exista, capetele lui."""
    typ = e.get("type")
    if typ not in EVENT_DS or not e.get("start"):
        return None
    p = _pos(e.get("position"))
    out = {"id": e.get("id"), "type": typ, "start": e["start"][:19] + "Z", "end": (e.get("end") or "")[:19] + "Z" if e.get("end") else None,
           "lat": p[0] if p else None, "lon": p[1] if p else None,
           "shore_km": (e.get("distances") or {}).get("startDistanceFromShoreKm")}
    s, en = parse_t(out["start"]), parse_t(out["end"])
    out["hours"] = round((en - s).total_seconds() / 3600, 1) if s and en else None
    if typ == "port_visit":
        pv = e.get("port_visit") or {}
        a, b = pv.get("startAnchorage") or {}, pv.get("endAnchorage") or {}
        out.update(port=(b.get("topDestination") or a.get("topDestination") or b.get("name") or a.get("name")),
                   port_id=b.get("id") or a.get("id"), flag_port=b.get("flag") or a.get("flag"),
                   at_dock=bool(b.get("atDock") or a.get("atDock")), confidence=pv.get("confidence"),
                   a=_pos(a), b=_pos(b))
    elif typ == "gap":
        g = e.get("gap") or {}
        out.update(intentional=g.get("intentionalDisabling"), distance_km=_f(g.get("distanceKm")),
                   a=_pos(g.get("offPosition")), b=_pos(g.get("onPosition")),
                   implied_kn=_f(g.get("impliedSpeedKnots")))
    elif typ == "loitering":
        lo = e.get("loitering") or {}
        out.update(distance_km=_f(lo.get("totalDistanceKm")), avg_kn=_f(lo.get("averageSpeedKnots")))
    elif typ == "encounter":
        en_ = e.get("encounter") or {}
        v = en_.get("vessel") or {}
        out.update(other={"name": v.get("name"), "mmsi": v.get("ssvid"), "flag": v.get("flag"), "type": v.get("type"),
                          "id": v.get("id")},
                   median_km=_f(en_.get("medianDistanceKilometers")), median_kn=_f(en_.get("medianSpeedKnots")),
                   encounter_type=en_.get("type"))
    return out


def gfw_events(ids: list[str], start: str, end: str) -> dict:
    """Evenimentele GFW ale navei (toate seturile intr-o cerere POST /v3/events, cel mult 3 pagini)."""
    def go():
        out, off = [], 0
        for _ in range(3):
            j = _gfw("POST", f"/v3/events?offset={off}&limit=200",
                     {"datasets": list(EVENT_DS.values()), "vessels": ids, "startDate": start, "endDate": end})
            out += [n for n in (norm_event(e) for e in j.get("entries") or [] if isinstance(e, dict)) if n]
            off = j.get("nextOffset")
            if not off:
                break
        out.sort(key=lambda e: e["start"])
        return {"events": out, "truncated": bool(off), "datasets": (j.get("metadata") or {}).get("datasets")}
    return cached(("events", tuple(ids), start, end), GFW_TTL, go)[0]


def event_path(events: list[dict]) -> list[dict]:
    """Traseul din pozitiile evenimentelor, in ordinea timpului (nu pozitiile AIS brute, care nu sunt disponibile)."""
    pts = []
    for e in events:
        a, b = e.get("a"), e.get("b")
        if a:
            pts.append({"time": e["start"], "lat": a[0], "lon": a[1], "type": e["type"], "id": e["id"]})
        elif e.get("lat") is not None:
            pts.append({"time": e["start"], "lat": e["lat"], "lon": e["lon"], "type": e["type"], "id": e["id"]})
        if b and e.get("end"):
            pts.append({"time": e["end"], "lat": b[0], "lon": b[1], "type": e["type"], "id": e["id"]})
    pts.sort(key=lambda p: p["time"])
    return pts


# ---------- navele fara AIS (evenimentele locale `maritime`) ----------
def dark_passes(df, now: datetime, days: int = DARK_DAYS) -> list[dict]:
    """Trecerile Sentinel-1 cu pozitiile navelor fara AIS, cele mai noi primele."""
    if df is None or df.empty:
        return []
    m = df[df["source"] == "maritime"]
    out, seen = [], set()
    for ev in reversed(m.to_dict("records")):
        d = ev["details"] or {}
        pt = d.get("pass_time")
        if not pt or (pt, bool(ev["simulated"])) in seen:
            continue
        seen.add((pt, bool(ev["simulated"])))
        t = parse_t(pt)
        if t and (now - t) > timedelta(days=days):
            continue
        pos = []
        for p in d.get("without_ais_positions") or []:
            la, lo = _f((p or {}).get("lat")), _f((p or {}).get("lon"))
            if la is not None and lo is not None:
                pos.append({"lat": la, "lon": lo, "n": int(_f(p.get("detections")) or 1)})
        out.append({"pass_time": pt, "status": ev["status"], "simulated": bool(ev["simulated"]),
                    "detections": d.get("detections"), "with_ais": d.get("with_ais"), "without_ais": d.get("without_ais"),
                    "positions": pos, "file": ev["file"], "line": ev["line"], "area": d.get("area_polygon")})
    out.sort(key=lambda p: p["pass_time"], reverse=True)
    return out


def dark_near_path(last_pass: dict | None, path: list[dict]) -> list[dict]:
    """Pentru fiecare nava fara AIS de la ultima trecere: cel mai apropiat punct al traseului si distanta lui."""
    if not last_pass:
        return []
    pt = parse_t(last_pass["pass_time"])
    out = []
    for p in last_pass["positions"]:
        best = None
        for q in path:
            d = dist_nm(p["lat"], p["lon"], q["lat"], q["lon"])
            if best is None or d < best[0]:
                best = (d, q)
        row = {**p, "dist_nm": round(best[0], 1) if best else None, "near": bool(best and best[0] <= NEAR_NM)}
        if best:
            qt = parse_t(best[1]["time"])
            row.update(nearest_time=best[1]["time"], nearest_type=best[1]["type"],
                       dt_h=round((qt - pt).total_seconds() / 3600, 1) if qt and pt else None)
        out.append(row)
    out.sort(key=lambda r: (r["dist_nm"] is None, r["dist_nm"] or 0))
    return out


# ---------- tinta: nava ----------
def build_vessel(mode: str, df, now: datetime, q: str | None, vid: str | None, days: int) -> dict:
    passes = dark_passes(df, now)
    base = {"kind": "vessel", "query": q, "days": days, "attribution": GFW_ATTRIBUTION, "dark_passes": passes[:1],
            "errors": [], "notes": [], "identity": None, "candidates": [], "events": [], "path": []}
    if q:
        kind, value = parse_vessel_query(q)
        base["query_kind"] = kind
    vid = parse_gfw_id(vid)
    if not q and not vid:
        raise BadParam("vessel_empty")
    if mode != "live":  # drill / mock: fara retea; doar navele fara AIS din evenimentele locale
        base["offline"] = True
        base["notes"].append("offline_mode")
        return base
    try:
        if q:
            cands = gfw_search(kind, value)
            base["candidates"] = cands
            ident = next((c for c in cands if c["id"] == vid), None) if vid else (cands[0] if cands else None)
            if not ident and vid:
                ident = gfw_vessel(vid)
        else:
            ident = gfw_vessel(vid)
    except GfwError as e:
        base["errors"].append({"code": e.code, "detail": e.detail})
        return base
    if not ident:
        base["errors"].append({"code": "not_found", "detail": ""})
        return base
    base["identity"] = ident
    end = (now + timedelta(days=1)).date().isoformat()  # end-date exclusiv
    start = (now - timedelta(days=days)).date().isoformat()
    try:
        ev = gfw_events(ident["ids"], start, end)
        base.update(events=ev["events"], truncated=ev["truncated"], datasets=ev["datasets"])
    except GfwError as e:
        base["errors"].append({"code": e.code, "detail": e.detail, "what": "events"})
    base["path"] = event_path(base["events"])
    base["range"] = [start, end]
    last = parse_t(ident.get("last"))
    ends = [parse_t(e["end"] or e["start"]) for e in base["events"]]
    ends = [t for t in ends if t]
    base["latency"] = {"last_ais": ident.get("last"), "last_ais_age_s": (now - last).total_seconds() if last else None,
                       "last_event": iso(max(ends)) if ends else None}
    base["dark_near"] = dark_near_path(passes[0] if passes else None, base["path"])
    base["notes"].append("track_from_events")
    return base


# ---------- tinta: punct sau zona ----------
_HIST: dict = {}
_SNAP: dict = {}
# pe punct: instantaneul citirii adsb.lol anterioare (pentru salturile de pozitie din characterize)
SNAP_MAX = 60  # instantanee pe punct tinute in memorie (o citire noua la ADSB_TTL, deci ~20 min de pagina deschisa)
POINTS_MAX = 200  # puncte distincte tinute in _HIST si _SNAP; peste, se uita cel mai vechi


def _cap(d: dict) -> None:
    """Cel mult POINTS_MAX puncte (dict-ul pastreaza ordinea inserarii: primul e cel mai vechi). Sub _HIST_LOCK."""
    while len(d) > POINTS_MAX:
        d.pop(next(iter(d)))
_HIST_LOCK = threading.Lock()


def _hist_key(lat, lon, r):
    return (round(lat, 3), round(lon, 3), round(r))


def _adsb_monitor_series(lat, lon, r, events_dir: Path, snaps: list | None = None) -> list[dict]:
    """Citirile salvate de adsb/monitor.py (data/.../adsb.jsonl) facute in jurul acestui punct, cu raza apropiata.
    `snaps`, daca e dat, primeste instantaneele pozitiilor (details.characterization.snapshot), pentru adsb.mark_history."""
    p = events_dir / "adsb.jsonl"
    out = []
    try:
        lines = p.read_text(encoding="utf-8").splitlines()[-2000:]
    except OSError:
        return out
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        d = e.get("details") or {}
        la, lo, rr = _f(e.get("lat")), _f(e.get("lon")), _f(d.get("radius_nm"))
        if la is None or lo is None or not e.get("time"):
            continue
        if dist_nm(lat, lon, la, lo) > 5 or (rr and abs(rr - r) > 0.25 * r):
            continue
        snap = (d.get("characterization") or {}).get("snapshot") if isinstance(d.get("characterization"), dict) else None
        if snaps is not None and isinstance(snap, dict):
            snaps.append(snap)
        out.append({"time": e["time"], "status": e.get("status"), "n_aircraft": d.get("n_aircraft"),
                    "n_with_integrity": d.get("n_with_integrity"), "n_degraded": d.get("n_degraded"),
                    "share": d.get("share_degraded"), "kp": d.get("kp"), "from": "monitor",
                    "simulated": bool(d.get("simulated"))})
    return out


def build_point(mode: str, df, now: datetime, events_dir: Path, lat: float, lon: float, r: float,
                event_fn) -> dict:
    base = {"kind": "point", "lat": lat, "lon": lon, "radius_nm": r, "errors": [], "notes": [],
            "aircraft": [], "summary": None, "kp": None, "series": [], "adsb_stub": ADSB_STUB,
            "attribution": [a for a in (getattr(ADSB, "ATTRIBUTION_ADSB", ""), getattr(ADSB, "ATTRIBUTION_KP", "")) if a]}
    if ADSB_STUB:
        base["notes"].append("adsb_stub")
    mon_series = None
    if mode == "live":
        ac, kp = None, None
        try:
            ac, hit = cached(("adsb", round(lat, 3), round(lon, 3), r), ADSB_TTL,
                             lambda: ADSB.fetch_point(lat, lon, r, timeout=10))
        except Exception as e:  # FetchError sau stub: pagina spune ce lipseste
            base["errors"].append({"code": "adsb", "detail": str(e)[:200]})
        try:
            kp, _ = cached(("kp",), KP_TTL, lambda: ADSB.fetch_kp(timeout=10))
        except Exception as e:
            base["errors"].append({"code": "kp", "detail": str(e)[:200]})
        base["kp"] = kp
        if ac is not None:
            # GPS pierdut / bun inainte / mereu degradat, din instantaneele monitorului si ale paginii (adsb README)
            mon_snaps: list = []
            mon_series = _adsb_monitor_series(lat, lon, r, events_dir, mon_snaps)
            with _HIST_LOCK:
                own = list(_SNAP.get(_hist_key(lat, lon, r), {}).get("all", []))
            if hasattr(ADSB, "mark_history"):
                ADSB.mark_history(ac, mon_snaps + own)
            s = ADSB.summarize(ac, kp)
            base["summary"] = {k: v for k, v in s.items() if k != "degraded_positions"}
            base["aircraft"] = [a for a in ac if a.get("lat") is not None and a.get("lon") is not None]
            base["fetched_at"] = iso(datetime.now(timezone.utc))
            sample = {"time": iso(datetime.now(timezone.utc)), "status": s["status"], "n_aircraft": s["n_aircraft"],
                      "n_with_integrity": s["n_with_integrity"], "n_degraded": s["n_degraded"],
                      "share": s.get("share_degraded"), "kp": kp.get("kp") if kp else None, "from": "watch"}
            with _HIST_LOCK:
                h = _HIST.setdefault(_hist_key(lat, lon, r), [])
                if not h or (parse_t(sample["time"]) - parse_t(h[-1]["time"])).total_seconds() >= ADSB_TTL - 1:
                    h.append(sample)
                    del h[:-HISTORY_MAX]
                _cap(_HIST)
            base["_live"] = (ac, kp, sample, hit)
    else:
        base["offline"] = True
        base["notes"].append("offline_mode")
    with _HIST_LOCK:
        mine = list(_HIST.get(_hist_key(lat, lon, r), [])) if mode == "live" else []
    if mon_series is None:
        mon_series = _adsb_monitor_series(lat, lon, r, events_dir)
    base["series"] = sorted(mon_series + mine, key=lambda x: x["time"])
    live = base.pop("_live", None)
    if live and hasattr(ADSB, "characterize"):
        # caracterizarea pe datele live: zona, intensitatea, durata din seria punctului, indiciul bruiaj/falsificare
        ac, kp, sample, hit = live
        key = _hist_key(lat, lon, r)
        with _HIST_LOCK:
            snaps = _SNAP.setdefault(key, {"cur": None, "prev": None, "all": []})
            _cap(_SNAP)
            prev = snaps["prev"] if hit else snaps["cur"]
        hist = [x for x in base["series"] if x is not sample]
        c = ADSB.characterize(ac, hist, kp=kp, now=parse_t(sample["time"]), center=(lat, lon), prev=prev)
        with _HIST_LOCK:
            if not hit:
                snaps["prev"], snaps["cur"] = snaps["cur"], c["snapshot"]
                snaps["all"].append(c["snapshot"])
                del snaps["all"][:-SNAP_MAX]
        base["characterization"] = {k: v for k, v in c.items() if k != "snapshot"}

    # evenimentele oricarei surse cu pozitie in raza (cele globale fara pozitie nu sunt „aici”)
    near = []
    if df is not None and not df.empty:
        for ev in df[df["lat"].notna() & df["lon"].notna()].to_dict("records"):
            d = dist_nm(lat, lon, float(ev["lat"]), float(ev["lon"]))
            if d <= r:
                near.append({**event_fn(ev), "dist_nm": round(d, 1)})
    base["events"] = near[-400:][::-1]
    base["n_events"] = len(near)
    passes = []
    for p in dark_passes(df, now):
        pos = [{**x, "dist_nm": round(dist_nm(lat, lon, x["lat"], x["lon"]), 1)} for x in p["positions"]]
        pos = [x for x in pos if x["dist_nm"] <= r]
        passes.append({**p, "positions": pos})
    base["dark_passes"] = passes
    return base


# ---------- tinta: cutia de teren ----------
REJECT_KINDS = (("replay", re.compile(r"replay|repetat", re.I)), ("hmac", re.compile(r"hmac", re.I)))


def reject_kind(reason_en: str, reason: str) -> str:
    for k, rx in REJECT_KINDS:
        if rx.search(reason_en or "") or rx.search(reason or ""):
            return k
    return "format"


def build_site(df, site: str, now: datetime, verdict: dict, event_fn) -> dict:
    """Seriile kineis si cams ale locului (evenimentele locului si cele globale, ca la verdict)."""
    rows = []
    if df is not None and not df.empty:
        m = df[df["source"].isin(["kineis", "cams", "cargo"]) & (df["site"].isna() | (df["site"] == site))]
        rows = m.to_dict("records")
    kineis, cams, rejected, cargo = [], [], [], []
    for ev in rows:
        d = ev["details"] or {}
        e = event_fn(ev)
        if ev["source"] == "cargo":  # containerul (loc mobil): verificarea marfii pe fiecare mesaj semnat
            cargo.append({"time": e["time"], "status": ev["status"], "temperature": _f(d.get("temperature")),
                          "door": "open" if d.get("open") else d.get("door", "closed"), "light": _f(d.get("light")),
                          "jamming": d.get("jamming"), "ais": d.get("ais"), "position_check": d.get("position_check"),
                          "custody": d.get("custody"), "simulated": e["simulated"], "reason": e["reason"],
                          "file": e["file"], "line": e["line"], "lat": _f(ev["lat"]), "lon": _f(ev["lon"])})
            continue
        if ev["source"] == "kineis":
            k = {"time": e["time"], "status": ev["status"], "verified": d.get("verified"), "light": _f(d.get("light")),
                 "temperature": _f(d.get("temperature")), "humidity": _f(d.get("humidity")),
                 "pressure": _f(d.get("pressure")), "counter": _f(d.get("counter")), "sound": _f(d.get("sound")),
                 "potentiometer": _f(d.get("potentiometer")),
                 "simulated": e["simulated"], "reason": e["reason"], "file": e["file"], "line": e["line"],
                 "global": not isinstance(ev["site"], str),
                 "lat": _f(ev["lat"]), "lon": _f(ev["lon"])}
            if d.get("verified") is False:
                k["reject"] = reject_kind(d.get("reason_en", ""), ev["reason"])
                rejected.append(k)
            kineis.append(k)
        else:
            cams.append({"time": e["time"], "status": ev["status"], "ratio": _f(d.get("ratio")),
                         "light": _f(d.get("light")), "ghi_clear": _f(d.get("ghi_clear_wm2")),
                         "ghi_allsky": _f(d.get("ghi_allsky_wm2")), "sun_el": _f(d.get("sun_elevation_deg")),
                         "cloud": _f(d.get("cams_cloud_index")), "simulated": e["simulated"], "reason": e["reason"],
                         "file": e["file"], "line": e["line"], "global": not isinstance(ev["site"], str)})
    ok = [k for k in kineis if k["verified"] is not False and k["status"] == "ok"]
    last = kineis[-1] if kineis else None
    hmac = {"accepted": len([k for k in kineis if k["verified"] is True]), "rejected": len(rejected),
            "replays": len([k for k in rejected if k["reject"] == "replay"]),
            "bad_hmac": len([k for k in rejected if k["reject"] == "hmac"]),
            "last_status": last["status"] if last else None, "last_verified": last["verified"] if last else None,
            "last_time": last["time"] if last else None,
            "last_counter": ok[-1]["counter"] if ok else None}
    src = {s: {"status": v["status"], "since": v["since"], "reason": None}
           for s, v in verdict["sources"].items() if s in ("kineis", "cams", "cargo")}
    return {"kind": "site", "site": site, "kineis": kineis, "cams": cams, "cargo": cargo, "rejected": rejected[::-1], "hmac": hmac,
            "sources": src, "status": verdict["status"], "errors": [], "notes": []}
