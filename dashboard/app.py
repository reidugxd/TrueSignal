"""TrueSignal: dashboard de integritate (Galileo, Copernicus, Kineis, CAMS), cu verdict pe loc.

Pornire: vezi dashboard/README.md. Aspectul (tema intunecata) sta in .streamlit/config.toml si style.css.
"""

from __future__ import annotations

import json
import math
import os
from datetime import datetime, timedelta, timezone
from html import escape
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
# mod -> (eticheta, folderul cu evenimente)
MODES = {
    "live": ("Live", REPO / "data" / "events"),
    "drill": ("Drill", REPO / "data" / "events-drill"),
    "mock": ("Mock", HERE / "mock"),
}

LABELS = {
    "galileo": "Galileo OSNMA",
    "copernicus": "Copernicus integrity",
    "kineis": "Kineis field telemetry",
    "cams": "CAMS plausibility",
    "egnos": "EGNOS integrity (extra)",
    "maritime": "Vessels without AIS",
}
# etichete scurte pentru benzile cronologiei
LANES = {"galileo": "Galileo", "copernicus": "Copernicus", "kineis": "Kineis", "cams": "CAMS",
         "egnos": "EGNOS", "maritime": "Vessels (GFW)"}
# Atribuirea ceruta de GFW oriunde apar datele lor (maritime/README.md, „Atribuire”).
GFW_URL = "https://globalfishingwatch.org"
GFW_ATTRIBUTION = f"Powered by [Global Fishing Watch]({GFW_URL})."
GFW_HTML = f'Powered by <a href="{GFW_URL}" target="_blank">Global Fishing Watch</a>.'

# Paleta (aceeasi ca in style.css si .streamlit/config.toml)
COLORS = {"ok": "#3FB68B", "warning": "#D9A441", "alert": "#E5534B", "unknown": "#8B96A3"}
TEXT, TEXT_2, BORDER, ACCENT = "#E6EDF3", "#9AA7B4", "#243140", "#6CB4D9"
DARK_VESSEL = "#B38BD9"  # nave fara AIS pe harta
RGB = {k: [int(v[i : i + 2], 16) for i in (1, 3, 5)] for k, v in COLORS.items()}
MAP_STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"  # CARTO, fara token
FONT = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
WINDOWS = {"1 h": 1, "6 h": 6, "24 h": 24, "All": None}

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

st.set_page_config(page_title="TrueSignal · Integrity monitor", page_icon=":material/satellite_alt:",
                   layout="wide", initial_sidebar_state="expanded")
st.html(f"<style>{(HERE / 'style.css').read_text(encoding='utf-8')}</style>")

# ---------- bara laterala: sursa datelor, locul, setarile ----------
with st.sidebar:
    default = os.environ.get("TRUESIGNAL_SOURCE", "live")
    mode = st.radio("Data source", list(MODES), index=list(MODES).index(default) if default in MODES else 0,
                    format_func=lambda m: MODES[m][0])
    events_dir = MODES[mode][1]
    st.caption(f"`{events_dir.relative_to(REPO)}`")
    site_choice = st.selectbox("Site", ["All sites"] + SITES,
                               format_func=lambda s: s if s == "All sites" else SITE_INFO[s]["name"])
    mock_mode, drill_mode = mode == "mock", mode == "drill"
    with st.expander("Settings", icon=":material/tune:"):
        refresh = st.select_slider("Auto-refresh (s)", options=[0, 2, 5, 10, 30, 60], value=5, help="0 = off")
        # Datele de proba si exercitiul au ore fixe: acolo „acum” e ceasul demo (ultimul eveniment din folder),
        # fara respingerea orelor din viitor. Pe mock limitele de vechime sunt oprite implicit; pe exercitiu
        # raman pornite, raportate la ceasul exercitiului.
        check_fresh = st.checkbox("Mark silent sources unknown", value=not mock_mode,
                                  help="Freshness limits. Recommended for live data: a source that goes silent "
                                       "(jamming, module stopped) must not stay green.")
        st.markdown('<p class="ts-label">Freshness limit per source (min)</p>', unsafe_allow_html=True)
        stale_min = {s: st.number_input(LABELS[s], min_value=0, value=STALE_DEFAULT_MIN[s], step=1,
                                        key=f"stale_{s}", help="0 = off for this source")
                     for s in SOURCES}
        hide_sim = st.checkbox("Hide simulated events", value=False)
    if not check_fresh:
        stale_min = {s: 0 for s in SOURCES}


