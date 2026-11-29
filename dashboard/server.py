"""TrueSignal: serverul paginii HTML (dashboard/web/) si al starii ca JSON.

Logica ramane in verdict.py, events.py, plan.py si i18n.py; aici doar o servim. Doar biblioteca standard
(plus pandas, deja in requirements.txt). Asculta NUMAI pe 127.0.0.1 (C3, Wi-Fi-ul hackathonului).

Pornire: ./dashboard/run.sh [mock|drill]  (vezi dashboard/README.md)
  GET /                       pagina (dashboard/web/)
  GET /api/state?mode=drill&lang=en&window=30
  GET /api/sheet?mode=drill&lang=en&site=constanta-terminal&fmt=md|json   fisa verdictului
  GET /api/report?mode=drill&lang=en&site=...&stage=early_warning|notification|final&fmt=md|json
                              ciorna raportului NIS2/CER (report/nis2.py), cu antetul DRAFT
  GET /api/event?mode=&lang=&file=adsb.jsonl&line=12    un eveniment cu detaliile lui (panoul de detalii)
  GET /api/story?case=wind|cargo&lang=                  pagina /story (story.py)
  GET /watch                  pagina Watch (web/watch.html): o tinta urmarita in timp, vezi watch.py
  GET /api/watch/meta?mode=&lang=                      ceasul, textele, locurile
  GET /api/watch/vessel?mode=&lang=&q=636021356&id=&days=30   GFW (doar live; tokenul ramane pe server)
  GET /api/watch/point?mode=&lang=&lat=44.155&lon=28.64&r=150 ADS-B + Kp (adsb/adsb.py) + evenimentele din raza
  GET /api/watch/site?mode=&lang=&site=dobrogea-wind          seriile kineis si cams, HMAC, repetarile
"""

from __future__ import annotations

import errno
import json
import math
import os
import sys
import threading
import time
import traceback
from datetime import date, datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd

from events import SEVERITY, SITES, SOURCES, iso_utc, known_by, load_events
from i18n import LANGS, T, event_reason, norm_lang, tr
from plan import load_plans_for, plan_file_for, plan_key
import custody
import story as story_mod
import tle
import watch
from verdict import (CORRELATION_WINDOW_MIN, EVIDENCE_KEYS, LIMITS, LIMITS_RO, SITE_INFO, STALE_DEFAULT_MIN,
                     correlate, natural_cause, sheet_markdown, site_verdict, source_reason, verdict_sheet,
                     visible_sites, worst)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

# report/nis2.py (ciorna NIS2/CER, scrisa de modulul report; importata prin sys.path, doar citire)
try:
    sys.path.insert(0, str(REPO / "report"))
    import nis2  # noqa: E402
    REPORT_STAGES = list(nis2.STAGES)  # early_warning, notification, final
except ImportError:  # fara report/: butoanele nu apar, endpoint-ul da 404
    nis2 = None
    REPORT_STAGES = []
finally:
    if sys.path and sys.path[0] == str(REPO / "report"):
        sys.path.pop(0)

WEB = HERE / "web"
MODES = {"live": REPO / "data" / "events", "drill": REPO / "data" / "events-drill", "mock": HERE / "mock",
         "wind": REPO / "data" / "events-wind", "cargo": REPO / "data" / "events-cargo"}
# povestile use case-urilor (drill/run_stories.sh): ceas fix, doar locurile si sursele care au evenimente
STORY_MODES = {"wind", "cargo"}
DEFAULT_MODE = os.environ.get("TRUESIGNAL_SOURCE") if os.environ.get("TRUESIGNAL_SOURCE") in MODES else "live"
MAX_EVENTS = 2000  # cele mai noi; pagina nu are nevoie de tot istoricul live

# Suprascrierea limitelor de vechime: TRUESIGNAL_STALE_MIN="kineis=200,cams=200"
STALE = dict(STALE_DEFAULT_MIN)
for _item in filter(None, os.environ.get("TRUESIGNAL_STALE_MIN", "").split(",")):
    _k, _, _v = _item.partition("=")
    if _k.strip() in STALE and _v.strip().isdigit():
        STALE[_k.strip()] = int(_v)


