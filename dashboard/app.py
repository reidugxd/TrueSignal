"""TrueSignal: dashboard de integritate (Galileo, Copernicus, Kineis, CAMS).

Pornire: vezi dashboard/README.md.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import pydeck as pdk
import streamlit as st

from events import SEVERITY, SOURCES, STATUSES, latest_per_source, load_events

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DIRS = {
    "data/events (live)": REPO / "data" / "events",
    "dashboard/mock (demo)": HERE / "mock",
}

LABELS = {
    "galileo": "Galileo OSNMA",
    "copernicus": "Copernicus integrity",
    "kineis": "Kineis field telemetry",
    "cams": "CAMS plausibility",
}
COLORS = {"ok": "#1a9850", "warning": "#f39c12", "alert": "#d73027", "unknown": "#8c8c8c"}
ICONS = {"ok": "✅", "warning": "⚠️", "alert": "🚨", "unknown": "❔"}
RGB = {k: [int(v[i : i + 2], 16) for i in (1, 3, 5)] for k, v in COLORS.items()}

# Vechimea maxima a ultimului eveniment, pe sursa (C1). Peste ea, sursa devine `unknown`.
# galileo: galmon da o epoca la ~30-90 s; kineis: 15 min pe serial (afara: ~2 x intervalul dintre
# treceri, se schimba din bara laterala sau cu TRUESIGNAL_STALE_MIN); cams urmeaza kineis;
# copernicus: o verificare pe zi.
STALE_DEFAULT_MIN = {"galileo": 2, "kineis": 15, "cams": 15, "copernicus": 24 * 60}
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
    choice = st.radio("Event source", keys, index=1 if default == "mock" else 0)
    events_dir = DIRS[choice]
    st.caption(f"`{events_dir}`")
    refresh = st.select_slider("Auto-refresh (s)", options=[0, 2, 5, 10, 30, 60], value=5,
                               help="0 = off")
    mock_mode = events_dir == DIRS["dashboard/mock (demo)"]
    # Datele de proba au ore fixe: acolo „acum” e ceasul demo (ultimul eveniment din mock), fara
    # respingerea orelor din viitor, iar limitele de vechime sunt oprite implicit.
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


def badge(status: str) -> str:
    return (f"<span style='background:{COLORS[status]};color:white;padding:2px 10px;"
            f"border-radius:10px;font-weight:600'>{status.upper()}</span>")


def details_text(src: str, d: dict) -> str:
    if src == "kineis":
        return f"light={d.get('light', '–')} · counter={d.get('counter', '–')}"
    keep = {k: v for k, v in d.items() if k != "simulated"}
    return ", ".join(f"{k}={v}" for k, v in list(keep.items())[:3])


def render() -> None:
    now = datetime.now(timezone.utc)
    if mock_mode:
        res = load_events(events_dir)
        if not res.events.empty:
            now = res.events["time"].max().to_pydatetime()
    else:
        res = load_events(events_dir, now=now)  # respinge `time` din viitor (C2)
    df = res.events
    if hide_sim and not df.empty:
        df = df[~df["simulated"]]

    st.title("🛰️ TrueSignal: integrity monitor")
    st.caption(("Demo clock " if mock_mode else "Updated ") + f"{now:%Y-%m-%d %H:%M:%S} UTC · {len(df)} events from "
               f"{len(res.files)} file(s) in `{events_dir.relative_to(REPO)}`"
               + (f" · auto-refresh every {refresh}s" if refresh else "")
               + (" · freshness limits off" if not any(stale_min.values()) else ""))
    if not events_dir.is_dir():
        st.warning(f"Folder `{events_dir}` does not exist yet. All sources are `unknown`.")

    # ---------- starea surselor ----------
    latest = latest_per_source(df)
    states = {}
    for s in SOURCES:
        ev = latest[s]
        if ev is None:
            states[s] = ("unknown", "no events", None)
        elif stale_min[s] and (now - ev["time"].to_pydatetime()).total_seconds() > stale_min[s] * 60:
            states[s] = ("unknown", f"stale (> {stale_min[s]} min): last event {ev['status']} "
                                    f"at {ev['time']:%Y-%m-%d %H:%M} UTC", ev)
        else:
            states[s] = (ev["status"], ev["reason"], ev)

    overall = max((v[0] for v in states.values()), key=SEVERITY.get)
    st.markdown(f"**Overall:** {badge(overall)}", unsafe_allow_html=True)

    cols = st.columns(len(SOURCES))
    for col, s in zip(cols, SOURCES):
        status, reason, ev = states[s]
        with col.container(border=True):
            st.markdown(f"**{ICONS[status]} {LABELS[s]}**")
            st.markdown(badge(status), unsafe_allow_html=True)
            st.text(reason or "–")  # text simplu: reason vine din fisiere, nu se interpreteaza Markdown (C4)
            if ev is not None:
                extra = details_text(s, ev["details"])
                st.caption(f"{ev['time']:%Y-%m-%d %H:%M:%S} UTC" + (f" · {extra}" if extra else ""))
                if ev["simulated"]:
                    st.markdown("🧪 **SIMULATED**")
            n = int((df["source"] == s).sum()) if not df.empty else 0
            st.caption(f"{n} event(s)")

    if df.empty:
        st.info("No valid events. Modules write to `data/events/<source>.jsonl` (see contracts/README.md).")
        show_rejected(res.rejected)
        return

    view = df.copy()
    view["sim"] = view["simulated"].map({True: "simulated", False: "real"})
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
            tooltip=[alt.Tooltip("time_str:N", title="time (UTC)"), "source", "status", "reason",
                     "sim", alt.Tooltip("details_str:N", title="details")],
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
                "source": al["source"],
                "status": al["status"].map(lambda s: f"{ICONS[s]} {s}"),
                "reason": al["reason"],
                "details": al["details_str"],
                "simulated": al["simulated"].map({True: "🧪 yes", False: ""}),
            })
            st.dataframe(table, hide_index=True, use_container_width=True)

    # ---------- harta ----------
    with right:
        st.subheader("Map")
        geo = view.dropna(subset=["lat", "lon"]).copy()
        if geo.empty:
            st.info("No events with lat/lon.")
        else:
            # cel mai recent eveniment pentru fiecare (sursa, loc)
            geo = geo.groupby(["source", "lat", "lon"], as_index=False).last()
            # surse diferite in acelasi loc: le decalam putin ca sa se vada toate
            offs = {s: i for i, s in enumerate(SOURCES)}
            geo["plon"] = geo["lon"] + geo["source"].map(offs) * 0.02
            geo["color"] = geo["status"].map(RGB)
            geo["time_str"] = geo["time"].dt.strftime("%H:%M UTC")
            geo["sim"] = geo["simulated"].map({True: "SIMULATED", False: "real"})
            layer = pdk.Layer(
                "ScatterplotLayer", data=geo[["plon", "lat", "color", "source", "status", "reason",
                                              "time_str", "sim"]],
                get_position=["plon", "lat"], get_fill_color="color", get_radius=4000,
                radius_min_pixels=7, radius_max_pixels=30, pickable=True, stroked=True,
                get_line_color=[255, 255, 255], line_width_min_pixels=1,
            )
            vs = pdk.ViewState(latitude=float(geo["lat"].mean()), longitude=float(geo["lon"].mean()),
                               zoom=5.5)
            st.pydeck_chart(pdk.Deck(
                layers=[layer], initial_view_state=vs, map_style=None,
                tooltip={"text": "{source}: {status} ({sim})\n{reason}\n{time_str}"}))

    with st.expander(f"All events ({len(view)})"):
        all_t = pd.DataFrame({
            "time (UTC)": view["time"].dt.strftime("%Y-%m-%d %H:%M:%S"),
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