# ---------- piese de HTML (tot ce vine din evenimente trece prin escape: C4) ----------

def pill(status: str) -> str:
    return f'<span class="ts-pill {status}"><span class="ts-dot {status}"></span>{status}</span>'


def status_text(status: str) -> str:
    return f'<span class="ts-status {status}"><span class="ts-dot {status}"></span>{status}</span>'


SIM_TAG = '<span class="ts-sim" title="simulated data">Simulated</span>'


def section(title: str, hint: str = "") -> None:
    st.html(f'<div class="ts-section"><p class="ts-label">{title}</p>'
            + (f'<span class="ts-hint">{hint}</span>' if hint else "") + "</div>")


def notice(label: str, text_html: str, warn: bool = False) -> None:
    st.html(f'<div class="ts-notice{" warn" if warn else ""}"><span class="ts-label">{label}</span>'
            f"<span>{text_html}</span></div>")


def fmt_age(seconds: float | None) -> str:
    if seconds is None:
        return "–"
    s = max(int(seconds), 0)
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min"
    if s < 86400:
        return f"{s // 3600} h {s % 3600 // 60:02d} min"
    return f"{s // 86400} d {s % 86400 // 3600} h"


def fit_view(lats: list[float], lons: list[float], w_px: int = 440, h_px: int = 380, pad: float = 1.8,
             max_zoom: float = 9.5) -> pdk.ViewState:
    """Vederea initiala a hartii: toate punctele incap, cu margine (Web Mercator, aproximat)."""
    lat0, lat1, lon0, lon1 = min(lats), max(lats), min(lons), max(lons)
    lat_c, lon_c = (lat0 + lat1) / 2, (lon0 + lon1) / 2
    lon_span = max(lon1 - lon0, 0.15) * pad
    lat_span = max(lat1 - lat0, 0.15) * pad / math.cos(math.radians(lat_c))
    # deck.gl: lumea are 512 px la zoom 0
    zoom = min(math.log2(w_px * 360 / (512 * lon_span)), math.log2(h_px * 360 / (512 * lat_span)), max_zoom)
    return pdk.ViewState(latitude=lat_c, longitude=lon_c, zoom=round(zoom, 2))


def fmt_hms(t) -> str:
    return "–" if t is None else f"{pd.Timestamp(t):%H:%M:%S}"


def details_text(src: str, d: dict) -> str:
    if src == "maritime":
        return (f"pass={d.get('pass_time', '–')} · detections={d.get('detections', '–')} · "
                f"with AIS={d.get('with_ais', '–')} · without AIS={d.get('without_ais', '–')}")
    if src == "kineis":
        return f"light={d.get('light', '–')} · counter={d.get('counter', '–')}"
    keep = {k: v for k, v in d.items() if k not in ("simulated", "drill")}
    return ", ".join(f"{k}={v}" for k, v in list(keep.items())[:3])


def source_row(src: str, sv: dict) -> dict:
    """Ce arata un rand de sursa: varsta ultimului eveniment, de unde vine starea, detaliile."""
    top = sv["streams"].get(sv.get("decided_by", ""))
    scope = f"{sv['decided_by']} event" if top else "no events"
    if top and len(sv["streams"]) > 1:
        other = next(k for k in sv["streams"] if k != sv["decided_by"])
        scope += f" · {other} {sv['streams'][other]['status']}"
    details = details_text(src, top["event"]["details"]) if top else ""
    return {"age": fmt_age(top["age_s"]) if top else "–", "scope": scope, "details": details,
            "count": sum(x["count"] for x in sv["streams"].values())}


