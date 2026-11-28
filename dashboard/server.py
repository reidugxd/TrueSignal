"""TrueSignal: serverul paginii HTML (dashboard/web/) si al starii ca JSON.

Logica ramane in verdict.py, events.py, plan.py si i18n.py; aici doar o servim. Doar biblioteca standard
(plus pandas, deja in requirements.txt). Asculta NUMAI pe 127.0.0.1 (C3, Wi-Fi-ul hackathonului).

Pornire: ./dashboard/run.sh [mock|drill]  (vezi dashboard/README.md)
  GET /                       pagina (dashboard/web/)
  GET /api/state?mode=drill&lang=en&window=30
  GET /api/sheet?mode=drill&lang=en&site=constanta-terminal&fmt=md|json   fisa verdictului
  GET /watch                  pagina Watch (web/watch.html): o tinta urmarita in timp, vezi watch.py
  GET /api/watch/meta?mode=&lang=                      ceasul, textele, locurile
  GET /api/watch/vessel?mode=&lang=&q=636021356&id=&days=30   GFW (doar live; tokenul ramane pe server)
  GET /api/watch/point?mode=&lang=&lat=44.155&lon=28.64&r=150 ADS-B + Kp (adsb/adsb.py) + evenimentele din raza
  GET /api/watch/site?mode=&lang=&site=dobrogea-wind          seriile kineis si cams, HMAC, repetarile
"""

from __future__ import annotations

import json
import math
import os
import sys
from datetime import date, datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd

from events import SEVERITY, SITES, SOURCES, load_events
from i18n import LANGS, T, event_reason, norm_lang, tr
from plan import load_plans_for, plan_file_for, plan_key
import watch
from verdict import (CORRELATION_WINDOW_MIN, EVIDENCE_KEYS, LIMITS, LIMITS_RO, SITE_INFO, STALE_DEFAULT_MIN,
                     correlate, sheet_markdown, site_verdict, source_reason, verdict_sheet, worst)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WEB = HERE / "web"
MODES = {"live": REPO / "data" / "events", "drill": REPO / "data" / "events-drill", "mock": HERE / "mock"}
DEFAULT_MODE = os.environ.get("TRUESIGNAL_SOURCE", "live") if os.environ.get("TRUESIGNAL_SOURCE") in MODES else "live"
MAX_EVENTS = 2000  # cele mai noi; pagina nu are nevoie de tot istoricul live

# Suprascrierea limitelor de vechime, ca in app.py: TRUESIGNAL_STALE_MIN="kineis=200,cams=200"
STALE = dict(STALE_DEFAULT_MIN)
for _item in filter(None, os.environ.get("TRUESIGNAL_STALE_MIN", "").split(",")):
    _k, _, _v = _item.partition("=")
    if _k.strip() in STALE and _v.strip().isdigit():
        STALE[_k.strip()] = int(_v)


