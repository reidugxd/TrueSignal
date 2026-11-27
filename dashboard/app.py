"""TrueSignal: dashboard de integritate (Galileo, Copernicus, Kineis, CAMS), cu verdict pe loc.

Pornire: vezi dashboard/README.md. Aspectul (tema intunecata) sta in .streamlit/config.toml si style.css,
textele in engleza si romana in i18n.py.
"""

from __future__ import annotations

import functools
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
from i18n import DEFAULT_LANG, LANGS, event_reason, norm_lang, tr
from plan import load_plans_for, plan_file_for, plan_key
from verdict import (CORRELATION_WINDOW_MIN, EVIDENCE_KEYS, SITE_INFO, STALE_DEFAULT_MIN, correlate, sheet_markdown,
                     site_verdict, source_reason, verdict_sheet, worst)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
# mod -> folderul cu evenimente
MODES = {"live": REPO / "data" / "events", "drill": REPO / "data" / "events-drill", "mock": HERE / "mock"}
ALL = "All sites"  # valoarea filtrului pe loc pentru toate locurile (eticheta vine din i18n)

# Atribuirea ceruta de GFW oriunde apar datele lor (maritime/README.md, „Atribuire”); ramane in engleza.
GFW_URL = "https://globalfishingwatch.org"
GFW_HTML = f'Powered by <a href="{GFW_URL}" target="_blank">Global Fishing Watch</a>.'

# Paleta (aceeasi ca in style.css si .streamlit/config.toml)
COLORS = {"ok": "#3FB68B", "warning": "#D9A441", "alert": "#E5534B", "unknown": "#8B96A3"}
TEXT, TEXT_2, BORDER, ACCENT = "#E6EDF3", "#9AA7B4", "#243140", "#6CB4D9"
DARK_VESSEL = "#B38BD9"  # nave fara AIS pe harta
RGB = {k: [int(v[i : i + 2], 16) for i in (1, 3, 5)] for k, v in COLORS.items()}
MAP_STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"  # CARTO, fara token
FONT = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
WINDOWS = {"1 h": 1, "6 h": 6, "24 h": 24, "All": None}
TABLES = ["active", "rec_alerts", "rec_all"]  # tabelele cu randuri selectabile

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

# ---------- limba: din session_state, altfel din URL (?lang=ro), ca sa ramana la reimprospatare ----------
if st.session_state.get("lang") not in LANGS:
    st.session_state["lang"] = norm_lang(st.query_params.get("lang", DEFAULT_LANG))
LANG = st.session_state["lang"]
st.session_state["_lang_prev"] = LANG
if st.query_params.get("lang") != LANG:
    st.query_params["lang"] = LANG


def t(key: str, **kw) -> str:
    return tr(st.session_state.get("lang", LANG), key, **kw)


def label(src: str) -> str:
    return t(f"src_{src}")


def site_name(site) -> str:
    return t(f"site_{site}") if isinstance(site, str) else t("global")


def status_l(status: str) -> str:
    return t(f"st_{status}")


# ---------- bara laterala: sursa datelor, locul, setarile ----------
# ---------- modul (live / drill / mock): in bara laterala si in bara de sus, aceeasi stare ----------
if st.session_state.get("mode") not in MODES:  # din URL (?mode=drill), altfel din run.sh (TRUESIGNAL_SOURCE)
    _default = st.query_params.get("mode") or os.environ.get("TRUESIGNAL_SOURCE", "live")
    st.session_state["mode"] = _default if _default in MODES else "live"
if st.session_state.get("mode_top") not in MODES:
    st.session_state["mode_top"] = st.session_state["mode"]


def on_mode_sidebar() -> None:
    st.session_state["mode_top"] = st.session_state["mode"]
    st.session_state["detail"] = None


def on_mode_top() -> None:
    if st.session_state.get("mode_top") not in MODES:  # controlul segmentat se poate deselecta: pastram modul
        st.session_state["mode_top"] = st.session_state["mode"]
        return
    st.session_state["mode"] = st.session_state["mode_top"]
    st.session_state["detail"] = None
    st.session_state["_mode_changed"] = True


if st.query_params.get("mode") != st.session_state["mode"]:
    st.query_params["mode"] = st.session_state["mode"]

with st.sidebar:
    mode = st.radio(t("sb_source"), list(MODES), key="mode", on_change=on_mode_sidebar,
                    format_func=lambda m: t(f"mode_{m}"))
    events_dir = MODES[mode]
    st.caption(f"`{events_dir.relative_to(REPO)}`")
    site_choice = st.selectbox(t("sb_site"), [ALL] + SITES,
                               format_func=lambda s: t("sb_all_sites") if s == ALL else site_name(s))
    mock_mode, drill_mode = mode == "mock", mode == "drill"
    with st.expander(t("sb_settings"), icon=":material/tune:"):
        refresh = st.select_slider(t("sb_refresh"), options=[0, 2, 5, 10, 30, 60], value=5,
                                   help=t("sb_refresh_help"))
        # Datele de proba si exercitiul au ore fixe: acolo „acum” e ceasul demo (ultimul eveniment din folder),
        # fara respingerea orelor din viitor. Pe mock limitele de vechime sunt oprite implicit; pe exercitiu
        # raman pornite, raportate la ceasul exercitiului.
        check_fresh = st.checkbox(t("sb_fresh"), value=not mock_mode, help=t("sb_fresh_help"))
        st.markdown(f'<p class="ts-label">{t("sb_limits")}</p>', unsafe_allow_html=True)
        stale_min = {s: st.number_input(label(s), min_value=0, value=STALE_DEFAULT_MIN[s], step=1,
                                        key=f"stale_{s}", help=t("sb_limit_help"))
                     for s in SOURCES}
        hide_sim = st.checkbox(t("sb_hide_sim"), value=False)
        corr_window = st.number_input(t("sb_corr"), min_value=5, max_value=240, value=CORRELATION_WINDOW_MIN,
                                      step=5, key="corr_window", help=t("sb_corr_help"))
    if not check_fresh:
        stale_min = {s: 0 for s in SOURCES}