def site_table(v: dict) -> str:
    rows = []
    for src, sv in v["sources"].items():
        r = source_row(src, sv)
        tip = escape(sv["reason"] + (f"\n{r['details']}" if r["details"] else ""), quote=True)
        rows.append(
            f"<tr><td>{status_text(sv['status'])}</td>"
            f"<td title='{tip}'><span class='ts-src'>{escape(LABELS[src])}</span>"
            f"{' &nbsp;' + SIM_TAG if sv['simulated'] else ''}"
            f"<div class='ts-clamp ts-reason'>{escape(sv['reason'] or '–')}</div></td>"
            f"<td class='ts-num'>{r['age']}<span class='ts-sub'>since {fmt_hms(sv['since'])}</span>"
            f"<span class='ts-sub ts-sans'>{escape(r['scope'])}</span></td></tr>")
    return ("<table class='ts-table'><colgroup><col style='width:104px'><col><col style='width:132px'></colgroup>"
            "<thead><tr><th>Status</th><th>Source · reason</th><th>Last event</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table>")


def dark_chart(chart: alt.Chart) -> alt.Chart:
    return (chart.configure(background="transparent", font=FONT)
            .configure_view(stroke=None)
            .configure_axis(labelColor=TEXT_2, titleColor=TEXT_2, domainColor=BORDER, tickColor=BORDER,
                            gridColor=BORDER, labelFontSize=11, titleFontSize=11, titleFontWeight=500)
            .configure_legend(labelColor=TEXT_2, titleColor=TEXT_2, labelFontSize=11, titleFontSize=10,
                              orient="top", direction="horizontal", titleOrient="left", symbolStrokeWidth=0))