# docs/plain-language.json: „In plain words” pentru manageri, pe sursa si stare (texte din repo, nu din evenimente)
PLAIN_FILE = REPO / "docs" / "plain-language.json"
PLAIN_FIELDS = ("what_happened", "why_it_matters", "first_action")
# variante pe aceeasi sursa: verificarea de timp a senzorului GNSS (galileo cu details.check = "time")
PLAIN_VARIANTS = {"galileo_time"}
_plain_cache: dict = {"mtime": None, "data": {}}


def _plain_entry(entry, lang: str) -> dict | None:
    """Doar campurile cu text in limba aleasa; fara text, nimic (nu un text inventat)."""
    texts = entry.get(lang) if isinstance(entry, dict) else None
    if not isinstance(texts, dict):
        return None
    out = {k: texts[k].strip() for k in PLAIN_FIELDS if isinstance(texts.get(k), str) and texts[k].strip()}
    return out or None


def load_plain(lang: str) -> dict:
    """{'sources': {src: {status: {...}}}, 'correlations': {tip: {...}}, 'natural_cause': text}; fisier lipsa -> {}."""
    lang = norm_lang(lang)
    try:
        mtime = PLAIN_FILE.stat().st_mtime
        if _plain_cache["mtime"] != mtime:
            _plain_cache.update(mtime=mtime, data=json.loads(PLAIN_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        _plain_cache.update(mtime=None, data={})
    raw = _plain_cache["data"] if isinstance(_plain_cache["data"], dict) else {}
    out: dict = {"sources": {}, "correlations": {}}
    for src, by_status in (raw.get("sources") or {}).items():
        if (src not in SOURCES and src not in PLAIN_VARIANTS) or not isinstance(by_status, dict):
            continue
        entries = {st: e for st in ("ok", "warning", "alert", "unknown") if (e := _plain_entry(by_status.get(st), lang))}
        if entries:
            out["sources"][src] = entries
        note = by_status.get("natural_cause_note")
        if src == "adsb" and isinstance(note, dict) and isinstance(note.get(lang), str) and note[lang].strip():
            out["natural_cause"] = note[lang].strip()
    for kind, entry in (raw.get("correlations") or {}).items():
        if (e := _plain_entry(entry, lang)):
            out["correlations"][kind] = e
    return out


def clean(x):
    """Valori JSON valide: ore ISO UTC, fara NaN, fara tipuri numpy/pandas."""
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (pd.Timestamp, datetime)):
        return iso_utc(x)
    if isinstance(x, date):
        return x.isoformat()
    if hasattr(x, "item") and not isinstance(x, (str, bytes)):  # numpy scalar
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def _browser_details(details) -> dict:
    """Detaliile trimise paginii: fara instantaneul pozitiilor din caracterizarea adsb (doar pentru salturi, mare)."""
    d = details or {}
    c = d.get("characterization")
    if isinstance(c, dict) and "snapshot" in c:
        d = {**d, "characterization": {k: v for k, v in c.items() if k != "snapshot"}}
    return d


def adsb_characterization(df: pd.DataFrame, site: str, ev: dict | None, now: datetime, lang: str) -> dict | None:
    """Caracterizarea ultimei citiri adsb a locului (adsb.characterize, scrisa de monitor), cu durata si tiparul
    refacute din TOATE citirile adsb ale locului din date (in exercitiu, aceeasi citire e repetata pe ceas),
    plus textele „Caracterizare” in limba aleasa (adsb.describe). Fara caracterizare sau fara adsb/: None."""
    c = ((ev or {}).get("details") or {}).get("characterization")
    if not isinstance(c, dict) or not hasattr(watch.ADSB, "describe"):
        return None
    c = {k: v for k, v in c.items() if k != "snapshot"}
    sub = df[(df["source"] == "adsb") & (df["site"] == site) & (df["time"] <= now)] if not df.empty else df
    if not sub.empty:
        c["duration"] = watch.ADSB.pattern([{"time": t, "status": st} for t, st in zip(sub["time"], sub["status"])],
                                           now)
    c["text"] = watch.ADSB.describe(c, norm_lang(lang))
    return c


def _event(ev: dict, lang: str, plans: dict, details: bool = True, now: datetime | None = None) -> dict:
    """Un eveniment pentru pagina. `details=False`: fara detalii (lista mare din /api/state; panoul le cere din
    /api/event cand se deschide). `later`: dovada publicata dupa `now` (details.available_at), nu intra in verdict."""
    d = ev["details"] or {}
    avail = d.get("available_at") if isinstance(d, dict) else None
    out = {"time": ev["time"], "source": ev["source"], "site": ev["site"] if isinstance(ev["site"], str) else None,
           "status": ev["status"], "reason": event_reason(ev["reason"], ev["details"], lang),
           "simulated": bool(ev["simulated"]), "lat": ev["lat"], "lon": ev["lon"], "file": ev["file"],
           "line": ev["line"], "details": _browser_details(ev["details"]) if details else None,
           "plan_key": plan_key(plans, ev["source"], ev["status"]) if ev["status"] != "ok" else None}
    if now is not None and isinstance(avail, str) and avail > iso_utc(now):
        out["later"] = avail
    return out


# Cache pe load_events: fiecare cerere (/api/state la 5 s, Watch) ar reciti si reparsa toate *.jsonl. Cheia e folderul
# plus (nume, mtime, dimensiune) pentru fiecare fisier; live se reface oricum dupa LIVE_TTL_S (respingerea orelor din
# viitor depinde de „acum”). DataFrame-ul din cache e doar citit (nimeni nu-l modifica pe loc).
LIVE_TTL_S = 30
_load_cache: dict = {}
_load_lock = threading.Lock()


def _signature(directory: Path) -> tuple:
    try:
        return tuple((p.name, st.st_mtime_ns, st.st_size) for p in sorted(directory.glob("*.jsonl")) for st in [p.stat()])
    except OSError:
        return ("error", time.monotonic())  # un fisier sters intre glob si stat: fara cache de data asta


def _load_events_cached(mode: str, now: datetime | None):
    directory = MODES[mode]
    sig = (str(directory), directory.is_dir(), _signature(directory) if directory.is_dir() else ())
    with _load_lock:
        hit = _load_cache.get(mode)
        if hit and hit[0] == sig and (now is None or time.monotonic() - hit[1] < LIVE_TTL_S):
            return hit[2]
    res = load_events(directory, now=now)
    with _load_lock:
        _load_cache[mode] = (sig, time.monotonic(), res)
    return res


def load(mode: str):
    """(evenimente, linii ignorate, fisiere, acum, limite de vechime)."""
    now = datetime.now(timezone.utc)
    if mode in ("mock", "drill") or mode in STORY_MODES:  # ore fixe: „acum” e ultimul eveniment (ceasul demo / al exercitiului)
        res = _load_events_cached(mode, None)
        if not res.events.empty:
            now = res.events["time"].max().to_pydatetime()
    else:
        res = _load_events_cached(mode, now)  # respinge `time` din viitor (C2)
    # pe mock limitele de vechime sunt oprite (ceasul demo e fix)
    stale = {s: 0 for s in SOURCES} if mode == "mock" else STALE
    return res, now, stale


def build_state(mode: str, lang: str, window: float) -> dict:
    res, now, stale = load(mode)
    df = res.events
    plans = load_plans_for(lang)
    story = mode in STORY_MODES
    shown = visible_sites(df, only_with_events=story)
    verdicts = {s: site_verdict(df, s, now, stale, present_only=story) for s in shown}

    sites = []
    for s in shown:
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
                "natural": bool(top and src == "adsb" and sv["status"] in ("warning", "alert")
                                and natural_cause(top["event"]["details"])),
                "characterization": adsb_characterization(df, s, top["event"], now, lang)
                if top and src == "adsb" else None,
            })
        lat, lon = site_position(df, s)
        sites.append({"id": s, "lat": lat, "lon": lon, "status": v["status"], "live": v["live"],
                      "total": v["total"], "sources": rows, "mobile": bool(info.get("mobile")),
                      "simulated": v["simulated"]})

    corrs = []
    for s in shown:
        for c in correlate(df, s, now, window, stale):
            corrs.append({
                "type": c["type"], "site": s, "confidence": c["confidence"], "window_min": c["window_min"],
                "title": c["title"][norm_lang(lang)], "plan_key": c["plan_key"], "simulated": c["simulated"],
                "first": c["first"], "last": c["last"], "natural": c["possible_natural_cause"],
                "alt_cause": c.get("alt_cause") or [],
                "sources": [{"source": x["source"], "status": x["status"], "since": x["since"], "time": x["time"],
                             "delayed": x["delayed"], "simulated": x["simulated"],
                             "pass_time": x["details"].get("pass_time"),
                             "natural": x["source"] == "adsb" and natural_cause(x["details"]),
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
        g = groups.setdefault(c["plan_key"], {"key": c["plan_key"], "status": "alert", "items": []})
        g.setdefault("incident", c["type"])  # adsb `alert` are acelasi plan (gnss-interference): panoul arata si incidentul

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

    # avioanele cu GNSS degradat din ultima citire adsb a fiecarui loc (nu dintr-una veche: ar arata o zona trecuta).
    # Sunt in RAZA citirii (radius_nm), nu la loc: pagina spune distanta pana la loc. Cele excluse (SIL 0, ADS-B v0/v1,
    # mereu degradate) apar separat, cu `excluded: true`.
    aircraft = []
    for site in sites:
        for r in site["sources"]:
            if r["source"] != "adsb" or not r["event"] or r["stale"]:
                continue
            d = r["event"]["details"]
            info = SITE_INFO[site["id"]]
            for excluded, key in ((False, "degraded_positions"), (True, "excluded_positions")):
                for pos in d.get(key) or []:
                    try:
                        lat, lon = float(pos["lat"]), float(pos["lon"])
                        aircraft.append({"lat": lat, "lon": lon, "site": site["id"],
                                         "flight": str(pos.get("flight") or "")[:16], "nic": pos.get("nic"),
                                         "nac_p": pos.get("nac_p"), "time": r["event"]["time"],
                                         "simulated": r["event"]["simulated"],
                                         "kind": str(pos.get("kind") or ("avionics" if excluded else "degraded"))[:16],
                                         "excluded": excluded, "radius_nm": d.get("radius_nm"),
                                         "track": watch._track(pos.get("track")),
                                         "dist_km": round(watch.dist_nm(info["lat"], info["lon"], lat, lon) * 1.852)})
                    except (KeyError, TypeError, ValueError):
                        continue

    # zona avioanelor degradate (caracterizarea adsb): doar compacta, din ultima citire a locului, daca nu e veche (ca avioanele)
    zones = []
    for site in sites:
        for r in site["sources"]:
            z = (r.get("characterization") or {}).get("zone") if r["source"] == "adsb" else None
            if not z or z.get("compact") is False or r["stale"] or r["status"] not in ("warning", "alert"):
                continue
            try:
                zones.append({"lat": float(z["lat"]), "lon": float(z["lon"]), "radius_km": float(z["radius_km"]),
                              "site": site["id"], "status": r["status"], "n": z.get("n_degraded"),
                              "time": r["event"]["time"], "simulated": r["event"]["simulated"]})
            except (KeyError, TypeError, ValueError):
                continue

    # fara detalii: ~1,7 MB la fiecare 5 s in live, aproape toate din detaliile galileo/adsb. Ultimul eveniment al
    # fiecarei surse (sites[].sources[].event) le are; un alt eveniment le cere din /api/event cand se deschide.
    recent = df.iloc[-MAX_EVENTS:] if not df.empty else df
    # Galileo si ADS-B umplu singure cele MAX_EVENTS: o sursa rara (GFW, CAMS) ar disparea din cronologie.
    # Ultimul ei eveniment merge mereu, ca banda ei sa ramana (cu „ultimul eveniment acum ...”).
    older = df.iloc[:-MAX_EVENTS] if len(df) > MAX_EVENTS else df.iloc[:0]
    last = older.groupby("source").tail(1)
    recent = pd.concat([last[~last["source"].isin(recent["source"])], recent]).sort_values("time", kind="stable")
    events =[_event(ev, lang, plans, details=False, now=now) for ev in reversed(recent.to_dict("records"))]
    deciding = [v for v in verdicts.values() if v["status"] == worst(x["status"] for x in verdicts.values())]
    return clean({
        "mode": mode, "lang": norm_lang(lang), "now": now, "generated": datetime.now(timezone.utc),
        "clock": _clock(mode), "story": mode if story else None,
        "events_dir": str(MODES[mode].relative_to(REPO)), "dir_exists": MODES[mode].is_dir(),
        "n_events": len(df), "n_files": len(res.files), "events_truncated": max(len(df) - MAX_EVENTS, 0),
        "overall": worst(v["status"] for v in verdicts.values()),
        "overall_simulated": bool(deciding) and all(v["simulated"] for v in deciding),
        "window_min": window, "stale_min": stale,
        "sites": sites, "correlations": corrs, "active": [{"site": s, **r} for s, r in active],
        "plans": plans, "plan_groups": list(groups.values()),
        "plan_file": str(plan_file_for(lang).relative_to(REPO)),
        "events": events, "vessels": vessels, "aircraft": aircraft, "zones": zones, "rejected": res.rejected,
        "plain": load_plain(lang), "report_stages": REPORT_STAGES,
        "evidence_keys": EVIDENCE_KEYS, "limits": LIMITS_RO if norm_lang(lang) == "ro" else LIMITS,
        "t": T[norm_lang(lang)],
    })


def _sheet(mode: str, lang: str, site: str):
    """Fisa verdictului unui loc (aceleasi date si acelasi „acum” pentru /api/sheet si /api/report)."""
    res, now, stale = load(mode)
    plans = load_plans_for(lang)
    v = site_verdict(res.events, site, now, stale, present_only=mode in STORY_MODES)
    sheet = verdict_sheet(v, now, tr(lang, f"clock_{_clock(mode)}_sheet"), str(MODES[mode].relative_to(REPO)), plans,
                          lang=lang)
    return res, now, stale, plans, sheet


def build_sheet(mode: str, lang: str, site: str, fmt: str) -> tuple[str, str, str]:
    _, now, _, _, sheet = _sheet(mode, lang, site)
    name = f"verdict-{site}-{now:%Y%m%dT%H%M%SZ}-{norm_lang(lang)}"
    if fmt == "json":
        return json.dumps(sheet, ensure_ascii=False, indent=1), "application/json", name + ".json"
    return sheet_markdown(sheet), "text/markdown", name + ".md"


def build_report_file(mode: str, lang: str, site: str, stage: str, fmt: str) -> tuple[str, str, str]:
    """Ciorna NIS2/CER pentru un loc (report/nis2.py), cu aceleasi date si acelasi „acum” ca /api/sheet.

    Nu folosim nis2.from_dashboard(): ar importa a doua oara server.py (aici ruleaza ca __main__)."""
    lang = norm_lang(lang)
    res, now, stale, plans, sheet = _sheet(mode, lang, site)
    corrs = correlate(res.events, site, now, CORRELATION_WINDOW_MIN, stale)
    known = known_by(res.events, now)  # fara dovezile publicate dupa „acum” (details.available_at)
    events = known.to_dict("records") if not known.empty else []
    rep = nis2.build_report(sheet, events, stage, lang, correlations=corrs, plans=plans)
    name = f"nis2-{stage}-{site}-{now:%Y%m%dT%H%M%SZ}-{lang}"
    if fmt == "json":
        return json.dumps(clean(rep), ensure_ascii=False, indent=1), "application/json", name + ".json"
    return nis2.to_markdown(rep), "text/markdown", name + ".md"


def _clock(mode: str) -> str:
    return {"live": "wall", "drill": "drill", "mock": "demo"}.get(mode, "drill")


def site_position(df: pd.DataFrame, site: str) -> tuple[float, float]:
    """Pozitia de aratat: pentru un loc mobil ultima pozitie de incredere, altfel coordonatele fixe."""
    return mobile_position(df, site) if SITE_INFO[site].get("mobile") else (SITE_INFO[site]["lat"], SITE_INFO[site]["lon"])


def mobile_position(df: pd.DataFrame, site: str) -> tuple[float, float]:
    """Locul mobil (containerul): ultima pozitie de incredere (evenimentul `cargo`), altfel punctul de plecare."""
    if not df.empty:
        sub = df[(df["site"] == site) & (df["source"] == "cargo") & df["lat"].notna()]
        if not sub.empty:
            return float(sub.iloc[-1]["lat"]), float(sub.iloc[-1]["lon"])
    return SITE_INFO[site]["lat"], SITE_INFO[site]["lon"]


def build_event(mode: str, lang: str, file: str | None, line: str | None) -> dict | None:
    """Un singur eveniment, cu detaliile lui (panoul de detalii; /api/state nu le mai trimite pe toate)."""
    try:
        n = int(line or "")
    except ValueError:
        return None
    res, now, _ = load(mode)
    df = res.events
    if not file or df.empty:
        return None
    hit = df[(df["file"] == file) & (df["line"] == n)]
    if hit.empty:
        return None
    return clean(_event(hit.iloc[0].to_dict(), lang, load_plans_for(lang), now=now))


def build_custody(mode: str, lang: str, site: str, fmt: str) -> tuple[str, str, str]:
    res, now, _ = load(mode)
    log = custody.build_log(res.events, site, now, lang)
    name = f"custody-{site}-{now:%Y%m%dT%H%M%SZ}-{norm_lang(lang)}"
    if fmt == "json":
        return json.dumps(clean(log), ensure_ascii=False, indent=1), "application/json", name + ".json"
    return custody.to_markdown(log), "text/markdown", name + ".md"


def build_watch(kind: str, mode: str, lang: str, q: dict) -> dict:
    """Raspunsul paginii Watch. Parametrii se valideaza in watch.py (BadParam -> 400)."""
    res, now, stale = load(mode)
    df = res.events
    plans = load_plans_for(lang)
    ev_fn = partial(_event, lang=lang, plans=plans)
    story = mode in STORY_MODES
    shown = visible_sites(df, only_with_events=story)
    if kind == "meta":
        verdicts = {s: site_verdict(df, s, now, stale, present_only=story)["status"] for s in shown}
        out = {"sites": [{"id": s, "lat": SITE_INFO[s]["lat"], "lon": SITE_INFO[s]["lon"], "status": verdicts[s],
                          "mobile": bool(SITE_INFO[s].get("mobile"))} for s in shown],
               "overall": worst(verdicts.values()), "t": T[norm_lang(lang)], "radius_max": watch.MAX_RADIUS_NM,
               "radius_default": watch.DEFAULT_RADIUS_NM, "days": watch.DAYS, "near_nm": watch.NEAR_NM,
               "adsb_stub": watch.ADSB_STUB}
    elif kind == "vessel":
        out = watch.build_vessel(mode, df, now, q.get("q"), q.get("id"), watch.parse_days(q.get("days")))
    elif kind == "point":
        lat, lon, r = watch.parse_point(q.get("lat"), q.get("lon"), q.get("r"))
        out = watch.build_point(mode, df, now, MODES[mode], lat, lon, r, ev_fn)
        if out.get("characterization") and hasattr(watch.ADSB, "describe"):
            out["characterization"]["text"] = watch.ADSB.describe(out["characterization"], norm_lang(lang))
    elif kind == "site":
        site = q.get("site")
        if site not in SITES:
            raise watch.BadParam("site")
        v = site_verdict(df, site, now, stale, present_only=story)
        out = watch.build_site(df, site, now, v, ev_fn)
        for src, sv in v["sources"].items():
            if src in out["sources"]:
                out["sources"][src]["reason"] = source_reason(sv, lang)
        out["stale_min"] = {k: stale[k] for k in ("kineis", "cams", "cargo")}
        out["lat"], out["lon"] = site_position(df, site)
        out["mobile"] = bool(SITE_INFO[site].get("mobile"))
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
        if url.path == "/story":
            self.path = "/story.html" + (f"?{url.query}" if url.query else "")
        if not url.path.startswith("/api/"):
            return super().do_GET()
        # o pagina straina deschisa in acelasi browser nu poate porni cereri /api (de exemplu <img> spre
        # /api/watch/point, care in live face apeluri externe limitate pe zi)
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.send_error(403, "same origin only")
        q = {k: v[-1] for k, v in parse_qs(url.query).items()}
        mode = q.get("mode") if q.get("mode") in MODES else DEFAULT_MODE
        lang = norm_lang(q.get("lang"))
        try:
            if url.path == "/api/state":
                try:
                    window = float(q.get("window", CORRELATION_WINDOW_MIN))
                except ValueError:
                    window = CORRELATION_WINDOW_MIN
                window = min(max(window, 5), 240) if math.isfinite(window) else CORRELATION_WINDOW_MIN
                body, ctype, name = json.dumps(build_state(mode, lang, window), ensure_ascii=False), "application/json", None
            elif url.path.startswith("/api/watch/"):
                try:
                    data = build_watch(url.path.rsplit("/", 1)[1], mode, lang, q)
                except watch.BadParam as e:  # parametru invalid: 400 cu cheia mesajului, fara apel extern
                    return self._json(400, {"error": "bad_param", "code": e.code})
                body, ctype, name = json.dumps(data, ensure_ascii=False), "application/json", None
            elif url.path == "/api/sheet" and q.get("site") in SITES:
                body, ctype, name = build_sheet(mode, lang, q["site"], q.get("fmt", "md"))
            elif url.path == "/api/event":
                ev = build_event(mode, lang, q.get("file"), q.get("line"))
                if ev is None:
                    return self._json(404, {"error": "not_found"})
                body, ctype, name = json.dumps(ev, ensure_ascii=False), "application/json", None
            elif url.path == "/api/story" and q.get("case") in story_mod.CASES:
                story = story_mod.build_story(REPO, q["case"], lang, stale=STALE)
                body, ctype, name = json.dumps(clean(story), ensure_ascii=False), "application/json", None
            elif url.path == "/api/custody" and q.get("site") in SITES and SITE_INFO[q["site"]].get("mobile"):
                body, ctype, name = build_custody(mode, lang, q["site"], q.get("fmt", "md"))
            elif url.path == "/api/report" and q.get("site") in SITES and q.get("stage") in REPORT_STAGES:
                body, ctype, name = build_report_file(mode, lang, q["site"], q["stage"], q.get("fmt", "md"))
            else:
                return self.send_error(404)
        except Exception:  # o eroare de date nu opreste serverul; pagina arata ultima stare buna
            # cauza intreaga in jurnal (log_message filtreaza doar liniile de cerere reusite, vezi log_request)
            sys.stderr.write(f"TrueSignal: 500 on {url.path}?{url.query}\n{traceback.format_exc()}")
            sys.stderr.flush()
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

    def log_request(self, code="-", size="-"):  # fara o linie la fiecare reimprospatare reusita (2xx/3xx)
        if str(getattr(code, "value", code)).startswith(("4", "5")):
            super().log_request(code, size)
    # log_message si log_error raman nefiltrate: erorile si cauza lor apar in jurnal


# TLE-urile globului (web/tle/): la pornire si apoi la fiecare cateva ore, intr-un fir separat. tle.main() descarca
# doar daca copia are peste tle.MAX_AGE_H (20 h) si nu suprascrie copia buna la o eroare (fara retea, raspuns stricat).
TLE_EVERY_S = 3 * 3600


def refresh_tle_once() -> bool:
    """O incercare de reimprospatare; True daca copia locala e proaspata (adusa acum sau deja sub 20 h)."""
    try:
        return tle.main(force=False) == 0
    except Exception as e:  # nimic din firul TLE nu are voie sa opreasca serverul
        print(f"TLE: refresh failed ({e}); keeping the local copy", file=sys.stderr, flush=True)
        return False


def _tle_loop(stop: threading.Event) -> None:
    while not stop.is_set():
        refresh_tle_once()
        stop.wait(TLE_EVERY_S)


def start_tle_refresh() -> threading.Event | None:
    """Porneste firul TLE (daemon); TRUESIGNAL_TLE_REFRESH=0 il opreste (de exemplu pe scena, fara retea)."""
    if os.environ.get("TRUESIGNAL_TLE_REFRESH", "1") == "0":
        return None
    stop = threading.Event()
    threading.Thread(target=_tle_loop, args=(stop,), name="tle-refresh", daemon=True).start()
    return stop


def main() -> int:
    port = int(os.environ.get("TRUESIGNAL_PORT", "8501"))
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(WEB)))
    except OSError as e:
        if e.errno != errno.EADDRINUSE:
            raise
        # fara traceback: portul e ocupat, de obicei de un dashboard pornit deja
        print(f"TrueSignal: port {port} is already in use (probably a dashboard is already running). "
              f"Open http://127.0.0.1:{port}/ or start on another port: TRUESIGNAL_PORT={port + 1} ./dashboard/run.sh\n"
              f"TrueSignal: portul {port} e deja ocupat (probabil rulează deja un dashboard). "
              f"Deschide http://127.0.0.1:{port}/ sau pornește pe alt port: TRUESIGNAL_PORT={port + 1} ./dashboard/run.sh",
              file=sys.stderr, flush=True)
        return 1
    print(f"TrueSignal: http://127.0.0.1:{port}/  (mode {DEFAULT_MODE}; only on 127.0.0.1)", flush=True)
    start_tle_refresh()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
