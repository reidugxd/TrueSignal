"""Ajutor pentru drill/run_drill.sh: pune iesirea REALA a modulelor pe ceasul exercitiului.

Nu inventeaza evenimente. Ia liniile scrise de module si schimba doar:
  - `time`: ora pe ceasul exercitiului (ora originala ramane in details.drill.original_time);
  - `site`: locul pe care il joaca evenimentul (sau global);
  - la Copernicus: lat/lon trec din amprenta produsului in details.drill.product_footprint.

Subcomenzi:
  galileo   IN OUT --t0 T --anchor first|first-alert --anchor-at MIN --until MIN [--after MIN] [--site S]
  copernicus IN OUT --t0 T --at MIN [--site S] [--simulated]
  window    IN OUT --t0 T --until MIN [--after MIN]   copiaza liniile cu ora in fereastra (deja pe ceasul exercitiului)
  maritime  IN OUT --t0 T --at MIN [--lag-days 3] [--last-only]   trecerile GFW, cu intarzierea lor
  adsb      IN OUT --t0 T --from MIN --until MIN [--every 5]   citirea adsb/monitor.py --sample, repetata pe ceas
  cams      IN KINEIS OUT    copiaza liniile noi din IN, cu `site` luat din mesajul kineis verificat
  verdict   DIR [--json] [--at T]   verdictul pe loc, cu acelasi cod ca dashboard-ul (ruleaza cu dashboard/.venv)
  plan      DIR              pasii de raspuns pentru sursele in alerta (docs/response-plan.md)
  correlate DIR [--expect SITE=TIP:INCREDERE[:SURSA+SURSA...],...]   corelarile (dashboard/verdict.py, correlate)
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Bucharest")  # doar pentru afisare: evenimentele raman in UTC

REPO = Path(__file__).resolve().parent.parent
SUBFRAME_S = 30  # un subcadru Galileo I/NAV = 30 s GST


def parse_t(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip().startswith("{")]


def append(out: Path, events: list[dict]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def cmd_galileo(a) -> int:
    evs = read_jsonl(Path(a.inp))
    if not evs:
        sys.exit(f"EROARE: {a.inp} nu are evenimente Galileo")
    if a.anchor == "first-alert":
        idx = next((i for i, e in enumerate(evs) if e["status"] == "alert"), None)
        if idx is None:
            sys.exit("EROARE: rularea cu --tamper-svid nu a dat nicio alerta")
    else:  # primul subcadru verificat (dupa pornirea OSNMAlib)
        idx = next((i for i, e in enumerate(evs) if e["status"] == "ok"), 0)
    t0 = parse_t(a.t0)
    anchor = t0 + timedelta(minutes=a.anchor_at)
    lo = t0 + timedelta(minutes=a.after) if a.after is not None else None
    hi = t0 + timedelta(minutes=a.until)
    out = []
    for i, e in enumerate(evs):
        t = anchor + timedelta(seconds=(i - idx) * SUBFRAME_S)
        if t > hi or (lo is not None and t <= lo):
            continue
        e = dict(e)
        d = dict(e.get("details") or {})
        d["drill"] = {"original_time": e["time"], "subframe_index": i,
                      "note": "real OSNMAlib output on a real recording, replayed on the drill clock"}
        e["details"] = d
        e["time"] = iso(t)
        if a.site:
            e["site"] = a.site
        else:
            e.pop("site", None)
        out.append(e)
    append(Path(a.out), out)
    st = {}
    for e in out:
        st[e["status"]] = st.get(e["status"], 0) + 1
    print(f"  galileo {'site=' + a.site if a.site else 'global'}: {len(out)} subcadre "
          f"({', '.join(f'{k}={v}' for k, v in sorted(st.items())) or '-'}), "
          f"ultimul {out[-1]['time'] + ' ' + out[-1]['status'] if out else '-'}")
    return 0


def cmd_copernicus(a) -> int:
    lines = [x for x in Path(a.inp).read_text(encoding="utf-8").splitlines() if x.strip().startswith("{")]
    if not lines:
        sys.exit(f"EROARE: cop_verify.py nu a dat un eveniment in {a.inp}")
    e = json.loads(lines[-1])
    d = dict(e.get("details") or {})
    drill = {"original_time": e["time"],
             "note": "real cop_verify.py result; the product (tile in the name) stands in for the site's image"}
    if "lat" in e:
        drill["product_footprint"] = {"lat": e.pop("lat"), "lon": e.pop("lon")}
    if getattr(a, "as_global", False) and e.pop("site", None):
        drill["site_note"] = ("cop_verify.py set site from the product footprint (T35TPJ covers the port, not the "
                              "wind farm); the drill makes the original global so it stands in for both sites")
    if a.simulated:
        d["simulated"] = True
        drill["attack"] = "copy modified on purpose by cop_verify.py tamper (staged attack)"
    d["drill"] = drill
    e["details"] = d
    e["time"] = iso(parse_t(a.t0) + timedelta(minutes=a.at))
    if a.site:
        e["site"] = a.site
        sys.path.insert(0, str(REPO / "dashboard"))
        try:
            from verdict import SITE_INFO  # noqa: PLC0415
            e["lat"], e["lon"] = SITE_INFO[a.site]["lat"], SITE_INFO[a.site]["lon"]
        except ImportError:
            pass
    append(Path(a.out), [e])
    print(f"  copernicus {'site=' + a.site if a.site else 'global'}: {e['status']}: {e['reason']}")
    return 0


def cmd_window(a) -> int:
    """Evenimente generate deja pe ceasul exercitiului (de exemplu egnos/simulate.py --start): doar le dozam pe pasi."""
    t0 = parse_t(a.t0)
    lo = t0 + timedelta(minutes=a.after) if a.after is not None else None
    hi = t0 + timedelta(minutes=a.until)
    out = [e for e in read_jsonl(Path(a.inp))
           if parse_t(e["time"]) <= hi and (lo is None or parse_t(e["time"]) > lo)]
    append(Path(a.out), out)
    st = {}
    for e in out:
        st[e["status"]] = st.get(e["status"], 0) + 1
    print(f"  {a.label}: {len(out)} evenimente ({', '.join(f'{k}={v}' for k, v in sorted(st.items())) or '-'}), "
          f"ultimul {out[-1]['time'] + ' ' + out[-1]['status'] if out else '-'}")
    return 0


def cmd_maritime(a) -> int:
    """maritime/gfw.py: o trecere Sentinel-1 pe eveniment. Pastram distanta dintre treceri si o intarziere
    realista: ultima trecere e la (T0 + at) - lag zile, cum ar aparea in GFW la minutul `at` al exercitiului."""
    evs = read_jsonl(Path(a.inp))
    if not evs:
        sys.exit(f"EROARE: {a.inp} nu are evenimente maritime")
    evs.sort(key=lambda e: e["time"])
    if a.last_only:
        evs = evs[-1:]
    shift = (parse_t(a.t0) + timedelta(minutes=a.at) - timedelta(days=a.lag_days)) - parse_t(evs[-1]["time"])
    out = []
    for e in evs:
        e = dict(e)
        d = dict(e.get("details") or {})
        d["drill"] = {"original_time": e["time"], "original_pass_time": d.get("pass_time"),
                      "lag_days": a.lag_days,
                      "note": "real maritime/gfw.py output; pass moved to the drill clock, keeping the GFW delay"}
        e["time"] = iso(parse_t(e["time"]) + shift)
        if d.get("pass_time"):
            d["pass_time"] = e["time"]
        e["details"] = d
        out.append(e)
    append(Path(a.out), out)
    for e in out:
        print(f"  maritime site={e.get('site', 'global')}: trecere {e['time']} {e['status']}: "
              f"{e['details'].get('detections')} nave, {e['details'].get('without_ais')} fara AIS")
    return 0


def cmd_adsb(a) -> int:
    """adsb/monitor.py --sample: o citire reala a modulului (summarize() pe un raspuns adsb.lol de proba). Monitorul
    real citeste la fiecare `--interval` secunde; aici aceeasi citire e pusa pe ceasul exercitiului la fiecare
    `--every` minute, intre `--from` si `--until` (inclusiv). Nimic altceva nu se schimba."""
    evs = read_jsonl(Path(a.inp))
    if not evs:
        sys.exit(f"EROARE: {a.inp} nu are evenimente adsb")
    src = evs[-1]
    t0 = parse_t(a.t0)
    out, m = [], a.start
    while m <= a.until + 1e-9:
        e = json.loads(json.dumps(src))
        d = e.setdefault("details", {})
        d["drill"] = {"original_time": src["time"], "minute": m, "interval_min": a.every,
                      "note": "real adsb/monitor.py reading on a sample response, repeated on the drill clock "
                              "as the monitor would read every few minutes"}
        e["time"] = iso(t0 + timedelta(minutes=m))
        out.append(e)
        m += a.every
    append(Path(a.out), out)
    d = src.get("details") or {}
    print(f"  adsb site={src.get('site', 'global')}: {len(out)} citiri {src['status']} "
          f"({parse_t(out[0]['time']).astimezone(TZ):%H:%M}..{parse_t(out[-1]['time']).astimezone(TZ):%H:%M} ora Romaniei): "
          f"{d.get('n_degraded')} din "
          f"{d.get('n_with_integrity')} avioane degradate, Kp {d.get('kp')}")
    return 0


def cmd_cams(a) -> int:
    """cams/check.py nu copiaza `site` din evenimentul kineis: fara asta, alerta CAMS a unui loc ar fi globala."""
    sites = {}
    for k in read_jsonl(Path(a.kineis)):
        d = k.get("details") or {}
        sites[(k.get("time"), d.get("counter"))] = k.get("site")
    out = Path(a.out)
    have = {(e["time"], (e.get("details") or {}).get("kineis_counter")) for e in read_jsonl(out)} if out.exists() else set()
    new = []
    for e in read_jsonl(Path(a.inp)):
        d = e.get("details") or {}
        key = (e["time"], d.get("kineis_counter"))
        if key in have:
            continue
        site = sites.get((d.get("kineis_time"), d.get("kineis_counter")))
        if site:
            e["site"] = site
        d["drill"] = {"note": "real cams/check.py output; `site` copied from the source kineis event"}
        e["details"] = d
        new.append(e)
    append(out, new)
    print(f"  cams: {len(new)} evenimente noi ({', '.join(sorted({e['status'] for e in new})) or '-'}), "
          f"site din mesajul kineis")
    return 0


def _verdicts(directory: Path, at: str | None = None):
    """Verdictele pe locurile vizibile. Cu `at`, doar evenimentele pana la acel moment, cu „acum” = `at`
    (pasii unei povesti). Intr-un folder de poveste (story.json), doar sursele care au evenimente."""
    sys.path.insert(0, str(REPO / "dashboard"))
    from events import load_events  # noqa: PLC0415
    from verdict import STALE_DEFAULT_MIN as STALE, site_verdict, visible_sites  # noqa: PLC0415

    res = load_events(directory)
    story = (directory / "story.json").exists()
    if at:
        cut = parse_t(at)
        # dovada intarziata (de exemplu Sentinel-1 prin GFW, publicata dupa zile) nu exista inca la ora pasului
        avail = res.events["details"].map(lambda d: (d or {}).get("available_at") or "")
        res.events = res.events[(res.events["time"] <= cut) & ((avail == "") | (avail <= at))].reset_index(drop=True)
        now = cut
    else:
        now = res.events["time"].max().to_pydatetime() if not res.events.empty else datetime.now(timezone.utc)
    sites = visible_sites(res.events, only_with_events=story)
    return now, {s: site_verdict(res.events, s, now, STALE, present_only=story) for s in sites}, res


def cmd_verdict(a) -> int:
    now, vs, res = _verdicts(Path(a.dir), a.at)
    if a.json:
        print(json.dumps({s: {"status": v["status"], "sources": {k: x["status"] for k, x in v["sources"].items()}}
                          for s, v in vs.items()}))
        return 0
    print(f"  ceasul exercitiului: {now.astimezone(TZ):%Y-%m-%d %H:%M:%S} ora Romaniei ({now:%H:%M:%S} UTC) · {len(res.events)} evenimente"
          + (f" · {len(res.rejected)} linii ignorate" if res.rejected else ""))
    for s, v in vs.items():
        parts = ", ".join(f"{src}={sv['status']}" + ("*" if sv["simulated"] else "")
                          for src, sv in v["sources"].items())
        print(f"  VERDICT {s:20s} {v['status'].upper():8s} ({parts})")
    print("  (* = include date simulate)")
    bad = []
    for item in filter(None, (a.expect or "").split(",")):
        key, _, want = item.partition("=")
        site, _, src = key.partition(".")
        if site not in vs:
            got = "absent"
        else:
            got = vs[site]["status"] if not src else vs[site]["sources"].get(src, {}).get("status", "absent")
        if got != want:
            bad.append(f"{key}: astept {want}, este {got}")
    if bad:
        print("  VERIFICARE ESUATA: " + "; ".join(bad))
        return 1
    if a.expect:
        print(f"  verificare: verdictele asteptate ({a.expect})")
    return 0


def cmd_plan(a) -> int:
    sys.path.insert(0, str(REPO / "dashboard"))
    from plan import load_plans, plan_key  # noqa: PLC0415

    _, vs, _ = _verdicts(Path(a.dir), getattr(a, "at", None))
    plans = load_plans()
    shown = set()
    for s, v in vs.items():
        for src, sv in v["sources"].items():
            if sv["status"] == "ok":
                continue
            key = plan_key(plans, src, sv["status"])
            print(f"\n=== {s}: {src} {sv['status']} -> docs/response-plan.md, plan:{key}")
            if key in shown:
                print("  (aceiasi pasi ca mai sus)")
                continue
            shown.add(key)
            for line in plans.get(key, "LIPSESTE din docs/response-plan.md").splitlines():
                print("  " + line)
    return 0


def cmd_correlate(a) -> int:
    """Corelarile pe loc, cu acelasi cod ca dashboard-ul. --expect cere ca o corelare sa existe (tip si incredere)."""
    sys.path.insert(0, str(REPO / "dashboard"))
    from verdict import correlate  # noqa: PLC0415

    now, vs, res = _verdicts(Path(a.dir), a.at)
    found = {}
    for s in vs:
        for c in correlate(res.events, s, now, a.window):
            found[(s, c["type"])] = c
            srcs = ", ".join(f"{x['source']}={x['status']} din {x['since'].astimezone(TZ):%H:%M}" + (" (trecere intarziata)" if x["delayed"] else "")
                             for x in c["sources"])
            print(f"  CORELARE {s:20s} {c['type']:18s} incredere {c['confidence']:6s} ({srcs})")
            print(f"           {c['title']['ro']} · plan:{c['plan_key']}")
    if not found:
        print("  nicio corelare")
    bad = []
    for item in filter(None, (a.expect or "").split(",")):
        site, _, rest = item.partition("=")
        kind, _, rest = rest.partition(":")
        conf, _, srcs = rest.partition(":")
        c = found.get((site, kind))
        if c is None:
            bad.append(f"{site}: astept corelarea {kind}, lipseste")
        elif conf and c["confidence"] != conf:
            bad.append(f"{site} {kind}: astept incredere {conf}, este {c['confidence']}")
        elif srcs:
            missing = set(srcs.split("+")) - {x["source"] for x in c["sources"]}
            if missing:
                bad.append(f"{site} {kind}: lipsesc sursele {', '.join(sorted(missing))}")
    if bad:
        print("  VERIFICARE ESUATA: " + "; ".join(bad))
        return 1
    if a.expect:
        print(f"  verificare: corelarile asteptate ({a.expect})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("galileo")
    g.add_argument("inp"), g.add_argument("out")
    g.add_argument("--t0", required=True)
    g.add_argument("--anchor", choices=["first", "first-alert"], default="first")
    g.add_argument("--anchor-at", type=float, default=0.0, help="minutul din exercitiu al subcadrului ancora")
    g.add_argument("--after", type=float, default=None, help="doar subcadrele de dupa acest minut")
    g.add_argument("--until", type=float, required=True, help="doar subcadrele pana la acest minut")
    g.add_argument("--site", default=None)
    c = sub.add_parser("copernicus")
    c.add_argument("inp"), c.add_argument("out")
    c.add_argument("--t0", required=True)
    c.add_argument("--at", type=float, required=True)
    c.add_argument("--site", default=None)
    c.add_argument("--global", dest="as_global", action="store_true",
                   help="scoate `site` pus de cop_verify.py (amprenta), ca originalul sa conteze la ambele locuri")
    c.add_argument("--simulated", action="store_true")
    w = sub.add_parser("window")
    w.add_argument("inp"), w.add_argument("out")
    w.add_argument("--t0", required=True)
    w.add_argument("--after", type=float, default=None)
    w.add_argument("--until", type=float, required=True)
    w.add_argument("--label", default="evenimente")
    mt = sub.add_parser("maritime")
    mt.add_argument("inp"), mt.add_argument("out")
    mt.add_argument("--t0", required=True)
    mt.add_argument("--at", type=float, required=True)
    mt.add_argument("--lag-days", type=float, default=3.0)
    mt.add_argument("--last-only", action="store_true")
    ad = sub.add_parser("adsb")
    ad.add_argument("inp"), ad.add_argument("out")
    ad.add_argument("--t0", required=True)
    ad.add_argument("--from", dest="start", type=float, required=True, help="minutul primei citiri")
    ad.add_argument("--until", type=float, required=True, help="minutul ultimei citiri (inclusiv)")
    ad.add_argument("--every", type=float, default=5.0, help="minute intre citiri (monitorul: --interval 300)")
    m = sub.add_parser("cams")
    m.add_argument("inp"), m.add_argument("kineis"), m.add_argument("out")
    v = sub.add_parser("verdict")
    v.add_argument("dir")
    v.add_argument("--json", action="store_true")
    v.add_argument("--expect", default="", help="de exemplu constanta-terminal=alert,dobrogea-wind.kineis=ok")
    v.add_argument("--at", default=None, help="verdictul la acest moment (UTC, 2026-11-27T03:15:00Z)")
    co = sub.add_parser("correlate")
    co.add_argument("dir")
    co.add_argument("--window", type=float, default=30.0, help="fereastra de corelare, in minute")
    co.add_argument("--expect", default="", help="de exemplu constanta-terminal=gnss_interference:high")
    co.add_argument("--at", default=None, help="corelarile la acest moment (UTC)")
    p = sub.add_parser("plan")
    p.add_argument("dir")
    a = ap.parse_args()
    return {"galileo": cmd_galileo, "copernicus": cmd_copernicus, "cams": cmd_cams, "adsb": cmd_adsb, "window": cmd_window, "maritime": cmd_maritime, "verdict": cmd_verdict, "plan": cmd_plan,
            "correlate": cmd_correlate}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