# ---------- pagina ----------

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

    verdicts = {s: site_verdict(df, s, now, stale_min) for s in SITES}
    shown_sites = SITES if site_choice == "All sites" else [site_choice]
    overall = worst(verdicts[s]["status"] for s in shown_sites)
    rel_dir = str(events_dir.relative_to(REPO))

    # ---------- 1. bara de sus ----------
    flags = []
    if not any(stale_min.values()):
        flags.append("freshness limits off")
    if hide_sim:
        flags.append("simulated hidden")
    st.html(
        '<div class="ts-topbar">'
        '<div class="ts-brand"><span class="ts-name">TrueSignal</span><span class="ts-sub">Integrity monitor</span></div>'
        f'<span class="ts-mode {mode}">{mode.upper()}</span>'
        '<div class="ts-divider"></div>'
        f'<div class="ts-meta ts-fixed"><span class="ts-label">{"UTC" if mode == "live" else clock}</span>'
        f'<span class="ts-val ts-mono">{now:%Y-%m-%d %H:%M:%S}</span></div>'
        f'<div class="ts-meta"><span class="ts-label">Data</span>'
        f'<span class="ts-val"><span class="ts-mono">{escape(rel_dir)}</span> · {len(df)} events · '
        f'{len(res.files)} files</span></div>'
        f'<div class="ts-meta ts-fixed"><span class="ts-label">Refresh</span>'
        f'<span class="ts-val ts-mono">{f"{refresh} s" if refresh else "off"}</span></div>'
        + (f'<div class="ts-meta"><span class="ts-label">Note</span><span class="ts-val">{", ".join(flags)}</span></div>'
           if flags else "")
        + '<div class="ts-spacer"></div>'
        f'<div class="ts-meta ts-fixed" style="align-items:flex-end"><span class="ts-label">'
        f'{"Overall" if site_choice == "All sites" else "Site verdict"}</span>{pill(overall)}</div>'
        "</div>")
    if drill_mode:
        notice("Crisis drill", "Played attack (<code>drill/run_drill.sh</code>). Each event says whether it is "
                               "simulated; real module outputs are replayed on the drill clock.")
    if not events_dir.is_dir():
        notice("No data", f"Folder <code>{escape(rel_dir)}</code> does not exist yet. All sources are unknown.",
               warn=True)
    if not plans:
        notice("No plan", f"Response plan not found: <code>{PLAN_FILE.relative_to(REPO)}</code>.", warn=True)

    # ---------- 2. verdict pe loc ----------
    section("Site verdict", "worst source wins · alert > warning > unknown > ok")
    for col, s in zip(st.columns(len(shown_sites), gap="medium"), shown_sites):
        v = verdicts[s]
        info = SITE_INFO[s]
        with col.container(border=True, key=f"sitecard-{v['status']}-{s}"):
            st.html(
                f'<div class="ts-site-head"><div><div class="ts-site-name">{escape(info["name"])}</div>'
                f'<div class="ts-site-id">{s} · {info["lat"]:.3f}, {info["lon"]:.3f}</div></div>{pill(v["status"])}</div>'
                f'<div class="ts-site-meta"><b class="ts-mono">{v["live"]}/{v["total"]}</b> sources live'
                f' · {escape(info["note"])}</div>')
            st.html(site_table(v))
            if "maritime" in v["sources"]:
                st.html(f'<div class="ts-attrib">Vessel detections: Sentinel-1, ~3–5 days delay. {GFW_HTML}</div>')
            sheet = verdict_sheet(v, now, clock, rel_dir, plans)
            stamp = f"{now:%Y%m%dT%H%M%SZ}"
            row = st.container(horizontal=True, gap="small")
            row.download_button("Verdict sheet .md", sheet_markdown(sheet), file_name=f"verdict-{s}-{stamp}.md",
                               mime="text/markdown", key=f"md_{s}", type="tertiary", icon=":material/download:")
            row.download_button("Verdict sheet .json", json.dumps(sheet, ensure_ascii=False, indent=1),
                               file_name=f"verdict-{s}-{stamp}.json", mime="application/json", key=f"js_{s}",
                               type="tertiary", icon=":material/download:")

    if site_choice != "All sites" and not df.empty:
        df = df[(df["site"] == site_choice) | df["site"].isna()]
    view = df.copy()
    if not view.empty:
        view["sim"] = view["simulated"].map({True: "simulated", False: "real"})
        view["site_str"] = view["site"].fillna("global")
        view["time_str"] = view["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
        view["details_str"] = [details_text(s, d) for s, d in zip(view["source"], view["details"])]
        view["lane"] = view["source"].map(LANES)

    # ---------- 3. harta  |  4. cronologia ----------
    left, right = st.columns([5, 7], gap="large")
    with left:
        section("Map", "sites and vessels without AIS")
        render_map(view, verdicts, shown_sites)
    with right:
        render_timeline(view, now)

    # ---------- 5. alerte active si planul de raspuns ----------
    render_active(verdicts, shown_sites, plans, now)

    # ---------- 6. restul ----------
    section("Records")
    if not view.empty:
        al = view[view["status"].isin(["alert", "warning"])].sort_values("time", ascending=False)
        with st.expander(f"Alert and warning events ({len(al)})"):
            if al.empty:
                st.caption("No alert or warning events.")
            else:
                st.dataframe(pd.DataFrame({
                    "time (UTC)": al["time_str"], "site": al["site_str"], "source": al["source"],
                    "status": al["status"], "reason": al["reason"], "details": al["details_str"],
                    "simulated": al["simulated"].map({True: "yes", False: ""}),
                }), hide_index=True, width="stretch")
        with st.expander(f"All events ({len(view)})"):
            st.dataframe(pd.DataFrame({
                "time (UTC)": view["time_str"], "site": view["site_str"],
                "source": view["source"], "status": view["status"], "reason": view["reason"],
                "lat": view["lat"], "lon": view["lon"], "simulated": view["simulated"],
                "details": view["details"].map(str), "file:line": view["file"] + ":" + view["line"].astype(str),
            }).iloc[::-1], hide_index=True, width="stretch")
    with st.expander(f"Ignored lines ({len(res.rejected)})"):
        if res.rejected:
            st.dataframe(pd.DataFrame(res.rejected), hide_index=True, width="stretch")
        else:
            st.caption("No ignored lines.")


def render_map(view: pd.DataFrame, verdicts: dict, shown_sites: list[str]) -> None:
    sites_df = pd.DataFrame([{
        "lon": SITE_INFO[s]["lon"], "lat": SITE_INFO[s]["lat"], "site": s,
        "status": verdicts[s]["status"], "color": RGB[verdicts[s]["status"]] + [110],
        "line": RGB[verdicts[s]["status"]] + [255],
        "name": f"{SITE_INFO[s]['name']}: {verdicts[s]['status'].upper()}", "label": "site verdict",
    } for s in shown_sites])
    layers = [
        pdk.Layer("ScatterplotLayer", data=sites_df, get_position=["lon", "lat"], get_fill_color="color",
                  get_line_color="line", get_radius=6000, radius_min_pixels=14, radius_max_pixels=48,
                  stroked=True, line_width_min_pixels=2, pickable=True),
    ]
    geo = view.dropna(subset=["lat", "lon"]).copy() if not view.empty else view
    if not geo.empty:
        # cel mai recent eveniment pentru fiecare (sursa, loc)
        geo = geo.groupby(["source", "lat", "lon"], as_index=False).last()
        # surse diferite in acelasi loc: le decalam putin ca sa se vada toate
        offs = {s: i for i, s in enumerate(SOURCES)}
        geo["plon"] = geo["lon"] + geo["source"].map(offs) * 0.02
        geo["color"] = geo["status"].map(RGB)
        geo["time_str"] = geo["time"].dt.strftime("%H:%M UTC")
        geo["simtxt"] = geo["simulated"].map({True: "SIMULATED", False: "real"})
        geo["name"] = geo["source"] + ": " + geo["status"] + " (" + geo["simtxt"] + ")"
        geo["label"] = geo["reason"] + " · " + geo["time_str"]
        layers.append(pdk.Layer(
            "ScatterplotLayer", data=geo[["plon", "lat", "color", "name", "label"]],
            get_position=["plon", "lat"], get_fill_color="color", get_radius=1500,
            radius_min_pixels=5, radius_max_pixels=16, pickable=True, stroked=True,
            get_line_color=[11, 15, 20], line_width_min_pixels=1,
        ))
    # navele fara AIS de la ultima trecere Sentinel-1 a fiecarui loc (centre de celule de 0,01°)
    dark = []
    for s in shown_sites:
        mv = verdicts[s]["sources"].get("maritime")
        for stream in (mv or {}).get("streams", {}).values():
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
                                get_fill_color=[int(DARK_VESSEL[i:i + 2], 16) for i in (1, 3, 5)],
                                get_radius=400, radius_min_pixels=4, radius_max_pixels=10, stroked=True,
                                get_line_color=[11, 15, 20], line_width_min_pixels=1, pickable=True))
    vs = fit_view(list(sites_df["lat"]) + [d["lat"] for d in dark], list(sites_df["lon"]) + [d["lon"] for d in dark])
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=vs, map_style=MAP_STYLE, map_provider="carto",
                             tooltip={"text": "{name}\n{label}"}), height=380)
    items = "".join(f'<span><span class="ts-swatch" style="background:{COLORS[k]}"></span>{k}</span>'
                    for k in STATUSES)
    where = "".join(f'<span>{escape(SITE_INFO[s]["name"])}&nbsp;&nbsp;{status_text(verdicts[s]["status"])}</span>'
                    for s in sorted(shown_sites, key=lambda x: -SITE_INFO[x]["lat"]))
    st.html(f'<div class="ts-legend ts-sites"><span class="ts-label">Sites, north to south</span>{where}</div>'
            f'<div class="ts-legend">{items}'
            + (f'<span><span class="ts-swatch" style="background:{DARK_VESSEL}"></span>vessel without AIS</span>'
               if dark else "")
            + '</div><div class="ts-attrib" style="margin-top:0.3rem">Large circles: site verdict. Small dots: '
              "latest event per source with lat/lon; events without lat/lon (e.g. Galileo) count in the verdict but "
              "are not drawn." + (" Vessels without AIS: latest Sentinel-1 pass. " + GFW_HTML if dark else "")
            + " Basemap © CARTO, © OpenStreetMap contributors.</div>")


