"""Verdictul pe loc (contracts/README.md, „Verdictul pe loc”) si fisa verdictului pentru audit.

Pentru fiecare loc si sursa: ultimul eveniment al locului si ultimul eveniment global, separat, fiecare
cu limita lui de vechime. Starea sursei e cea mai grava dintre cele doua; verdictul locului e cea mai
grava dintre surse: alert > warning > unknown > ok.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from events import SEVERITY, SOURCES
from plan import plan_key

SITE_INFO = {
    "constanta-terminal": {
        "name": "Constanța port terminal",
        "lat": 44.155, "lon": 28.640,
        "sources": ["galileo", "copernicus", "maritime"],
        "note": "Cargo terminal. No field sensor here: Kineis/CAMS are not monitored at this site. "
                "Vessels without AIS: Sentinel-1 detections via Global Fishing Watch.",
    },
    "dobrogea-wind": {
        "name": "Dobrogea wind farm",
        "lat": 44.580, "lon": 28.550,
        "sources": ["galileo", "copernicus", "kineis", "cams"],
        "note": "Wind farm with the Kineis field kit (light sensor checked against CAMS).",
    },
}

# Ce stim ca NU acopera fiecare sursa (spus in fisa, ca sa nu para mai mult decat e).
LIMITS = {
    "galileo": "OSNMA authenticates navigation data, not ranging: short-delay replay/meaconing is not caught. "
               "Without a receiver on site, the global feed says nothing about the local signal. Not real time: a tag "
               "is verified at least 30 s later, and the clock is assumed (not checked) to be within 15 s of GST.",
    "copernicus": "Trust is in CDSE: tampering before the CREATE trace is not seen. Certificate chain not "
                  "verified to a root; the key is pinned instead.",
    "kineis": "The board has no clock: message time is unsigned (reception can lag a few minutes, up to about 15). "
              "Physical access to the board can extract the key.",
    "cams": "Light sensor is not calibrated; thresholds tuned on simulated data. Does not catch a replayed "
            "recording that follows the sun.",
    "egnos": "EGNOS v2 augments GPS L1 only (not Galileo, GLONASS or L5). Messages come over the internet "
             "(EDAS), not from a receiver on site: local jamming, spoofing or multipath are not seen, and SBAS L1 "
             "messages are not authenticated. The service area ends at 40° E (eastern Black Sea outside). "
             "Data are SIMULATED until the EDAS account is approved.",
    "maritime": "Large vessels only (Sentinel-1 ~20 m; most vessels under 15 m are missed). Not real time: "
                "GFW data arrive ~3-5 days after the pass, and Sentinel-1 does not pass every day nor always "
                "cover the whole area. AIS spoofing is not detected directly. Objects within 1 km of the shore "
                "are not classified. Positions are 0.01 deg cell centres. Never `alert`: one delayed source "
                "cannot support an alert. Non-commercial licence (CC BY-NC 4.0).",
}

# Vechimea maxima implicita a ultimului eveniment, pe sursa, in minute (C1). Peste ea, sursa e `unknown`.
# maritime: GFW publica trecerile Sentinel-1 cu ~3-5 zile intarziere, deci limita e 7 zile.
STALE_DEFAULT_MIN = {"galileo": 2, "kineis": 15, "cams": 15, "copernicus": 24 * 60, "egnos": 5,
                     "maritime": 7 * 24 * 60}


def worst(statuses) -> str:
    statuses = list(statuses)
    return max(statuses, key=SEVERITY.get) if statuses else "unknown"


def _stream_state(group: pd.DataFrame, limit_min: float, now: datetime) -> dict:
    """Starea unui sir de evenimente (o sursa, un loc sau global): ultimul eveniment, vechimea, de cand."""
    ev = group.iloc[-1]
    t = ev["time"].to_pydatetime()
    age_s = (now - t).total_seconds()
    status, reason = ev["status"], ev["reason"]
    stale = bool(limit_min) and age_s > limit_min * 60
    if stale:
        status = "unknown"
        reason = (f"stale (> {limit_min:g} min): last event {ev['status']} at {t:%Y-%m-%d %H:%M:%S} UTC")
        since = t + pd.Timedelta(minutes=limit_min)
    else:
        # de cand: primul eveniment din sirul final cu acelasi status
        st = group["status"].to_numpy()
        i = len(st) - 1
        while i > 0 and st[i - 1] == st[-1]:
            i -= 1
        since = group.iloc[i]["time"].to_pydatetime()
    return {"status": status, "reason": reason, "event": ev.to_dict(), "stale": stale,
            "since": since, "age_s": age_s, "count": len(group)}


def site_verdict(df: pd.DataFrame, site: str, now: datetime, stale_min: dict[str, float]) -> dict:
    """Verdictul unui loc. Intoarce {'status', 'sources': {src: {...}}, 'live', 'monitored'}."""
    info = SITE_INFO[site]
    scope = df[(df["site"] == site) | df["site"].isna()] if not df.empty else df
    present = set(scope["source"]) if not scope.empty else set()
    srcs = [s for s in SOURCES if s in info["sources"] or s in present]
    out = {}
    for s in srcs:
        streams = {}
        for kind, sub in (("site", scope[(scope["source"] == s) & (scope["site"] == site)] if not scope.empty else scope),
                          ("global", scope[(scope["source"] == s) & scope["site"].isna()] if not scope.empty else scope)):
            if not sub.empty:
                streams[kind] = _stream_state(sub, stale_min.get(s, 0), now)
        if not streams:
            out[s] = {"status": "unknown", "reason": "no events (monitored source is silent)", "streams": {},
                      "monitored": s in info["sources"], "since": None, "simulated": False}
            continue
        # cel mai grav sir decide; la egalitate, cel al locului (mai specific)
        kind = max(streams, key=lambda k: (SEVERITY[streams[k]["status"]], k == "site"))
        top = streams[kind]
        out[s] = {"status": top["status"], "reason": top["reason"], "streams": streams, "decided_by": kind,
                  "monitored": s in info["sources"], "since": top["since"],
                  "simulated": any(bool(v["event"].get("simulated")) for v in streams.values())}
    status = worst(v["status"] for v in out.values())
    live = sum(1 for v in out.values() if v["status"] != "unknown")
    return {"site": site, "status": status, "sources": out, "live": live, "total": len(out)}


# ---------------------------------------------------------------- fisa verdictului

EVIDENCE_KEYS = {
    "galileo": ["sats_failed", "sats_authenticated", "tags_ok", "tags_failed", "tesla_keys_failed", "pkid",
                "gst", "recording", "feed", "tampered_svid", "recorded_time"],
    "copernicus": ["product", "files_changed", "files_missing", "checks", "metadata_source", "files_checked",
                   "product_footprint"],
    "kineis": ["counter", "verified", "light", "raw", "time_unsigned", "osnma"],
    "cams": ["light", "ghi_clear_wm2", "ghi_allsky_wm2", "sun_elevation_deg", "ref_source", "kineis_counter",
             "kineis_time", "note"],
    "maritime": ["detections", "with_ais", "without_ais", "pass_time", "pass_time_resolution",
                 "without_ais_positions", "with_ais_cells", "with_ais_vessels", "dataset", "area", "interval",
                 "data_source", "attribution"],
    "egnos": ["geo_status", "geos", "data_source", "input", "location_source", "scenario", "window_s"],
}


def _iso(t) -> str | None:
    if t is None:
        return None
    return pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def verdict_sheet(v: dict, now: datetime, clock: str, events_dir: str, plans: dict[str, str]) -> dict:
    """Fisa verdictului (JSON): ce surse, ce stare, de cand, ce e simulat, ce dovezi, ce nu stim."""
    info = SITE_INFO[v["site"]]
    sources = []
    for s, sv in v["sources"].items():
        streams = []
        for kind, st in sv["streams"].items():
            ev = st["event"]
            d = ev.get("details") or {}
            streams.append({
                "scope": kind, "status": st["status"], "reason": st["reason"], "stale": st["stale"],
                "last_event_time": _iso(ev["time"]), "since": _iso(st["since"]),
                "events_in_scope": st["count"], "simulated": bool(ev.get("simulated")),
                "provenance": f"{ev.get('file')}:{ev.get('line')}",
                "evidence": {k: d[k] for k in EVIDENCE_KEYS.get(s, []) if k in d},
                **({"drill": d["drill"]} if "drill" in d else {}),
            })
        entry = {"source": s, "status": sv["status"], "reason": sv["reason"], "since": _iso(sv["since"]),
                 "monitored_at_site": sv["monitored"], "simulated": sv["simulated"], "streams": streams,
                 "known_limits": LIMITS.get(s, "")}
        if sv["status"] in ("alert", "warning", "unknown"):
            entry["response_plan_key"] = plan_key(plans, s, sv["status"])
        sources.append(entry)
    sim = [x["source"] for x in sources if x["simulated"]]
    return {
        "sheet": "TrueSignal verdict sheet",
        "site": v["site"], "site_name": info["name"], "site_lat": info["lat"], "site_lon": info["lon"],
        "verdict": v["status"],
        "sources_live": f"{v['live']} of {v['total']}",
        "generated_at": _iso(datetime.now(timezone.utc)),
        "evaluated_at": _iso(now), "clock": clock, "events_dir": events_dir,
        "rule": "worst of the site's sources; per source, worst of the latest site event and the latest global "
                "event, each with its freshness limit (alert > warning > unknown > ok)",
        "simulated_sources": sim,
        "sources": sources,
        "human_decision": "TrueSignal gives the verdict and the evidence; the operator decides. "
                          "Confirmed by: ________ at ________",
        "disclaimer": "Evidence draft for audit and incident reporting; not NIS2 compliance.",
        "response_plan": {x["response_plan_key"]: plans.get(x["response_plan_key"], "")
                          for x in sources if "response_plan_key" in x},
    }


def sheet_markdown(sheet: dict) -> str:
    L = [f"# Verdict sheet: {sheet['site_name']} (`{sheet['site']}`)", "",
         f"- **Verdict:** `{sheet['verdict']}` · sources live: {sheet['sources_live']}",
         f"- Evaluated at: {sheet['evaluated_at']} ({sheet['clock']}) · generated {sheet['generated_at']}",
         f"- Events: `{sheet['events_dir']}`",
         f"- Rule: {sheet['rule']}",
         f"- Simulated sources: {', '.join(sheet['simulated_sources']) or 'none'}", "",
         "| Source | Status | Since (UTC) | Scope | Simulated | Reason |", "| --- | --- | --- | --- | --- | --- |"]
    for x in sheet["sources"]:
        scopes = ", ".join(f"{s['scope']}={s['status']}" for s in x["streams"]) or "none"
        reason = str(x["reason"]).replace("|", "/").replace("\n", " ")
        L.append(f"| {x['source']} | `{x['status']}` | {x['since'] or '–'} | {scopes} | "
                 f"{'yes' if x['simulated'] else 'no'} | {reason} |")
    L += ["", "## Evidence per source", ""]
    for x in sheet["sources"]:
        L.append(f"### {x['source']}: `{x['status']}`")
        for s in x["streams"]:
            L.append(f"- {s['scope']}: `{s['status']}`, last event {s['last_event_time']}, since {s['since']}, "
                     f"{s['events_in_scope']} event(s), {'SIMULATED' if s['simulated'] else 'real'}, "
                     f"from `{s['provenance']}`")
            if s["evidence"]:
                L.append(f"  - evidence: `{json.dumps(s['evidence'], ensure_ascii=False)[:600]}`")
            if s.get("drill"):
                L.append(f"  - drill: `{json.dumps(s['drill'], ensure_ascii=False)[:400]}`")
        if not x["streams"]:
            L.append("- no events")
        L.append(f"- what we do not know: {x['known_limits']}")
        L.append("")
    if sheet["response_plan"]:
        L += ["## Response plan (docs/response-plan.md)", ""]
        for k, text in sheet["response_plan"].items():
            L += [text.strip(), ""]
    if any(x["source"] == "maritime" for x in sheet["sources"]):
        L += ["Vessel detections: Powered by Global Fishing Watch. https://globalfishingwatch.org", ""]
    L += ["## Decision", "", sheet["human_decision"], "", f"_{sheet['disclaimer']}_", ""]
    return "\n".join(L)
