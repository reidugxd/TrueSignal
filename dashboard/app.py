"""TrueSignal: dashboard de integritate (Galileo, Copernicus, Kineis, CAMS), cu verdict pe loc.

Pornire: vezi dashboard/README.md.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import pydeck as pdk
import streamlit as st

from events import SEVERITY, SITES, SOURCES, STATUSES, load_events
from plan import PLAN_FILE, load_plans, plan_key
from verdict import SITE_INFO, STALE_DEFAULT_MIN, sheet_markdown, site_verdict, verdict_sheet, worst

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DIRS = {
    "data/events (live)": REPO / "data" / "events",
    "data/events-drill (crisis drill)": REPO / "data" / "events-drill",
    "dashboard/mock (demo)": HERE / "mock",
}
MODE_INDEX = {"live": 0, "drill": 1, "mock": 2}

LABELS = {
    "galileo": "Galileo OSNMA",
    "copernicus": "Copernicus integrity",
    "kineis": "Kineis field telemetry",
    "cams": "CAMS plausibility",
    "egnos": "EGNOS integrity (extra)",
    "maritime": "Vessels without AIS (Sentinel-1 / GFW)",
}
# Atribuirea ceruta de GFW oriunde apar datele lor (maritime/README.md, „Atribuire”).
GFW_ATTRIBUTION = "Powered by [Global Fishing Watch](https://globalfishingwatch.org)."
COLORS = {"ok": "#1a9850", "warning": "#f39c12", "alert": "#d73027", "unknown": "#8c8c8c"}
ICONS = {"ok": "✅", "warning": "⚠️", "alert": "🚨", "unknown": "❔"}
RGB = {k: [int(v[i : i + 2], 16) for i in (1, 3, 5)] for k, v in COLORS.items()}

# Vechimea maxima a ultimului eveniment, pe sursa (C1). Peste ea, sursa devine `unknown`.
# galileo: galmon da o epoca la ~30-90 s; kineis: 15 min pe serial (afara: ~2 x intervalul dintre
# treceri, se schimba din bara laterala sau cu TRUESIGNAL_STALE_MIN); cams urmeaza kineis;
# copernicus: o verificare pe zi.
# Valorile implicite stau in verdict.py (STALE_DEFAULT_MIN), folosite si de drill/replay.py.
# Suprascriere din mediu, de exemplu TRUESIGNAL_STALE_MIN="kineis=200,cams=200".
for _item in filter(None, os.environ.get("TRUESIGNAL_STALE_MIN", "").split(",")):
    _k, _, _v = _item.partition("=")
    if _k.strip() in STALE_DEFAULT_MIN and _v.strip().isdigit():
        STALE_DEFAULT_MIN[_k.strip()] = int(_v)

st.set_page_config(page_title="TrueSignal", page_icon="🛰️", layout="wide")

# ---------- sidebar ----------
with st.sidebar:
    st.header("TrueSignal")
    default = os.environ.get("TRUESIGNAL_SOURCE", "live")
    keys = list(DIRS)
    choice = st.radio("Event source", keys, index=MODE_INDEX.get(default, 0))
    events_dir = DIRS[choice]
    st.caption(f"`{events_dir}`")
    site_choice = st.selectbox("Site", ["All sites"] + SITES,
                               format_func=lambda s: s if s == "All sites" else f"{SITE_INFO[s]['name']} ({s})")
    refresh = st.select_slider("Auto-refresh (s)", options=[0, 2, 5, 10, 30, 60], value=5,
                               help="0 = off")
    mock_mode = events_dir == DIRS["dashboard/mock (demo)"]
    drill_mode = events_dir == DIRS["data/events-drill (crisis drill)"]
    # Datele de proba si exercitiul au ore fixe: acolo „acum” e ceasul demo (ultimul eveniment din folder),
    # fara respingerea orelor din viitor. Pe mock limitele de vechime sunt oprite implicit; pe exercitiu
    # raman pornite, raportate la ceasul exercitiului.
    check_fresh = st.checkbox("Mark silent sources unknown (freshness limits)", value=not mock_mode,
                              help="Recommended for live data: a source that goes silent (jamming, "
                                   "module stopped) must not stay green.")
    with st.expander("Freshness limit per source (min)", expanded=False):
        stale_min = {s: st.number_input(LABELS[s], min_value=0, value=STALE_DEFAULT_MIN[s], step=1,
                                        key=f"stale_{s}", help="0 = off for this source")
                     for s in SOURCES}
    if not check_fresh:
        stale_min = {s: 0 for s in SOURCES}
    hide_sim = st.checkbox("Hide simulated events", value=False)


def badge(status: str, big: bool = False) -> str:
    size = "font-size:1.3em;padding:4px 16px;" if big else "padding:2px 10px;"
    return (f"<span style='background:{COLORS[status]};color:white;{size}"
            f"border-radius:10px;font-weight:600'>{status.upper()}</span>")


def details_text(src: str, d: dict) -> str:
    if src == "maritime":
        return (f"pass={d.get('pass_time', '–')} · detections={d.get('detections', '–')} · "
                f"with AIS={d.get('with_ais', '–')} · without AIS={d.get('without_ais', '–')}")
    if src == "kineis":
        return f"light={d.get('light', '–')} · counter={d.get('counter', '–')}"
    keep = {k: v for k, v in d.items() if k not in ("simulated", "drill")}
    return ", ".join(f"{k}={v}" for k, v in list(keep.items())[:3])


def fmt_t(t) -> str:
    return "–" if t is None else f"{pd.Timestamp(t):%Y-%m-%d %H:%M:%S} UTC"


def show_plan(plans: dict, status: str, source: str, where: str, expanded: bool = False) -> None:
    key = plan_key(plans, source, status)
    with st.expander(f"{ICONS[status]} Response plan: {LABELS[source]} {status} · {where}", expanded=expanded):
        if key in plans:
            st.markdown(plans[key])  # Markdown din repo (docs/response-plan.md), nu din evenimente
        else:
            st.warning(f"No section `plan:{key}` in `{PLAN_FILE.relative_to(REPO)}`.")


def render() -> None:
    now = datetime.now(timezone.utc)
    demo_clock = mock_mode or drill_mode
    if demo_clock:
        res = load_events(events_dir)
        if not res.events.empty:
            now = res.events["time"].max().to_pydatetime()
    else:
        res = load_events(events_dir, now=now)  # respinge `time` din viitor (C2)
    df = res.events
    if hide_sim and not df.empty:
        df = df[~df["simulated"]]
    plans = load_plans()
    clock = "drill clock" if drill_mode else "demo clock" if mock_mode else "wall clock"

    st.title("🛰️ TrueSignal: integrity monitor")
    st.caption(f"{clock.capitalize()} {now:%Y-%m-%d %H:%M:%S} UTC · {len(df)} events from "
               f"{len(res.files)} file(s) in `{events_dir.relative_to(REPO)}`"
               + (f" · auto-refresh every {refresh}s" if refresh else "")
               + (" · freshness limits off" if not any(stale_min.values()) else ""))
    if drill_mode:
        st.info("🧪 CRISIS DRILL: played attack (`drill/run_drill.sh`). Each event says whether it is "
                "simulated; real module outputs are replayed on the drill clock.")
    if not events_dir.is_dir():
        st.warning(f"Folder `{events_dir}` does not exist yet. All sources are `unknown`.")
    if not plans:
        st.warning(f"Response plan not found: `{PLAN_FILE.relative_to(REPO)}`.")

    # ---------- verdict pe loc ----------
    verdicts = {s: site_verdict(df, s, now, stale_min) for s in SITES}
    shown_sites = SITES if site_choice == "All sites" else [site_choice]
    overall = worst(verdicts[s]["status"] for s in shown_sites)
    st.markdown(f"**{'Overall' if site_choice == 'All sites' else 'Site verdict'}:** {badge(overall)}",
                unsafe_allow_html=True)

    st.subheader("Verdict per site")
    for col, s in zip(st.columns(len(shown_sites)), shown_sites):
        v = verdicts[s]
        info = SITE_INFO[s]
        with col.container(border=True):
            st.markdown(f"### {ICONS[v['status']]} {info['name']}")
            st.markdown(f"{badge(v['status'], big=True)} &nbsp; `{s}` · sources live: **{v['live']} of {v['total']}**",
                        unsafe_allow_html=True)
            st.caption(info["note"])
            rows = []
            for src, sv in v["sources"].items():
                scopes = " · ".join(f"{k}: {x['status']}" for k, x in sv["streams"].items()) or "no events"
                rows.append({"source": LABELS[src], "status": f"{ICONS[sv['status']]} {sv['status']}",
                             "since (UTC)": "–" if sv["since"] is None else f"{pd.Timestamp(sv['since']):%H:%M:%S}",
                             "site / global": scopes, "simulated": "🧪 yes" if sv["simulated"] else "",
                             "reason": sv["reason"]})
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
            if "maritime" in v["sources"]:
                st.caption("Vessel detections (Sentinel-1, ~3–5 days delay): " + GFW_ATTRIBUTION)
            for src, sv in v["sources"].items():
                if sv["status"] != "ok":
                    show_plan(plans, sv["status"], src, info["name"], expanded=sv["status"] == "alert")
            sheet = verdict_sheet(v, now, clock, str(events_dir.relative_to(REPO)), plans)
            stamp = f"{now:%Y%m%dT%H%M%SZ}"
            b1, b2 = st.columns(2)
            b1.download_button("⬇️ Verdict sheet (Markdown)", sheet_markdown(sheet),
                               file_name=f"verdict-{s}-{stamp}.md", mime="text/markdown", key=f"md_{s}",
                               use_container_width=True)
            b2.download_button("⬇️ Verdict sheet (JSON)", json.dumps(sheet, ensure_ascii=False, indent=1),
                               file_name=f"verdict-{s}-{stamp}.json", mime="application/json", key=f"js_{s}",
                               use_container_width=True)

    # ---------- starea surselor ----------
    # Pe un loc: sursele locului. Pe toate: pentru fiecare sursa, cea mai grava stare dintre locuri.
    states = {}
    for src in SOURCES:
        cands = [(verdicts[s]["sources"][src], s) for s in shown_sites if src in verdicts[s]["sources"]]
        if not cands:
            continue
        sv, s = max(cands, key=lambda c: SEVERITY[c[0]["status"]])
        states[src] = (sv, s)
    st.subheader("Sources")
    cols = st.columns(max(len(states), 1))
    for col, (src, (sv, s)) in zip(cols, states.items()):
        with col.container(border=True):
            st.markdown(f"**{ICONS[sv['status']]} {LABELS[src]}**")
            st.markdown(badge(sv["status"]), unsafe_allow_html=True)
            st.text(sv["reason"] or "–")  # text simplu: reason vine din fisiere, nu se interpreteaza Markdown (C4)
            st.caption(f"worst at: {SITE_INFO[s]['name']}" + (f" (via {sv['decided_by']} event)"
                                                               if sv.get("decided_by") else ""))
            stream = sv["streams"].get(sv.get("decided_by", ""))
            if stream:
                ev = stream["event"]
                extra = details_text(src, ev["details"])
                st.caption(f"{fmt_t(ev['time'])}" + (f" · {extra}" if extra else ""))
            if sv["simulated"]:
                st.markdown("🧪 **SIMULATED**")
            if src == "maritime":
                st.caption(GFW_ATTRIBUTION)
            n = sum(x["count"] for x in sv["streams"].values())
            st.caption(f"{n} event(s)")

    if site_choice != "All sites" and not df.empty:
        df = df[(df["site"] == site_choice) | df["site"].isna()]
    if df.empty:
        st.info("No valid events. Modules write to `data/events/<source>.jsonl` (see contracts/README.md).")
        show_rejected(res.rejected)
        return

    view = df.copy()
    view["sim"] = view["simulated"].map({True: "simulated", False: "real"})
    view["site_str"] = view["site"].fillna("global")
    view["time_str"] = view["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    view["details_str"] = [details_text(s, d) for s, d in zip(view["source"], view["details"])]

    # ---------- cronologie ----------
    st.subheader("Timeline")
    chart = (
        alt.Chart(view)
        .mark_point(size=160, filled=True, opacity=0.9)
        .encode(
            x=alt.X("time:T", title="time (UTC)", axis=alt.Axis(format="%H:%M"), scale=alt.Scale(type="utc")),
            y=alt.Y("source:N", sort=SOURCES, title=None),
            color=alt.Color("status:N", scale=alt.Scale(domain=STATUSES, range=[COLORS[k] for k in STATUSES])),
            shape=alt.Shape("sim:N", scale=alt.Scale(domain=["real", "simulated"], range=["circle", "triangle"]),
                            title="data"),
            tooltip=[alt.Tooltip("time_str:N", title="time (UTC)"), "source", alt.Tooltip("site_str:N", title="site"),
                     "status", "reason", "sim", alt.Tooltip("details_str:N", title="details")],
        )
        .properties(height=230)
    )
    st.altair_chart(chart, use_container_width=True)

    # kineis: valoarea luminii in timp (folosita si de CAMS)
    k = view[view["source"] == "kineis"].copy()
    k["light"] = pd.to_numeric(k["details"].map(lambda d: d.get("light")), errors="coerce")
    k = k.dropna(subset=["light"])
    if not k.empty:
        with st.expander("Kineis light sensor (raw 0–255)", expanded=False):
            line = alt.Chart(k).mark_line(point=True, color="#4575b4").encode(
                x=alt.X("time:T", title="time (UTC)", axis=alt.Axis(format="%H:%M"), scale=alt.Scale(type="utc")),
                y=alt.Y("light:Q", scale=alt.Scale(domain=[0, 255])),
                tooltip=[alt.Tooltip("time_str:N", title="time (UTC)"), "light:Q", "status", "reason"])
            st.altair_chart(line.properties(height=180), use_container_width=True)

    left, right = st.columns([3, 2])

    # ---------- alerte ----------
    with left:
        st.subheader("Alerts & warnings")
        al = view[view["status"].isin(["alert", "warning"])].sort_values("time", ascending=False)
        if al.empty:
            st.success("No alerts or warnings.")
        else:
            table = pd.DataFrame({
                "time (UTC)": al["time"].dt.strftime("%Y-%m-%d %H:%M:%S"),
                "site": al["site_str"],
                "source": al["source"],
                "status": al["status"].map(lambda s: f"{ICONS[s]} {s}"),
                "reason": al["reason"],
                "details": al["details_str"],
                "simulated": al["simulated"].map({True: "🧪 yes", False: ""}),
            })
            st.dataframe(table, hide_index=True, use_container_width=True)
            st.caption("Response steps for each alert type in this list (docs/response-plan.md):")
            seen = al.drop_duplicates(subset=["source", "status", "site_str"])
            for _, r in seen.iterrows():
                where = SITE_INFO[r["site"]]["name"] if isinstance(r["site"], str) else "all sites (global)"
                show_plan(plans, r["status"], r["source"], where)

    # ---------- harta ----------
    with right:
        st.subheader("Map")
        sites_df = pd.DataFrame([{
            "lon": SITE_INFO[s]["lon"], "lat": SITE_INFO[s]["lat"], "name": SITE_INFO[s]["name"], "site": s,
            "status": verdicts[s]["status"], "color": RGB[verdicts[s]["status"]] + [90],
            "label": f"{SITE_INFO[s]['name']}: {verdicts[s]['status'].upper()}",
        } for s in shown_sites])
        layers = [
            pdk.Layer("ScatterplotLayer", data=sites_df, get_position=["lon", "lat"], get_fill_color="color",
                      get_radius=6000, radius_min_pixels=18, radius_max_pixels=60, stroked=True,
                      get_line_color=[40, 40, 40], line_width_min_pixels=2, pickable=True),
            pdk.Layer("TextLayer", data=sites_df, get_position=["lon", "lat"], get_text="label", get_size=14,
                      get_color=[255, 196, 0], get_pixel_offset=[0, -34]),  # lizibil pe harta deschisa si inchisa
        ]
        geo = view.dropna(subset=["lat", "lon"]).copy()
        if not geo.empty:
            # cel mai recent eveniment pentru fiecare (sursa, loc)
            geo = geo.groupby(["source", "lat", "lon"], as_index=False).last()
            # surse diferite in acelasi loc: le decalam putin ca sa se vada toate
            offs = {s: i for i, s in enumerate(SOURCES)}
            geo["plon"] = geo["lon"] + geo["source"].map(offs) * 0.02
            geo["color"] = geo["status"].map(RGB)
            geo["time_str"] = geo["time"].dt.strftime("%H:%M UTC")
            geo["sim"] = geo["simulated"].map({True: "SIMULATED", False: "real"})
            geo["name"] = geo["source"] + ": " + geo["status"] + " (" + geo["sim"] + ")"
            geo["label"] = geo["reason"] + " · " + geo["time_str"]
            layers.append(pdk.Layer(
                "ScatterplotLayer", data=geo[["plon", "lat", "color", "name", "label"]],
                get_position=["plon", "lat"], get_fill_color="color", get_radius=1500,
                radius_min_pixels=6, radius_max_pixels=20, pickable=True, stroked=True,
                get_line_color=[255, 255, 255], line_width_min_pixels=1,
            ))
        # navele fara AIS de la ultima trecere Sentinel-1 a fiecarui loc (centre de celule de 0,01°)
        dark = []
        for s in shown_sites:
            mv = verdicts[s]["sources"].get("maritime")
            for kind, stream in (mv or {}).get("streams", {}).items():
                ev = stream["event"]
                for pos in (ev["details"] or {}).get("without_ais_positions") or []:
                    try:
                        dark.append({"lon": float(pos["lon"]), "lat": float(pos["lat"]),
                                     "name": f"vessel without AIS ({int(pos.get('detections', 1))} detection(s))",
                                     "label": f"Sentinel-1 pass {ev['details'].get('pass_time', '')} · GFW"
                                              + (" · SIMULATED" if ev["simulated"] else "")})
                    except (KeyError, TypeError, ValueError):
                        continue
        if dark:
            layers.append(pdk.Layer("ScatterplotLayer", data=pd.DataFrame(dark), get_position=["lon", "lat"],
                                    get_fill_color=[123, 50, 148], get_radius=400, radius_min_pixels=5,
                                    radius_max_pixels=12, stroked=True, get_line_color=[255, 255, 255],
                                    line_width_min_pixels=1, pickable=True))
        vs = pdk.ViewState(latitude=float(sites_df["lat"].mean()), longitude=float(sites_df["lon"].mean()),
                           zoom=7.6 if len(shown_sites) > 1 else 9)
        st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=vs, map_style=None,
                                 tooltip={"text": "{name}\n{label}"}))
        st.caption("Large circles: site verdict. Small dots: latest event per source with lat/lon. "
                   "Events without lat/lon (e.g. Galileo) count in the verdict but are not drawn."
                   + (" Purple dots: vessels without AIS at the latest Sentinel-1 pass. " + GFW_ATTRIBUTION
                      if dark else ""))

    with st.expander(f"All events ({len(view)})"):
        all_t = pd.DataFrame({
            "time (UTC)": view["time"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "site": view["site_str"],
            "source": view["source"], "status": view["status"], "reason": view["reason"],
            "lat": view["lat"], "lon": view["lon"], "simulated": view["simulated"],
            "details": view["details"].map(str), "file:line": view["file"] + ":" + view["line"].astype(str),
        }).iloc[::-1]
        st.dataframe(all_t, hide_index=True, use_container_width=True)

    show_rejected(res.rejected)


def show_rejected(rejected: list[dict]) -> None:
    if rejected:
        with st.expander(f"Ignored lines ({len(rejected)})"):
            st.dataframe(pd.DataFrame(rejected), hide_index=True, use_container_width=True)


if refresh:
    st.fragment(run_every=refresh)(render)()
else:
    render()