def render_timeline(view: pd.DataFrame, now: datetime) -> None:
    head, ctl = st.columns([3, 2], vertical_alignment="bottom")
    with head:
        section("Timeline", "one lane per source · UTC")
    with ctl:
        win = st.segmented_control("Window", list(WINDOWS), default="6 h", key="tl_window",
                                   label_visibility="collapsed") or "6 h"
    if view.empty:
        notice("No events", "Modules write to <code>data/events/&lt;source&gt;.jsonl</code> "
                            "(see <code>contracts/README.md</code>).")
        return
    lanes = [LANES[s] for s in SOURCES if s in set(view["source"])]
    hours = WINDOWS[win]
    tv = view if hours is None else view[view["time"] >= pd.Timestamp(now) - timedelta(hours=hours)]
    # la o fereastra fixa axa incepe la primul eveniment din ea, ca punctele sa nu stea inghesuite la dreapta
    x_scale = alt.Scale(type="utc")
    x_start = None
    if hours is not None:
        t1 = pd.Timestamp(now)
        t0 = tv["time"].min() if not tv.empty else t1 - timedelta(hours=hours)
        pad = max((t1 - t0) / 30, pd.Timedelta(minutes=1))
        x_start = t0 - pad
        x_scale = alt.Scale(type="utc", domain=[x_start.isoformat(), (t1 + pad).isoformat()])
    # benzile fara evenimente in fereastra: un text discret, ca sa nu para ca lipsesc date
    quiet = []
    if x_start is not None:
        for src in SOURCES:
            if LANES[src] in lanes and src not in set(tv["source"]):
                last = view[view["source"] == src]["time"].max()
                quiet.append({"time": x_start, "lane": LANES[src],
                              "text": f"last event {fmt_age((pd.Timestamp(now) - last).total_seconds())} ago, "
                                      "outside the window"})
    span_h = (tv["time"].max() - tv["time"].min()).total_seconds() / 3600 if not tv.empty else 0
    fmt = "%d %b %H:%M" if span_h > 24 else "%H:%M"
    points = alt.Chart(tv).mark_point(size=110, filled=True, opacity=0.95, strokeWidth=0).encode(
        x=alt.X("time:T", title=None, scale=x_scale,
                axis=alt.Axis(format=fmt, grid=False, labelFlush=True, tickCount=8)),
        y=alt.Y("lane:N", sort=lanes, scale=alt.Scale(domain=lanes), title=None,
                axis=alt.Axis(grid=True, gridDash=[2, 4], domain=False, ticks=False, labelPadding=10,
                              labelColor=TEXT, labelFontSize=12, labelLimit=140, minExtent=96)),
        color=alt.Color("status:N", scale=alt.Scale(domain=STATUSES, range=[COLORS[k] for k in STATUSES]),
                        legend=None),
        shape=alt.Shape("sim:N", scale=alt.Scale(domain=["real", "simulated"], range=["circle", "triangle-up"]),
                        legend=None),
        tooltip=[alt.Tooltip("time_str:N", title="time (UTC)"), alt.Tooltip("source:N"),
                 alt.Tooltip("site_str:N", title="site"), alt.Tooltip("status:N"), alt.Tooltip("reason:N"),
                 alt.Tooltip("sim:N", title="data"), alt.Tooltip("details_str:N", title="details")],
    )
    now_rule = alt.Chart(pd.DataFrame({"time": [pd.Timestamp(now)]})).mark_rule(
        color=ACCENT, strokeDash=[3, 3], opacity=0.7).encode(x="time:T")
    height = max(150, 44 * len(lanes) + 30)
    chart_layers = [points, now_rule]
    if quiet:
        chart_layers.append(alt.Chart(pd.DataFrame(quiet)).mark_text(
            align="left", baseline="middle", dx=6, fontSize=11, fontStyle="italic", color=TEXT_2).encode(
            x=alt.X("time:T", scale=x_scale), y=alt.Y("lane:N", sort=lanes, scale=alt.Scale(domain=lanes)),
            text="text:N"))
    st.altair_chart(dark_chart(alt.layer(*chart_layers).properties(height=height)),
                    width="stretch", theme=None)
    hidden = len(view) - len(tv)
    items = "".join(f'<span><span class="ts-swatch" style="background:{COLORS[k]}"></span>{k}</span>'
                    for k in STATUSES)
    st.html(f'<div class="ts-legend">{items}<span><span class="ts-swatch" style="background:{TEXT_2}">'
            '</span>real</span><span><span class="ts-tri"></span>simulated</span>'
            f'<span style="color:{ACCENT}">┆ now</span>'
            + (f"<span>{hidden} older event(s) outside the window</span>" if hidden else "") + "</div>")

    # kineis: valoarea luminii in timp (folosita si de CAMS)
    k = view[view["source"] == "kineis"].copy()
    k["light"] = pd.to_numeric(k["details"].map(lambda d: d.get("light")), errors="coerce")
    k = k.dropna(subset=["light"])
    if not k.empty:
        with st.expander("Kineis light sensor (raw 0–255)"):
            line = alt.Chart(k).mark_line(point=alt.OverlayMarkDef(size=40, filled=True), color=ACCENT,
                                          strokeWidth=1.5).encode(
                x=alt.X("time:T", title=None, axis=alt.Axis(format="%H:%M", grid=False), scale=alt.Scale(type="utc")),
                y=alt.Y("light:Q", title="light", scale=alt.Scale(domain=[0, 255]),
                        axis=alt.Axis(gridDash=[2, 4], tickCount=4)),
                tooltip=[alt.Tooltip("time_str:N", title="time (UTC)"), "light:Q", "status", "reason"])
            st.altair_chart(dark_chart(line.properties(height=170)), width="stretch", theme=None)