def clean(x):
    """Valori JSON valide: ore ISO UTC, fara NaN, fara tipuri numpy/pandas."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (pd.Timestamp, datetime)):
        return pd.Timestamp(x).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ") if not pd.isna(x) else None
    if isinstance(x, date):
        return x.isoformat()
    if hasattr(x, "item") and not isinstance(x, (str, bytes)):  # numpy scalar
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def _event(ev: dict, lang: str, plans: dict) -> dict:
    return {"time": ev["time"], "source": ev["source"], "site": ev["site"] if isinstance(ev["site"], str) else None,
            "status": ev["status"], "reason": event_reason(ev["reason"], ev["details"], lang),
            "simulated": bool(ev["simulated"]), "lat": ev["lat"], "lon": ev["lon"], "file": ev["file"],
            "line": ev["line"], "details": ev["details"] or {},
            "plan_key": plan_key(plans, ev["source"], ev["status"]) if ev["status"] != "ok" else None}


def load(mode: str):
    """(evenimente, linii ignorate, fisiere, acum, limite de vechime), ca in app.py."""
    now = datetime.now(timezone.utc)
    if mode in ("mock", "drill"):  # ore fixe: „acum” e ultimul eveniment (ceasul demo / al exercitiului)
        res = load_events(MODES[mode])
        if not res.events.empty:
            now = res.events["time"].max().to_pydatetime()
    else:
        res = load_events(MODES[mode], now=now)  # respinge `time` din viitor (C2)
    # pe mock limitele de vechime sunt oprite (ca „Mark silent sources unknown” debifat implicit in app.py)
    stale = {s: 0 for s in SOURCES} if mode == "mock" else STALE
    return res, now, stale


def build_state(mode: str, lang: str, window: float) -> dict:
    res, now, stale = load(mode)
    df = res.events
    plans = load_plans_for(lang)
    verdicts = {s: site_verdict(df, s, now, stale) for s in SITES}

    sites = []
    for s in SITES:
        v, info = verdicts[s], SITE_INFO[s]
        rows = []
        for src, sv in v["sources"].items():
            top = sv["streams"].get(sv.get("decided_by", ""))
            other = {k: st["status"] for k, st in sv["streams"].items() if k != sv.get("decided_by")}
            rows.append({
                "source": src, "status": sv["status"], "reason": source_reason(sv, lang), "since": sv["since"],
                "age_s": top["age_s"] if top else None, "decided_by": sv.get("decided_by"), "other": other,
                "stale": bool(top and top["stale"]), "simulated": sv["simulated"], "monitored": sv["monitored"],
                "plan_key": plan_key(plans, src, sv["status"]) if sv["status"] != "ok" else None,
                "event": _event(top["event"], lang, plans) if top else None,
            })
        sites.append({"id": s, "lat": info["lat"], "lon": info["lon"], "status": v["status"], "live": v["live"],
                      "total": v["total"], "sources": rows})

    corrs = []
    for s in SITES:
        for c in correlate(df, s, now, window, stale):
            corrs.append({
                "type": c["type"], "site": s, "confidence": c["confidence"], "window_min": c["window_min"],
                "title": c["title"][norm_lang(lang)], "plan_key": c["plan_key"], "simulated": c["simulated"],
                "first": c["first"], "last": c["last"],
                "sources": [{"source": x["source"], "status": x["status"], "since": x["since"], "time": x["time"],
                             "delayed": x["delayed"], "simulated": x["simulated"],
                             "pass_time": x["details"].get("pass_time"),
                             "reason": event_reason(x["reason"], x["details"], lang)} for x in c["sources"]],
            })

    # alertele active si un singur plan pe cheie (sursele cu acelasi plan stau impreuna, fara duplicate)
    active = [(site["id"], r) for site in sites for r in site["sources"] if r["status"] != "ok"]
    active.sort(key=lambda a: (-SEVERITY[a[1]["status"]], a[0], SOURCES.index(a[1]["source"])))
    groups: dict[str, dict] = {}
    for s, r in active:
        g = groups.setdefault(r["plan_key"], {"key": r["plan_key"], "status": r["status"], "items": []})
        g["items"].append({"site": s, "source": r["source"]})
    for c in corrs:  # planul corelarii, daca nu e deja printre ele
        groups.setdefault(c["plan_key"], {"key": c["plan_key"], "status": "alert", "items": [], "incident": c["type"]})

    vessels = []
    for site in sites:
        for r in site["sources"]:
            if r["source"] != "maritime" or not r["event"]:
                continue
            d = r["event"]["details"]
            for pos in d.get("without_ais_positions") or []:
                try:
                    vessels.append({"lat": float(pos["lat"]), "lon": float(pos["lon"]), "site": site["id"],
                                    "n": int(pos.get("detections", 1)), "pass_time": d.get("pass_time"),
                                    "simulated": r["event"]["simulated"]})
                except (KeyError, TypeError, ValueError):
                    continue

    recent = df.iloc[-MAX_EVENTS:] if not df.empty else df
    events = [_event(ev, lang, plans) for ev in reversed(recent.to_dict("records"))]
    return clean({
        "mode": mode, "lang": norm_lang(lang), "now": now, "generated": datetime.now(timezone.utc),
        "clock": {"live": "wall", "drill": "drill", "mock": "demo"}[mode],
        "events_dir": str(MODES[mode].relative_to(REPO)), "dir_exists": MODES[mode].is_dir(),
        "n_events": len(df), "n_files": len(res.files), "events_truncated": max(len(df) - MAX_EVENTS, 0),
        "overall": worst(v["status"] for v in verdicts.values()),
        "window_min": window, "stale_min": stale,
        "sites": sites, "correlations": corrs, "active": [{"site": s, **r} for s, r in active],
        "plans": plans, "plan_groups": list(groups.values()),
        "plan_file": str(plan_file_for(lang).relative_to(REPO)),
        "events": events, "vessels": vessels, "rejected": res.rejected,
        "evidence_keys": EVIDENCE_KEYS, "limits": LIMITS_RO if norm_lang(lang) == "ro" else LIMITS,
        "t": T[norm_lang(lang)],
    })


def build_sheet(mode: str, lang: str, site: str, fmt: str) -> tuple[str, str, str]:
    res, now, stale = load(mode)
    v = site_verdict(res.events, site, now, stale)
    clock = tr(lang, f"clock_{ {'live': 'wall', 'drill': 'drill', 'mock': 'demo'}[mode] }_sheet")
    sheet = verdict_sheet(v, now, clock, str(MODES[mode].relative_to(REPO)), load_plans_for(lang), lang=lang)
    name = f"verdict-{site}-{now:%Y%m%dT%H%M%SZ}-{norm_lang(lang)}"
    if fmt == "json":
        return json.dumps(sheet, ensure_ascii=False, indent=1), "application/json", name + ".json"
    return sheet_markdown(sheet), "text/markdown", name + ".md"


def _clock(mode: str) -> str:
    return {"live": "wall", "drill": "drill", "mock": "demo"}[mode]


def build_watch(kind: str, mode: str, lang: str, q: dict) -> dict:
    """Raspunsul paginii Watch. Parametrii se valideaza in watch.py (BadParam -> 400)."""
    res, now, stale = load(mode)
    df = res.events
    plans = load_plans_for(lang)
    ev_fn = partial(_event, lang=lang, plans=plans)
    if kind == "meta":
        verdicts = {s: site_verdict(df, s, now, stale)["status"] for s in SITES}
        out = {"sites": [{"id": s, "lat": SITE_INFO[s]["lat"], "lon": SITE_INFO[s]["lon"], "status": verdicts[s]}
                         for s in SITES],
               "overall": worst(verdicts.values()), "t": T[norm_lang(lang)], "radius_max": watch.MAX_RADIUS_NM,
               "radius_default": watch.DEFAULT_RADIUS_NM, "days": watch.DAYS, "near_nm": watch.NEAR_NM,
               "adsb_stub": watch.ADSB_STUB}
    elif kind == "vessel":
        out = watch.build_vessel(mode, df, now, q.get("q"), q.get("id"), watch.parse_days(q.get("days")))
    elif kind == "point":
        lat, lon, r = watch.parse_point(q.get("lat"), q.get("lon"), q.get("r"))
        out = watch.build_point(mode, df, now, MODES[mode], lat, lon, r, ev_fn)
    elif kind == "site":
        site = q.get("site")
        if site not in SITES:
            raise watch.BadParam("site")
        v = site_verdict(df, site, now, stale)
        out = watch.build_site(df, site, now, v, ev_fn)
        for src, sv in v["sources"].items():
            if src in out["sources"]:
                out["sources"][src]["reason"] = source_reason(sv, lang)
        out["stale_min"] = {k: stale[k] for k in ("kineis", "cams")}
        out["lat"], out["lon"] = SITE_INFO[site]["lat"], SITE_INFO[site]["lon"]
    else:
        raise watch.BadParam("kind")
    out.update({"mode": mode, "lang": norm_lang(lang), "now": now, "generated": datetime.now(timezone.utc),
                "clock": _clock(mode), "events_dir": str(MODES[mode].relative_to(REPO)),
                "dir_exists": MODES[mode].is_dir(), "n_events_total": len(df)})
    return clean(out)


# Fara scripturi de pe alte domenii; doar dalele hartii (Esri) vin din retea.
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; "
       "img-src 'self' data: https://server.arcgisonline.com; frame-ancestors 'none'; base-uri 'none'")


class Handler(SimpleHTTPRequestHandler):
    server_version = "TrueSignal"

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "origin")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        # Host-ul trebuie sa fie local: o pagina straina nu poate citi /api prin DNS rebinding
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        if host not in ("127.0.0.1", "localhost", "[::1]"):
            return self.send_error(403, "local only")
        url = urlparse(self.path)
        if url.path == "/favicon.ico":
            self.path = "/favicon.svg"
        if url.path == "/watch":
            self.path = "/watch.html" + (f"?{url.query}" if url.query else "")
        if not url.path.startswith("/api/"):
            return super().do_GET()
        q = {k: v[-1] for k, v in parse_qs(url.query).items()}
        mode = q.get("mode") if q.get("mode") in MODES else DEFAULT_MODE
        lang = norm_lang(q.get("lang"))
        try:
            if url.path == "/api/state":
                try:
                    window = min(max(float(q.get("window", CORRELATION_WINDOW_MIN)), 5), 240)
                except ValueError:
                    window = CORRELATION_WINDOW_MIN
                body, ctype, name = json.dumps(build_state(mode, lang, window), ensure_ascii=False), "application/json", None
            elif url.path.startswith("/api/watch/"):
                try:
                    data = build_watch(url.path.rsplit("/", 1)[1], mode, lang, q)
                except watch.BadParam as e:  # parametru invalid: 400 cu cheia mesajului, fara apel extern
                    return self._json(400, {"error": "bad_param", "code": e.code})
                body, ctype, name = json.dumps(data, ensure_ascii=False), "application/json", None
            elif url.path == "/api/sheet" and q.get("site") in SITES:
                body, ctype, name = build_sheet(mode, lang, q["site"], q.get("fmt", "md"))
            else:
                return self.send_error(404)
        except Exception as e:  # o eroare de date nu opreste serverul; pagina arata ultima stare buna
            self.log_error("%s: %r", url.path, e)
            return self.send_error(500, "state error")
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if name:
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code: int, obj: dict):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):  # fara o linie la fiecare reimprospatare; erorile raman
        if args and str(args[1] if len(args) > 1 else "").startswith(("4", "5")):
            super().log_message(fmt, *args)


def main() -> None:
    port = int(os.environ.get("TRUESIGNAL_PORT", "8501"))
    httpd = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(WEB)))
    print(f"TrueSignal: http://127.0.0.1:{port}/  (mode {DEFAULT_MODE}; only on 127.0.0.1)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