# ---------- piese de HTML (tot ce vine din evenimente trece prin escape: C4) ----------

def pill(status: str) -> str:
    return f'<span class="ts-pill {status}"><span class="ts-dot {status}"></span>{escape(status_l(status))}</span>'


def status_text(status: str) -> str:
    return f'<span class="ts-status {status}"><span class="ts-dot {status}"></span>{escape(status_l(status))}</span>'


def sim_tag() -> str:
    return f'<span class="ts-sim">{t("simulated_tag")}</span>'


def section(title: str, hint: str = "") -> None:
    st.html(f'<div class="ts-section"><p class="ts-label">{title}</p>'
            + (f'<span class="ts-hint">{hint}</span>' if hint else "") + "</div>")


def notice(label_: str, text_html: str, warn: bool = False) -> None:
    st.html(f'<div class="ts-notice{" warn" if warn else ""}"><span class="ts-label">{label_}</span>'
            f"<span>{text_html}</span></div>")


def fmt_age(seconds: float | None) -> str:
    if seconds is None:
        return "–"
    s = max(int(seconds), 0)
    if s < 60:
        return t("age_s", n=s)
    if s < 3600:
        return t("age_m", n=s // 60)
    if s < 86400:
        return t("age_h", h=s // 3600, m=s % 3600 // 60)
    return t("age_d", d=s // 86400, h=s % 86400 // 3600)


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


def fmt_hms(ts) -> str:
    return "–" if ts is None else f"{pd.Timestamp(ts):%H:%M:%S}"


def fmt_full(ts) -> str:
    return "–" if ts is None else f"{pd.Timestamp(ts):%Y-%m-%d %H:%M:%S}"


def details_text(src: str, d: dict) -> str:
    if src == "maritime":
        return (f"pass={d.get('pass_time', '–')} · detections={d.get('detections', '–')} · "
                f"with AIS={d.get('with_ais', '–')} · without AIS={d.get('without_ais', '–')}")
    if src == "kineis":
        return f"light={d.get('light', '–')} · counter={d.get('counter', '–')}"
    keep = {k: v for k, v in d.items() if k not in ("simulated", "drill", "reason_en")}
    return ", ".join(f"{k}={v}" for k, v in list(keep.items())[:3])


def scope_text(sv: dict) -> str:
    top = sv["streams"].get(sv.get("decided_by", ""))
    if not top:
        return t("scope_none")
    text = t(f"scope_{sv['decided_by']}")
    if len(sv["streams"]) > 1:
        other = next(k for k in sv["streams"] if k != sv["decided_by"])
        text += " · " + t("scope_other", scope=t("global") if other == "global" else other,
                          status=status_l(sv["streams"][other]["status"]))
    return text


def age_of(sv: dict) -> str:
    top = sv["streams"].get(sv.get("decided_by", ""))
    return fmt_age(top["age_s"]) if top else "–"


def site_table(v: dict) -> str:
    rows = []
    for src, sv in v["sources"].items():
        reason = source_reason(sv, LANG)
        rows.append(
            f"<tr><td>{status_text(sv['status'])}</td>"
            f"<td title='{escape(reason, quote=True)}'><span class='ts-src'>{escape(label(src))}</span>"
            f"{' &nbsp;' + sim_tag() if sv['simulated'] else ''}"
            f"<div class='ts-clamp ts-reason'>{escape(reason or '–')}</div></td>"
            f"<td class='ts-num'>{age_of(sv)}<span class='ts-sub'>{t('since', t=fmt_hms(sv['since']))}</span>"
            f"<span class='ts-sub ts-sans'>{escape(scope_text(sv))}</span></td></tr>")
    return ("<table class='ts-table'><colgroup><col style='width:104px'><col><col style='width:140px'></colgroup>"
            f"<thead><tr><th>{t('th_status')}</th><th>{t('th_source_reason')}</th><th>{t('th_last_event')}</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def dark_chart(chart: alt.Chart) -> alt.Chart:
    return (chart.configure(background="transparent", font=FONT)
            .configure_view(stroke=None)
            .configure_axis(labelColor=TEXT_2, titleColor=TEXT_2, domainColor=BORDER, tickColor=BORDER,
                            gridColor=BORDER, labelFontSize=11, titleFontSize=11, titleFontWeight=500)
            .configure_legend(labelColor=TEXT_2, titleColor=TEXT_2, labelFontSize=11, titleFontSize=10,
                              orient="top", direction="horizontal", titleOrient="left", symbolStrokeWidth=0))


def status_styler(frame: pd.DataFrame, statuses: list[str], col: str):
    """Culoarea statusului in tabelele st.dataframe (textul statusului ramane scris)."""
    return frame.style.apply(lambda _: [f"color: {COLORS[s]}; font-weight: 600" for s in statuses], subset=[col])


def table_height(n: int, cap: int = 420) -> int:
    return min(40 + 32 * max(n, 1), cap)


# ---------- selectia: un singur panou de detalii, deschis langa locul de unde a venit ----------

def _versions() -> dict:
    return st.session_state.setdefault("_sel_ver", {k: 0 for k in TABLES + SITES})


def _bump(except_key: str | None = None) -> None:
    ver = _versions()
    for k in ver:
        if k != except_key:
            ver[k] += 1


def on_table_select(name: str, key: str) -> None:
    rows = st.session_state[key].selection.rows
    ids = st.session_state.get(f"_ids_{name}", [])
    if rows and rows[0] < len(ids):
        st.session_state["detail"] = {**ids[rows[0]], "origin": "records" if name.startswith("rec") else name}
        _bump(except_key=name)
    elif (st.session_state.get("detail") or {}).get("origin") in (name, "records"):
        st.session_state["detail"] = None


def on_pick_source(site: str, key: str) -> None:
    src = st.session_state.get(key)
    if src:
        st.session_state["detail"] = {"kind": "source", "site": site, "src": src, "origin": "cards"}
        _bump(except_key=site)
    elif (st.session_state.get("detail") or {}).get("site") == site:
        st.session_state["detail"] = None


def close_detail() -> None:
    st.session_state["detail"] = None
    _bump()


def on_lang_change() -> None:
    if st.session_state.get("lang") not in LANGS:  # controlul segmentat se poate deselecta: pastram limba
        st.session_state["lang"] = st.session_state.get("_lang_prev", DEFAULT_LANG)
    st.session_state["_lang_changed"] = True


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
    all_df = df
    plans = load_plans_for(LANG)
    plan_file = plan_file_for(LANG).relative_to(REPO)
    clock_key = "drill" if drill_mode else "demo" if mock_mode else "wall"

    verdicts = {s: site_verdict(df, s, now, stale_min) for s in SITES}
    shown_sites = SITES if site_choice == ALL else [site_choice]
    overall = worst(verdicts[s]["status"] for s in shown_sites)
    rel_dir = str(events_dir.relative_to(REPO))

    # ---------- 1. bara de sus ----------
    flags = []
    if not any(stale_min.values()):
        flags.append(t("flag_fresh_off"))
    if hide_sim:
        flags.append(t("flag_sim_hidden"))
    bar, mode_col, lang_col = st.columns([12.5, 3.2, 1.9], vertical_alignment="center", gap="small")
    bar.html(
        '<div class="ts-topbar">'
        f'<div class="ts-brand"><span class="ts-name">TrueSignal</span><span class="ts-sub">{t("brand_sub")}</span></div>'
        '<div class="ts-divider"></div>'
        f'<div class="ts-meta ts-fixed"><span class="ts-label">{t(f"clock_{clock_key}")}</span>'
        f'<span class="ts-val ts-mono">{now:%Y-%m-%d %H:%M:%S}</span></div>'
        f'<div class="ts-meta"><span class="ts-label">{t("data")}</span>'
        f'<span class="ts-val"><span class="ts-mono">{escape(rel_dir)}</span> · '
        f'{t("data_val", events=len(df), files=len(res.files))}</span></div>'
        f'<div class="ts-meta ts-fixed ts-opt"><span class="ts-label">{t("refresh")}</span>'
        f'<span class="ts-val ts-mono">{f"{refresh} s" if refresh else t("refresh_off")}</span></div>'
        + (f'<div class="ts-meta ts-opt"><span class="ts-label">{t("note")}</span>'
           f'<span class="ts-val">{", ".join(flags)}</span></div>' if flags else "")
        + '<div class="ts-spacer"></div>'
        f'<div class="ts-meta ts-fixed" style="align-items:flex-end"><span class="ts-label">'
        f'{t("overall") if site_choice == ALL else t("site_verdict_pill")}</span>{pill(overall)}</div>'
        "</div>")
    with mode_col:  # rezerva pentru demo: modul se schimba si fara bara laterala
        st.segmented_control(t("sb_source"), list(MODES), key="mode_top", format_func=lambda m: t(f"mode_{m}"),
                             on_change=on_mode_top, label_visibility="collapsed")
    with lang_col:
        st.segmented_control(t("lang_label"), LANGS, key="lang", format_func=str.upper, on_change=on_lang_change,
                             label_visibility="collapsed")
    if st.session_state.pop("_mode_changed", False):
        st.rerun()  # toata pagina: folderul cu date si bara laterala depind de mod
    if st.session_state.pop("_lang_changed", False):
        st.query_params["lang"] = st.session_state["lang"]
        st.rerun()  # toata pagina, ca sa se schimbe si bara laterala
    if drill_mode:
        notice(t("notice_drill_label"), t("notice_drill"))
    if not events_dir.is_dir():
        notice(t("notice_nodata_label"), t("notice_nodata", dir=escape(rel_dir)), warn=True)
    if not plans:
        notice(t("notice_noplan_label"), t("notice_noplan", file=plan_file), warn=True)

    # ---------- incidente: surse corelate (nu schimba verdictul, il explica) ----------
    corrs = [c for s in shown_sites for c in correlate(df, s, now, corr_window, stale_min)]
    for i in range(0, len(corrs), 2):  # cel mult doua pe rand, ca locurile sa ramana vizibile pe proiector
        row = corrs[i:i + 2]
        for col, corr in zip(st.columns(2 if len(corrs) > 1 else 1, gap="medium"), row):
            with col:
                render_correlation(corr, plans, now)

    ctx = {"verdicts": verdicts, "df": all_df, "plans": plans, "now": now}

    # ---------- 2. verdict pe loc ----------
    section(t("sec_verdict"), t("sec_verdict_hint"))
    ver = _versions()
    for col, s in zip(st.columns(len(shown_sites), gap="medium"), shown_sites):
        v = verdicts[s]
        info = SITE_INFO[s]
        with col.container(border=True, key=f"sitecard-{v['status']}-{s}"):
            st.html(
                f'<div class="ts-site-head"><div><div class="ts-site-name">{escape(site_name(s))}</div>'
                f'<div class="ts-site-id">{s} · {info["lat"]:.3f}, {info["lon"]:.3f}</div></div>{pill(v["status"])}</div>'
                f'<div class="ts-site-meta">{t("sources_live", n=f"<b class=ts-mono>{v["live"]}/{v["total"]}</b>")}'
                f' · {escape(t(f"note_{s}"))}</div>')
            st.html(site_table(v))
            if "maritime" in v["sources"]:
                st.html(f'<div class="ts-attrib">{t("gfw_card")} {GFW_HTML}</div>')
            pick_key = f"pick_{s}_{ver[s]}"
            st.pills(t("details_pick"), list(v["sources"]), key=pick_key, format_func=label,
                     on_change=functools.partial(on_pick_source, s, pick_key), help=t("details_pick_help"))
            sheet = verdict_sheet(v, now, t(f"clock_{clock_key}_sheet"), rel_dir, plans, lang=LANG)
            stamp = f"{now:%Y%m%dT%H%M%SZ}"
            row = st.container(horizontal=True, gap="small")
            row.download_button(t("btn_sheet_md"), sheet_markdown(sheet),
                                file_name=f"verdict-{s}-{stamp}-{LANG}.md", mime="text/markdown", key=f"md_{s}",
                                type="tertiary", icon=":material/download:")
            row.download_button(t("btn_sheet_json"), json.dumps(sheet, ensure_ascii=False, indent=1),
                                file_name=f"verdict-{s}-{stamp}-{LANG}.json", mime="application/json",
                                key=f"js_{s}", type="tertiary", icon=":material/download:")
    render_detail("cards", ctx)

    if site_choice != ALL and not df.empty:
        df = df[(df["site"] == site_choice) | df["site"].isna()]
    view = df.copy()
    if not view.empty:
        view["sim"] = view["simulated"].map({True: t("tl_simulated"), False: t("tl_real")})
        view["simtype"] = view["simulated"].map({True: "simulated", False: "real"})
        view["site_str"] = [site_name(x) if isinstance(x, str) else t("global") for x in view["site"]]
        view["time_str"] = view["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
        view["details_str"] = [details_text(s, d) for s, d in zip(view["source"], view["details"])]
        view["reason_l"] = [event_reason(r, d, LANG) for r, d in zip(view["reason"], view["details"])]
        view["status_l"] = view["status"].map(status_l)
        view["src_l"] = view["source"].map(label)
        view["lane"] = view["source"].map(lambda s: t(f"lane_{s}"))

    # ---------- 3. harta  |  4. cronologia ----------
    left, right = st.columns([5, 7], gap="large")
    with left:
        section(t("sec_map"), t("sec_map_hint"))
        render_map(view, verdicts, shown_sites)
    with right:
        render_timeline(view, now)

    # ---------- 5. alerte active si planul de raspuns ----------
    render_active(verdicts, shown_sites, plans, ctx)

    # ---------- 6. restul ----------
    section(t("sec_records"))
    if not view.empty:
        al = view[view["status"].isin(["alert", "warning"])].sort_values("time", ascending=False)
        with st.expander(t("rec_alerts", n=len(al))):
            if al.empty:
                st.caption(t("rec_alerts_none"))
            else:
                st.caption(t("rec_select"))
                frame = pd.DataFrame({
                    t("th_time"): al["time_str"], t("th_site"): al["site_str"], t("th_source"): al["src_l"],
                    t("th_status"): al["status_l"], t("th_reason"): al["reason_l"],
                    t("th_details"): al["details_str"], t("th_sim"): al["simulated"],
                })
                selectable("rec_alerts", status_styler(frame, list(al["status"]), t("th_status")),
                           [{"kind": "event", "file": f, "line": int(n)} for f, n in zip(al["file"], al["line"])],
                           len(al))
        with st.expander(t("rec_all", n=len(view))):
            st.caption(t("rec_select"))
            rv = view.iloc[::-1]
            frame = pd.DataFrame({
                t("th_time"): rv["time_str"], t("th_site"): rv["site_str"], t("th_source"): rv["src_l"],
                t("th_status"): rv["status_l"], t("th_reason"): rv["reason_l"], "lat": pd.to_numeric(rv["lat"], errors="coerce"),
                "lon": pd.to_numeric(rv["lon"], errors="coerce"),
                t("th_sim"): rv["simulated"], t("th_details"): rv["details"].map(str),
                t("th_file"): rv["file"] + ":" + rv["line"].astype(str),
            })
            selectable("rec_all", frame,
                       [{"kind": "event", "file": f, "line": int(n)} for f, n in zip(rv["file"], rv["line"])], len(rv))
    with st.expander(t("rec_ignored", n=len(res.rejected))):
        if res.rejected:
            st.dataframe(pd.DataFrame(res.rejected), hide_index=True, width="stretch")
        else:
            st.caption(t("rec_ignored_none"))
    render_detail("records", ctx)


def render_correlation(corr: dict, plans: dict, now: datetime) -> None:
    """Bannerul unui incident: titlul, sursele implicate ca pastile, fereastra; motivele si planul in panou."""
    pills = "".join(
        f'<span class="ts-pill {x["status"]}"><span class="ts-dot {x["status"]}"></span>{escape(label(x["source"]))}'
        f'<span class="ts-pill-time">{"" if x["delayed"] else f"{pd.Timestamp(x['since']):%H:%M}"}</span></span>'
        for x in corr["sources"])
    notes = [escape(t("corr_window", n=f"{corr['window_min']:g}", now=f"{pd.Timestamp(now):%H:%M}"))]
    def pass_time(x: dict) -> str:
        try:
            return f"{pd.Timestamp(x['details'].get('pass_time') or x['time']):%Y-%m-%d %H:%M} UTC"
        except (TypeError, ValueError):
            return str(x["details"].get("pass_time"))
    notes += [escape(t("corr_delayed", label=label(x["source"]), t=pass_time(x)))
              for x in corr["sources"] if x["delayed"]]
    reasons = "".join(f'<li><b>{escape(label(x["source"]))}</b> · {escape(event_reason(x["reason"], x["details"], LANG))}</li>'
                      for x in corr["sources"])
    with st.container(border=True, key=f"corr-{corr['confidence']}-{corr['type']}-{corr['site']}"):
        st.html(f'<div class="ts-corr-head"><span class="ts-label">{t("corr_label")}</span>'
                f'<span class="ts-tag">{t("corr_conf_" + corr["confidence"])}</span>'
                + (sim_tag() if corr["simulated"] else "") + "</div>"
                f'<div class="ts-corr-title">{escape(corr["title"][LANG])}</div>'
                f'<div class="ts-corr-explain">{t("corr_explain_" + corr["type"])}</div>'
                f'<div class="ts-corr-pills">{pills}</div>'
                f'<div class="ts-corr-note">{" · ".join(notes)}</div>')
        key = corr["plan_key"]
        with st.expander(t("corr_plan"), icon=":material/checklist:"):
            st.html(f'<ul class="ts-corr-reasons">{reasons}</ul>')
            if key in plans:
                with st.container(key=f"corrsteps-{corr['type']}-{corr['site']}"):
                    st.markdown(plans[key])  # Markdown din repo (docs/response-plan*.md), nu din evenimente
            else:
                st.caption(t("plan_missing", key=key, file=plan_file_for(LANG).relative_to(REPO)))


def selectable(name: str, data, ids: list[dict], n: int) -> None:
    """Un tabel cu un singur rand selectabil; selectia deschide panoul de detalii."""
    st.session_state[f"_ids_{name}"] = ids
    key = f"df_{name}_{_versions()[name]}"
    st.dataframe(data, hide_index=True, width="stretch", height=table_height(n), key=key, on_select=
                 functools.partial(on_table_select, name, key), selection_mode="single-row")


# ---------- panoul de detalii ----------

def render_detail(origin: str, ctx: dict) -> None:
    sel = st.session_state.get("detail")
    if not sel or sel.get("origin") != origin:
        return
    verdicts, df, plans = ctx["verdicts"], ctx["df"], ctx["plans"]
    if sel["kind"] == "source":
        sv = verdicts.get(sel["site"], {}).get("sources", {}).get(sel["src"])
        if sv is None:
            return detail_gone()
        src, site, status = sel["src"], sel["site"], sv["status"]
        top = sv["streams"].get(sv.get("decided_by", ""))
        ev = top["event"] if top else None
        reason = source_reason(sv, LANG)
        extra = [(t("det_since"), fmt_full(sv["since"])), (t("det_age"), age_of(sv)),
                 (t("det_scope"), scope_text(sv))]
        simulated = sv["simulated"]
    else:
        hit = df[(df["file"] == sel["file"]) & (df["line"] == sel["line"])] if not df.empty else df
        if hit.empty:
            return detail_gone()
        ev = hit.iloc[0].to_dict()
        src, site, status = ev["source"], ev["site"], ev["status"]
        reason = event_reason(ev["reason"], ev["details"], LANG)
        extra = []
        simulated = bool(ev["simulated"])
    with st.container(border=True, key=f"detailpanel-{status}"):
        head, close = st.columns([12, 1], vertical_alignment="center")
        head.html(f'<div class="ts-det-head"><span class="ts-label">{t("det_title")}</span>'
                  f'<span class="ts-det-title">{escape(label(src))}</span>{pill(status)}'
                  f'<span class="ts-muted">{escape(site_name(site))}</span>'
                  + (sim_tag() if simulated else "") + "</div>")
        close.button(t("det_close"), key="det_close", on_click=close_detail, type="tertiary",
                     icon=":material/close:")
        a, b = st.columns([7, 5], gap="large")
        with a:
            st.html(f'<p class="ts-label">{t("det_reason")}</p>'
                    f'<div class="ts-det-reason">{escape(reason or "–")}</div>')
            fields = [(t("det_source"), label(src)), (t("det_site"), site_name(site)),
                      (t("det_status"), status_l(status)),
                      (t("det_time"), fmt_full(ev["time"]) if ev else "–")] + extra + [
                (t("det_data"), t("det_simulated") if simulated else t("det_real")),
                (t("det_file"), f"{ev['file']}:{ev['line']}" if ev else "–")]
            st.html('<dl class="ts-dl">' + "".join(f"<dt>{escape(k)}</dt><dd>{escape(str(x))}</dd>"
                                                    for k, x in fields) + "</dl>")
            if ev is None:
                st.caption(t("det_noevent"))
            else:
                details = ev.get("details") or {}
                keys = [k for k in EVIDENCE_KEYS.get(src, []) if k in details]
                if keys:
                    rows = "".join(
                        f"<tr><td class='ts-num'>{escape(k)}</td><td class='ts-num ts-wrap'>"
                        f"{escape(json.dumps(details[k], ensure_ascii=False) if isinstance(details[k], (dict, list)) else str(details[k]))[:400]}"
                        "</td></tr>" for k in keys)
                    st.html(f'<p class="ts-label" style="margin-top:0.6rem">{t("det_key")}</p>'
                            f"<table class='ts-table'><colgroup><col style='width:34%'><col></colgroup>"
                            f"<tbody>{rows}</tbody></table>")
                with st.expander(t("det_json")):
                    st.json(details, expanded=2)
        with b:
            st.html(f'<p class="ts-label">{t("det_steps")}</p>')
            if status == "ok":
                st.caption(t("det_steps_ok"))
            else:
                key = plan_key(plans, src, status)
                with st.container(key="detsteps"):
                    if key in plans:
                        st.markdown(plans[key])  # Markdown din repo (docs/response-plan.md), nu din evenimente
                    else:
                        st.caption(t("plan_missing", key=key, file=plan_file_for(LANG).relative_to(REPO)))


def detail_gone() -> None:
    with st.container(border=True):
        c1, c2 = st.columns([12, 1], vertical_alignment="center")
        c1.caption(t("det_gone"))
        c2.button(t("det_close"), key="det_close", on_click=close_detail, type="tertiary", icon=":material/close:")


# ---------- harta ----------

# Sablonul tooltip-ului: structura e aici, datele vin din campurile tt_* ale fiecarui punct, ca text simplu.
# Streamlit escapeaza valorile interpolate (verificat pe 1.67), deci motivul din evenimente nu ajunge ca HTML (C4).
TOOLTIP_HTML = ('<div class="ts-tt {tt_dir}"><div class="ts-tt-head"><span class="ts-tt-title">{tt_title}</span>'
                '<span class="ts-pill {tt_status}">{tt_status_l}</span></div>'
                '<div class="ts-tt-row ts-muted">{tt_sub}</div><div class="ts-tt-row ts-tt-reason">{tt_reason}</div>'
                '<div class="ts-tt-row ts-muted">{tt_extra}</div></div>')


def tooltip_fields(title: str, status: str | None, sub: str, reason: str, extra: str, east: bool,
                   south: bool) -> dict:
    """Campurile tooltip-ului. `tt_dir` deschide cardul spre interiorul hartii, ca sa nu iasa din ea."""
    return {"tt_dir": ("s" if south else "n") + ("e" if east else "w"), "tt_title": title,
            "tt_status": status or "none", "tt_status_l": status_l(status) if status else "",
            "tt_sub": sub, "tt_reason": reason, "tt_extra": extra}


TT_COLS = ["tt_dir", "tt_title", "tt_status", "tt_status_l", "tt_sub", "tt_reason", "tt_extra"]


def render_map(view: pd.DataFrame, verdicts: dict, shown_sites: list[str]) -> None:
    # navele fara AIS de la ultima trecere Sentinel-1 a fiecarui loc (centre de celule de 0,01°)
    dark = []
    for s in shown_sites:
        mv = verdicts[s]["sources"].get("maritime")
        for stream in (mv or {}).get("streams", {}).values():
            ev = stream["event"]
            for pos in (ev["details"] or {}).get("without_ais_positions") or []:
                try:
                    dark.append({"lon": float(pos["lon"]), "lat": float(pos["lat"]),
                                 "n": int(pos.get("detections", 1)), "pass": ev["details"].get("pass_time", ""),
                                 "simulated": bool(ev["simulated"])})
                except (KeyError, TypeError, ValueError):
                    continue
    lats = [SITE_INFO[s]["lat"] for s in shown_sites] + [d["lat"] for d in dark]
    lons = [SITE_INFO[s]["lon"] for s in shown_sites] + [d["lon"] for d in dark]
    vs = fit_view(lats, lons)

    def side(lat: float, lon: float) -> tuple[bool, bool]:
        # spre dreapta e loc (coloana cronologiei); spre stanga doar pentru punctele din ultimul sfert al hartii,
        # altfel cardul ar intra sub bara laterala
        dx_px = (lon - vs.longitude) * 512 * 2 ** vs.zoom / 360
        return dx_px > 110, lat < vs.latitude

    sites_rows = []
    for s in shown_sites:
        v, info = verdicts[s], SITE_INFO[s]
        issues = [f"{status_l(x['status'])}: {label(k)}"
                  for k, x in sorted(v["sources"].items(), key=lambda kv: -SEVERITY[kv[1]["status"]])
                  if x["status"] != "ok"][:4]
        sites_rows.append({
            "lon": info["lon"], "lat": info["lat"], "color": RGB[v["status"]] + [110], "line": RGB[v["status"]] + [255],
            **tooltip_fields(site_name(s), v["status"],
                             f'{t("tt_site_verdict")} · {t("tt_sources_live", live=v["live"], total=v["total"])}',
                             " · ".join(issues), "", *side(info["lat"], info["lon"]))})
    layers = [pdk.Layer("ScatterplotLayer", data=pd.DataFrame(sites_rows), get_position=["lon", "lat"],
                        get_fill_color="color", get_line_color="line", get_radius=6000, radius_min_pixels=14,
                        radius_max_pixels=48, stroked=True, line_width_min_pixels=2, pickable=True)]
    geo = view.dropna(subset=["lat", "lon"]).copy() if not view.empty else view
    if not geo.empty:
        # cel mai recent eveniment pentru fiecare (sursa, loc)
        geo = geo.groupby(["source", "lat", "lon"], as_index=False).last()
        # surse diferite in acelasi loc: le decalam putin ca sa se vada toate
        offs = {s: i for i, s in enumerate(SOURCES)}
        geo["plon"] = geo["lon"] + geo["source"].map(offs) * 0.02
        geo["color"] = geo["status"].map(RGB)
        tts = []
        for _, r in geo.iterrows():
            extra = []
            if r["source"] == "maritime" and isinstance(r["details"], dict) and "without_ais" in r["details"]:
                extra.append(t("tt_vessels_without_ais", n=r["details"]["without_ais"]))
            if r["simulated"]:
                extra.append(t("simulated_tag").upper())
            tts.append(tooltip_fields(label(r["source"]), r["status"],
                                      f'{site_name(r["site"])} · {r["time"]:%Y-%m-%d %H:%M} UTC',
                                      event_reason(r["reason"], r["details"], LANG), " · ".join(extra),
                                      *side(r["lat"], r["plon"])))
        geo = pd.concat([geo.reset_index(drop=True), pd.DataFrame(tts)], axis=1)
        layers.append(pdk.Layer(
            "ScatterplotLayer", data=geo[["plon", "lat", "color"] + TT_COLS],
            get_position=["plon", "lat"], get_fill_color="color", get_radius=1500,
            radius_min_pixels=5, radius_max_pixels=16, pickable=True, stroked=True,
            get_line_color=[11, 15, 20], line_width_min_pixels=1,
        ))
    if dark:
        for d in dark:
            d.update(tooltip_fields(t("tt_vessel_title"), None, t("tt_detections", n=d["n"]),
                                    f'{t("tt_pass", t=d["pass"])} · GFW',
                                    t("simulated_tag").upper() if d["simulated"] else "", *side(d["lat"], d["lon"])))
        layers.append(pdk.Layer("ScatterplotLayer", data=pd.DataFrame(dark)[["lon", "lat"] + TT_COLS],
                                get_position=["lon", "lat"],
                                get_fill_color=[int(DARK_VESSEL[i:i + 2], 16) for i in (1, 3, 5)],
                                get_radius=400, radius_min_pixels=4, radius_max_pixels=10, stroked=True,
                                get_line_color=[11, 15, 20], line_width_min_pixels=1, pickable=True))
    # deck.gl pune tooltip-ul la cursor; cardul .ts-tt isi alege directia dupa tt_dir (style.css)
    tip = {"html": TOOLTIP_HTML, "style": {"backgroundColor": "transparent", "padding": "0", "border": "none",
                                           "boxShadow": "none", "maxWidth": "none", "whiteSpace": "normal",
                                           "zIndex": "1000"}}
    st.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=vs, map_style=MAP_STYLE, map_provider="carto",
                             tooltip=tip), height=380)
    items = "".join(f'<span><span class="ts-swatch" style="background:{COLORS[k]}"></span>{escape(status_l(k))}</span>'
                    for k in STATUSES)
    where = "".join(f'<span>{escape(site_name(s))}&nbsp;&nbsp;{status_text(verdicts[s]["status"])}</span>'
                    for s in sorted(shown_sites, key=lambda x: -SITE_INFO[x]["lat"]))
    st.html(f'<div class="ts-legend ts-sites"><span class="ts-label">{t("map_sites")}</span>{where}</div>'
            f'<div class="ts-legend">{items}'
            + (f'<span><span class="ts-swatch" style="background:{DARK_VESSEL}"></span>{t("map_vessel")}</span>'
               if dark else "")
            + f'</div><div class="ts-attrib" style="margin-top:0.3rem">{t("map_caption")}'
            + (f' {t("map_caption_vessels")} {GFW_HTML}' if dark else "") + f' {t("map_basemap")}</div>')


# ---------- cronologia ----------

def render_timeline(view: pd.DataFrame, now: datetime) -> None:
    head, ctl = st.columns([3, 2], vertical_alignment="bottom")
    with head:
        section(t("sec_timeline"), t("sec_timeline_hint"))
    with ctl:
        win = st.segmented_control("Window", list(WINDOWS), default="6 h", key="tl_window",
                                   format_func=lambda w: t("win_all") if w == "All" else w,
                                   label_visibility="collapsed") or "6 h"
    if view.empty:
        notice(t("notice_noevents_label"), t("notice_noevents"))
        return
    lanes = list(dict.fromkeys(view.sort_values("source", key=lambda s: s.map(SOURCES.index))["lane"]))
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
            lane = view.loc[view["source"] == src, "lane"]
            if not lane.empty and src not in set(tv["source"]):
                last = view.loc[view["source"] == src, "time"].max()
                quiet.append({"time": x_start, "lane": lane.iloc[0],
                              "text": t("tl_quiet", age=fmt_age((pd.Timestamp(now) - last).total_seconds()))})
    span_h = (tv["time"].max() - tv["time"].min()).total_seconds() / 3600 if not tv.empty else 0
    fmt = "%d %b %H:%M" if span_h > 24 else "%H:%M"
    tl_cols = ["time", "lane", "status", "simtype", "time_str", "src_l", "site_str", "status_l", "reason_l", "sim",
               "details_str"]
    points = alt.Chart(tv[tl_cols]).mark_point(size=110, filled=True, opacity=0.95, strokeWidth=0).encode(
        x=alt.X("time:T", title=None, scale=x_scale,
                axis=alt.Axis(format=fmt, grid=False, labelFlush=True, tickCount=8)),
        y=alt.Y("lane:N", sort=lanes, scale=alt.Scale(domain=lanes), title=None,
                axis=alt.Axis(grid=True, gridDash=[2, 4], domain=False, ticks=False, labelPadding=10,
                              labelColor=TEXT, labelFontSize=12, labelLimit=140, minExtent=96)),
        color=alt.Color("status:N", scale=alt.Scale(domain=STATUSES, range=[COLORS[k] for k in STATUSES]),
                        legend=None),
        shape=alt.Shape("simtype:N", scale=alt.Scale(domain=["real", "simulated"], range=["circle", "triangle-up"]),
                        legend=None),
        tooltip=[alt.Tooltip("time_str:N", title=t("tt_time")), alt.Tooltip("src_l:N", title=t("tt_source")),
                 alt.Tooltip("site_str:N", title=t("tt_site")), alt.Tooltip("status_l:N", title=t("tt_status")),
                 alt.Tooltip("reason_l:N", title=t("tt_reason")), alt.Tooltip("sim:N", title=t("tt_data")),
                 alt.Tooltip("details_str:N", title=t("tt_details"))],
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
    items = "".join(f'<span><span class="ts-swatch" style="background:{COLORS[k]}"></span>{escape(status_l(k))}</span>'
                    for k in STATUSES)
    st.html(f'<div class="ts-legend">{items}<span><span class="ts-swatch" style="background:{TEXT_2}">'
            f'</span>{t("tl_real")}</span><span><span class="ts-tri"></span>{t("tl_simulated")}</span>'
            f'<span style="color:{ACCENT}">┆ {t("tl_now")}</span>'
            + (f"<span>{t('tl_hidden', n=hidden)}</span>" if hidden else "") + "</div>")

    # kineis: valoarea luminii in timp (folosita si de CAMS)
    k = view[view["source"] == "kineis"].copy()
    k["light"] = pd.to_numeric(k["details"].map(lambda d: d.get("light")), errors="coerce")
    k = k.dropna(subset=["light"])
    if not k.empty:
        with st.expander(t("tl_light")):
            line = alt.Chart(k[["time", "light", "time_str", "status_l", "reason_l"]]).mark_line(point=alt.OverlayMarkDef(size=40, filled=True), color=ACCENT,
                                          strokeWidth=1.5).encode(
                x=alt.X("time:T", title=None, axis=alt.Axis(format="%H:%M", grid=False), scale=alt.Scale(type="utc")),
                y=alt.Y("light:Q", title=t("tl_light_axis"), scale=alt.Scale(domain=[0, 255]),
                        axis=alt.Axis(gridDash=[2, 4], tickCount=4)),
                tooltip=[alt.Tooltip("time_str:N", title=t("tt_time")), alt.Tooltip("light:Q", title=t("tl_light_axis")),
                         alt.Tooltip("status_l:N", title=t("tt_status")), alt.Tooltip("reason_l:N", title=t("tt_reason"))])
            st.altair_chart(dark_chart(line.properties(height=170)), width="stretch", theme=None)


# ---------- alerte active ----------

def render_active(verdicts: dict, shown_sites: list[str], plans: dict, ctx: dict) -> None:
    """Sursele care nu sunt `ok` acum, pe locurile afisate; randul selectat deschide detaliile."""
    active = []
    for s in shown_sites:
        for src, sv in verdicts[s]["sources"].items():
            if sv["status"] != "ok":
                active.append((s, src, sv))
    active.sort(key=lambda a: (-SEVERITY[a[2]["status"]], a[0], SOURCES.index(a[1])))
    n_alert = sum(1 for a in active if a[2]["status"] == "alert")
    n_warn = sum(1 for a in active if a[2]["status"] == "warning")
    section(t("sec_active"), t("sec_active_hint", a=n_alert, w=n_warn, u=len(active) - n_alert - n_warn))
    if not active:
        notice(t("notice_clear_label"), t("notice_clear"))
        return
    st.caption(t("active_select"))
    frame = pd.DataFrame({
        t("th_status"): [status_l(sv["status"]).upper() for _, _, sv in active],
        t("th_site"): [site_name(s) for s, _, _ in active],
        t("th_source"): [label(src) for _, src, _ in active],
        t("th_since"): [fmt_hms(sv["since"]) for _, _, sv in active],
        t("th_last_event"): [age_of(sv) for _, _, sv in active],
        t("th_reason"): [source_reason(sv, LANG) for _, _, sv in active],
        t("th_sim"): [sv["simulated"] for _, _, sv in active],
    })
    selectable("active", status_styler(frame, [sv["status"] for _, _, sv in active], t("th_status")),
               [{"kind": "source", "site": s, "src": src} for s, src, _ in active], len(active))
    render_detail("active", ctx)
    st.html(f'<p class="ts-label" style="margin-top:0.6rem">{t("steps_title")}</p>')
    # un panou pe planul afisat: sursele cu acelasi plan (de exemplu `unknown`) stau impreuna, cu locurile lor
    groups: dict[str, dict] = {}
    for s, src, sv in active:
        g = groups.setdefault(plan_key(plans, src, sv["status"]), {"status": sv["status"], "src": [], "site": []})
        g["src"] += [src] if src not in g["src"] else []
        g["site"] += [s] if s not in g["site"] else []
    for key, g in groups.items():
        title = (f"{status_l(g['status']).upper()} · {', '.join(label(x) for x in g['src'])} · "
                 f"{', '.join(site_name(x) for x in g['site'])}")
        with st.expander(title, icon=":material/checklist:"):
            if key in plans:
                st.markdown(plans[key])  # Markdown din repo (docs/response-plan*.md), nu din evenimente
            else:
                st.caption(t("plan_missing", key=key, file=plan_file_for(LANG).relative_to(REPO)))

if refresh:
    st.fragment(run_every=refresh)(render)()
else:
    render()