def render_active(verdicts: dict, shown_sites: list[str], plans: dict, now: datetime) -> None:
    """Sursele care nu sunt `ok` acum, pe locurile afisate, cu pasii de raspuns in panouri inchise."""
    active = []
    for s in shown_sites:
        for src, sv in verdicts[s]["sources"].items():
            if sv["status"] != "ok":
                active.append((s, src, sv))
    active.sort(key=lambda a: (-SEVERITY[a[2]["status"]], a[0], SOURCES.index(a[1])))
    n_alert = sum(1 for a in active if a[2]["status"] == "alert")
    n_warn = sum(1 for a in active if a[2]["status"] == "warning")
    section("Active alerts and response plan",
            f"{n_alert} alert · {n_warn} warning · {len(active) - n_alert - n_warn} unknown")
    if not active:
        notice("All clear", "Every monitored source is ok on the sites shown.")
        return
    rows = []
    for s, src, sv in active:
        r = source_row(src, sv)
        rows.append(
            f"<tr><td>{status_text(sv['status'])}</td><td>{escape(SITE_INFO[s]['name'])}</td>"
            f"<td>{escape(LABELS[src])}{' &nbsp;' + SIM_TAG if sv['simulated'] else ''}</td>"
            f"<td class='ts-num'>{fmt_hms(sv['since'])}</td><td class='ts-num'>{r['age']}</td>"
            f"<td class='ts-reason' title='{escape(sv['reason'], quote=True)}'><div class='ts-clamp'>{escape(sv['reason'] or '–')}</div></td>"
            f"<td class='ts-resp' title='docs/response-plan.md · plan:{plan_key(plans, src, sv['status'])}'>"
            f"{'Response steps below' if plan_key(plans, src, sv['status']) in plans else 'No plan section'}</td></tr>")
    st.html("<table class='ts-table'><colgroup><col style='width:108px'><col style='width:17%'>"
            "<col style='width:20%'><col style='width:82px'><col style='width:92px'><col>"
            "<col style='width:150px'></colgroup><thead><tr><th>Status</th><th>Site</th><th>Source</th>"
            "<th>Since</th><th>Last event</th><th>Reason</th><th>Response</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table>")
    st.html('<p class="ts-label" style="margin-top:0.6rem">Response steps (docs/response-plan.md)</p>')
    groups: dict[tuple[str, str], list[str]] = {}
    for s, src, sv in active:  # un panou pe (sursa, status), cu locurile afectate
        groups.setdefault((src, sv["status"]), []).append(SITE_INFO[s]["name"])
    for (src, status), where in groups.items():
        key = plan_key(plans, src, status)
        with st.expander(f"{status.upper()} · {LABELS[src]} · {', '.join(where)}", icon=":material/checklist:"):
            if key in plans:
                st.markdown(plans[key])  # Markdown din repo (docs/response-plan.md), nu din evenimente
            else:
                st.caption(f"No section `plan:{key}` in `{PLAN_FILE.relative_to(REPO)}`.")


if refresh:
    st.fragment(run_every=refresh)(render)()
else:
    render()
