"""Pagina /story: cele doua use case-uri in patru pasi (normal, atac, detectie, raspuns), pentru pitch.

Datele vin din folderele scrise de drill/run_stories.sh (data/events-wind/, data/events-cargo/), cu `story.json`
(ora fiecarui pas). La fiecare pas, verdictul e calculat cu acelasi cod ca dashboard-ul, pe evenimentele de pana
la ora pasului. Textele de aici sunt povestea; cifrele din ele vin din date.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from events import iso_utc, known_by, load_events
from i18n import event_reason, local_time, norm_lang, tr
from verdict import STALE_DEFAULT_MIN, correlate, site_verdict

CASES = {"wind": "events-wind", "cargo": "events-cargo"}
PIECES = ["sensor", "box", "analysis"]

# Pe pas: ce piese au actionat (aprinse pe ecran) si ce arata graficul.
STEP_META = {
    "wind": {
        "normal": {"pieces": [], "show": ["scada", "box", "time"]},
        "attack": {"pieces": [], "show": ["scada", "frozen"], "hide_verdict": True},
        "detect": {"pieces": ["sensor", "box", "analysis"], "show": ["scada", "box", "time"]},
        "respond": {"pieces": ["analysis"], "show": ["scada", "box", "time"], "export": "nis2"},
    },
    "cargo": {
        "normal": {"pieces": [], "show": ["route", "fix", "ais", "lanes_box"]},
        "attack": {"pieces": [], "show": ["route", "ais_screen"], "hide_verdict": True},
        "detect": {"pieces": ["sensor", "box", "analysis"], "show": ["route", "fix", "ais", "last", "lanes_box"]},
        "respond": {"pieces": ["analysis"], "show": ["route", "fix", "ais", "last", "s1", "lanes_box"], "export": "custody"},
    },
}

TEXT = {
    "en": {
        "title_wind": "Wind farm, 3 a.m.",
        "sub_wind": "Wind farm in Dobrogea · remote monitoring blinded, GPS time spoofed",
        "step_normal": "Normal",
        "step_attack": "Attack",
        "step_detect": "Detection",
        "step_respond": "Response",
        "simulated": "SIMULATED",
        "simulated_long": "Simulated scenario. Real: the Kineis decoder, the signature and counter checks, and the verdict. The signed message carries the Galileo OSNMA indicator, not the position; signing the position is planned (v2).",
        "without": "Without TrueSignal",
        "with": "With TrueSignal",
        "verdict": "Verdict",
        "screen": "What the screen says",
        "open_full": "Open the full dashboard",
        "prev": "Back",
        "next": "Next",
        "step_of": "Step {n} of {m}",
        "nis2": "NIS2 early warning (draft)",
        "custody_md": "Custody log (Markdown)",
        "custody_json": "Custody log (JSON)",
        "piece_sensor": "GNSS integrity sensor",
        "piece_box": "Signed field box",
        "piece_analysis": "Analysis layer",
        "piece_sensor_sub": "Galileo OSNMA, interference",
        "piece_box_sub": "HMAC, counter, Kineis satellite",
        "piece_analysis_sub": "correlation, verdict, response, evidence",
        "no_data": "No story data yet. Run drill/run_stories.sh, then reload.",
        "no_alarm": "No alarm",
        "st_ok": "OK",
        "st_warning": "WARNING",
        "st_alert": "ALERT",
        "st_unknown": "UNKNOWN",
        "ch_frozen": "last value still on screen",
        "ch_time_none": "Nobody checks the station's GPS clock. The drift raises no error.",
        "brand_sub": "Use-case story",
        "nav_sites": "Sites",
        "nav_watch": "Watch",
        "nav_story": "Story",
        "case_wind": "Wind farm",
        "tz": "Bucharest time",
        "ch_power": "Export power (MW)",
        "ch_scada": "SCADA reports",
        "ch_box": "Signed field box",
        "ch_time": "GPS time − Galileo OSNMA time (µs)",
        "ch_warn": "warning 1 µs",
        "ch_alert": "alert 10 µs",
        "ch_silent": "SCADA silent",
        "ch_holdover": "station clock on holdover",
        "map_land": "Land",
        "map_sea": "Black Sea",
        "wind_normal_h": "{t} · All normal at the wind farm.",
        "wind_normal_b": ["SCADA reports {n} of {n} turbines, about {mw} MW.",
                          "The signed field box, on its own satellite path, says the same: {box} MW.",
                          "The station's GPS time agrees with Galileo's authenticated time within {us} µs."],
        "wind_attack_h": "{silent} · The SCADA link goes silent. Then the station's GPS time starts to drift.",
        "wind_attack_b": ["Someone jams or cuts the monitoring link. The operator's screen freezes on the last values.",
                          "From {drag}, a spoofer pulls the station's GPS clock, about 1 µs a minute. No error, no alarm.",
                          "In 2022, a cyberattack on a satellite network cut remote access to ~5,800 wind turbines in Germany; they kept running on their own (BSI)."],
        "wind_attack_w": "“Link lost.” Looks like an ordinary outage. The operator waits for it to come back.",
        "wind_detect_h": "{t} · The monitoring link is down, the turbines are running, and the GPS time is wrong.",
        "wind_detect_b": ["SCADA silent for more than 5 minutes: marked unknown, never ok.",
                          "The signed box keeps arriving over Kineis: {box} MW, valid signature, new counter. The turbines are running; only the link is lost.",
                          "GPS time is {us} µs off Galileo's OSNMA-authenticated time (alert above 10 µs): the time is being spoofed."],
        "wind_respond_h": "{t} · The operator acts on signed evidence.",
        "wind_respond_b": ["{hold}: the station clock goes to holdover, so logs and protection keep the right time.",
                           "The field team is sent; the SCADA link is isolated and checked.",
                           "The signed timeline becomes the NIS2 early warning, due within 24 hours (OUG 155/2024, art. 15)."],
        "wind_respond_n": "GPS stays spoofed ({us} µs by now); the station no longer uses it.",
        "title_cargo": "Grain at sea",
        "sub_cargo": "30,000 t on a bulk carrier · Constanța → Bosphorus · theft at sea, ship to ship",
        "case_cargo": "Grain at sea",
        "lane_ais": "AIS (what the vessel says)",
        "lane_tracker": "Ordinary GNSS tracker",
        "lane_cn0": "GNSS C/N0 at the box (dB-Hz)",
        "lane_hatch": "Hatch of hold 3",
        "lane_kineis": "Signed Kineis messages",
        "b_ais_on": "on",
        "b_ais_off": "off",
        "b_ais_spoof": "on, false position",
        "b_ais_screen": "on",
        "b_lost": "signal lost",
        "b_open": "open",
        "b_jam": "jammed",
        "b_ok": "tracking",
        "b_spoof_caught": "contradicts the box",
        "map_route": "Planned route",
        "map_fix": "Position checked with Galileo (receiver at the box, simulated)",
        "map_ais": "AIS position",
        "map_ais_bad": "AIS, false",
        "map_last": "last Galileo-checked fix {t}",
        "map_s1": "Sentinel-1 {t}: 2 vessels without AIS (published 3–5 days later)",
        "map_meet": "meeting point",
        "map_onscreen": "AIS track on screen",
        "cargo_normal_h": "{t} · 30,000 t of wheat sail from Constanța towards the Bosphorus.",
        "cargo_normal_b": ["The box on the hatch cover of hold 3, sealed by the surveyor, reports at every Kineis satellite pass, signed and numbered: hatch closed, and the Galileo OSNMA indicator (the position is verified with Galileo; the position itself is not in the signed message yet).",
                           "The vessel's AIS agrees with the position verified with Galileo. GNSS signal normal: C/N0 {cn0} dB-Hz."],
        "cargo_attack_h": "{t} · Night, about 40 NM east of Constanța: the vessel goes dark.",
        "cargo_attack_b": ["{divert}: it leaves the planned route.",
                           "{aisoff}: AIS off. {spoof}: AIS back on, but false: it shows the vessel still heading south.",
                           "{jamt}: a GNSS jammer on board blinds every ordinary tracker.",
                           "{crane}: a crane vessel without AIS comes alongside. The same pattern moved grain in the Black Sea in 2022–2024: AIS off, cargo transferred at sea."],
        "cargo_attack_w": "An AIS track on route and a tracker that “lost signal”. Nothing alarming.",
        "cargo_detect_h": "{t} · TrueSignal: probable theft in progress.",
        "cargo_detect_b": ["Position: at {chk} the position verified with Galileo (signed indicator) is {nm} NM from what AIS says. AIS is false.",
                           "Jamming: C/N0 drops to {cn0j} dB-Hz, the jamming indicator to {jam}/255. No fix, so the last Galileo-checked position stands: {last}.",
                           "Hatch: opened at sea at {hatch_open}; the signed alarm went out at the next satellite pass, {hatch}, over Kineis (~400 MHz), a band a typical GPS/GSM jammer does not cover.",
                           "Analysis: hatch open + jamming + false AIS = probable theft, high confidence."],
        "cargo_respond_h": "{t} · The cargo owner gets a signed timeline.",
        "cargo_respond_b": ["{call}: the cargo owner alerts the charterer and the insurer; {cg}: the Romanian Coast Guard, with the last Galileo-checked position [example].",
                            "The custody log shows the hatch open at sea from {hatch_open} (signed alarm at {hatch}) to {hatch_end}, GNSS jammed, AIS false, every message signed and numbered.",
                            "Days later, Sentinel-1 (pass {s1}) shows two vessels without AIS at that spot (Global Fishing Watch, 3–5 days delay).",
                            "Without TrueSignal: the {tons} t shortage (~€{eur} m at €{p0}–{p1}/t, to verify) shows up at discharge and is blamed on the draft survey."],
        "cargo_respond_n": "We do not stop the theft. We shorten the time to react and hand over the proof.",
    },
    "ro": {
        "title_wind": "Parc eolian, ora 3 noaptea",
        "sub_wind": "Parc eolian în Dobrogea · monitorizare orbită, timp GPS falsificat",
        "step_normal": "Normal",
        "step_attack": "Atac",
        "step_detect": "Detecție",
        "step_respond": "Răspuns",
        "simulated": "SIMULAT",
        "simulated_long": "Scenariu simulat. Real: decodorul Kineis, verificarea semnăturii și a contorului, verdictul. Mesajul semnat poartă indicatorul Galileo OSNMA, nu poziția; semnarea poziției e planificată (v2).",
        "without": "Fără TrueSignal",
        "with": "Cu TrueSignal",
        "verdict": "Verdict",
        "screen": "Ce arată ecranul",
        "open_full": "Deschide dashboard-ul complet",
        "prev": "Înapoi",
        "next": "Înainte",
        "step_of": "Pasul {n} din {m}",
        "nis2": "Avertizare timpurie NIS2 (ciornă)",
        "custody_md": "Jurnal de custodie (Markdown)",
        "custody_json": "Jurnal de custodie (JSON)",
        "piece_sensor": "Senzor GNSS de integritate",
        "piece_box": "Cutie de teren semnată",
        "piece_analysis": "Stratul de analiză",
        "piece_sensor_sub": "Galileo OSNMA, interferență",
        "piece_box_sub": "HMAC, contor, satelit Kineis",
        "piece_analysis_sub": "corelare, verdict, răspuns, dovezi",
        "no_data": "Încă nu sunt date pentru poveste. Rulează drill/run_stories.sh, apoi reîncarcă.",
        "no_alarm": "Nicio alarmă",
        "st_ok": "OK",
        "st_warning": "AVERTIZARE",
        "st_alert": "ALERTĂ",
        "st_unknown": "NECUNOSCUT",
        "ch_frozen": "ultima valoare rămâne pe ecran",
        "ch_time_none": "Nimeni nu verifică ceasul GPS al stației. Alunecarea nu dă nicio eroare.",
        "brand_sub": "Povestea unui use case",
        "nav_sites": "Locuri",
        "nav_watch": "Urmărire",
        "nav_story": "Poveste",
        "case_wind": "Parc eolian",
        "tz": "ora României",
        "ch_power": "Puterea exportată (MW)",
        "ch_scada": "SCADA raportează",
        "ch_box": "Cutia de teren semnată",
        "ch_time": "Timpul GPS − timpul Galileo OSNMA (µs)",
        "ch_warn": "avertizare 1 µs",
        "ch_alert": "alertă 10 µs",
        "ch_silent": "SCADA tace",
        "ch_holdover": "ceasul stației pe rezervă",
        "map_land": "Uscat",
        "map_sea": "Marea Neagră",
        "wind_normal_h": "{t} · Totul e normal la parcul eolian.",
        "wind_normal_b": ["SCADA raportează {n} din {n} turbine, aproximativ {mw} MW.",
                          "Cutia de teren semnată, pe calea ei prin satelit, spune același lucru: {box} MW.",
                          "Timpul GPS al stației se potrivește cu timpul Galileo autentificat, la {us} µs."],
        "wind_attack_h": "{silent} · Legătura SCADA tace. Apoi timpul GPS al stației începe să alunece.",
        "wind_attack_b": ["Cineva bruiază sau taie legătura de monitorizare. Ecranul operatorului îngheață pe ultimele valori.",
                          "De la {drag}, un atacator trage ceasul GPS al stației, cam 1 µs pe minut. Nicio eroare, nicio alarmă.",
                          "În 2022, un atac cibernetic asupra unei rețele de satelit a tăiat accesul de la distanță la ~5.800 de turbine din Germania; au mers singure (BSI)."],
        "wind_attack_w": "„Legătură pierdută.” Pare o pană obișnuită. Operatorul așteaptă să revină.",
        "wind_detect_h": "{t} · Legătura de monitorizare a căzut, turbinele merg, iar timpul GPS e greșit.",
        "wind_detect_b": ["SCADA tace de peste 5 minute: marcată necunoscută, niciodată ok.",
                          "Cutia semnată sosește în continuare prin Kineis: {box} MW, semnătură validă, contor nou. Turbinele merg; doar legătura s-a pierdut.",
                          "Timpul GPS e la {us} µs de timpul Galileo autentificat prin OSNMA (alertă peste 10 µs): timpul e falsificat."],
        "wind_respond_h": "{t} · Operatorul acționează pe dovezi semnate.",
        "wind_respond_b": ["{hold}: ceasul stației trece pe rezervă, deci jurnalele și protecțiile țin ora corectă.",
                           "Echipa de teren pleacă; legătura SCADA e izolată și verificată.",
                           "Cronologia semnată devine avertizarea timpurie NIS2, de trimis în 24 de ore (OUG 155/2024, art. 15)."],
        "wind_respond_n": "GPS-ul rămâne falsificat ({us} µs acum); stația nu-l mai folosește.",
        "title_cargo": "Grâu pe mare",
        "sub_cargo": "30.000 t pe un vrachier · Constanța → Bosfor · furt pe mare, de la navă la navă",
        "case_cargo": "Grâu pe mare",
        "lane_ais": "AIS (ce spune nava)",
        "lane_tracker": "Tracker GNSS obișnuit",
        "lane_cn0": "C/N0 GNSS la cutie (dB-Hz)",
        "lane_hatch": "Trapa magaziei 3",
        "lane_kineis": "Mesaje Kineis semnate",
        "b_ais_on": "pornit",
        "b_ais_off": "oprit",
        "b_ais_spoof": "pornit, poziție falsă",
        "b_ais_screen": "pornit",
        "b_lost": "semnal pierdut",
        "b_open": "deschisă",
        "b_jam": "bruiat",
        "b_ok": "urmărește",
        "b_spoof_caught": "contrazice cutia",
        "map_route": "Ruta planificată",
        "map_fix": "Poziția verificată cu Galileo (receptorul cutiei, simulat)",
        "map_ais": "Poziția AIS",
        "map_ais_bad": "AIS, fals",
        "map_last": "ultima verificată cu Galileo {t}",
        "map_s1": "Sentinel-1 {t}: 2 nave fără AIS (publicat după 3–5 zile)",
        "map_meet": "punctul de întâlnire",
        "map_onscreen": "traseul AIS de pe ecran",
        "cargo_normal_h": "{t} · 30.000 t de grâu pleacă din Constanța spre Bosfor.",
        "cargo_normal_b": ["Cutia de pe capacul magaziei 3, sigilată de inspector, raportează la fiecare trecere a satelitului Kineis, semnat și numerotat: trapa închisă și indicatorul Galileo OSNMA (poziția e verificată cu Galileo; poziția însăși nu e încă în mesajul semnat).",
                           "AIS-ul navei se potrivește cu poziția verificată cu Galileo. Semnal GNSS normal: C/N0 {cn0} dB-Hz."],
        "cargo_attack_h": "{t} · Noaptea, la ~40 NM est de Constanța, nava dispare.",
        "cargo_attack_b": ["{divert}: părăsește ruta planificată.",
                           "{aisoff}: AIS oprit. {spoof}: AIS-ul revine, dar fals: arată nava mergând în continuare spre sud.",
                           "{jamt}: un bruiaj GNSS de la bord orbește orice tracker obișnuit.",
                           "{crane}: o navă cu macara, fără AIS, acostează alături. Tot așa a fost mutat grâu în Marea Neagră în 2022–2024: AIS oprit, marfă transbordată pe mare."],
        "cargo_attack_w": "Un traseu AIS pe rută și un tracker care „a pierdut semnalul”. Nimic alarmant.",
        "cargo_detect_h": "{t} · TrueSignal: furt probabil în curs.",
        "cargo_detect_b": ["Poziția: la {chk}, poziția verificată cu Galileo (indicatorul semnat) e la {nm} NM de ce spune AIS-ul. AIS-ul e fals.",
                           "Bruiajul: C/N0 cade la {cn0j} dB-Hz, indicatorul de bruiaj urcă la {jam}/255. Fără fix, rămâne ultima poziție verificată cu Galileo: {last}.",
                           "Trapa: deschisă pe mare la {hatch_open}; alarma semnată a plecat la următoarea trecere a satelitului, la {hatch}, prin Kineis (~400 MHz), o bandă pe care un bruiaj GPS/GSM tipic nu o acoperă.",
                           "Analiza: trapă deschisă + bruiaj + AIS fals = furt probabil, încredere mare."],
        "cargo_respond_h": "{t} · Proprietarul mărfii primește o cronologie semnată.",
        "cargo_respond_b": ["{call}: proprietarul mărfii anunță navlositorul și asigurătorul; {cg}: Garda de Coastă, cu ultima poziție verificată cu Galileo [exemplu].",
                            "Jurnalul de custodie arată trapa deschisă pe mare de la {hatch_open} (alarma semnată la {hatch}) la {hatch_end}, GNSS bruiat, AIS fals, fiecare mesaj semnat și numerotat.",
                            "După câteva zile, Sentinel-1 (trecerea de la {s1}) arată două nave fără AIS exact acolo (Global Fishing Watch, întârziere 3–5 zile).",
                            "Fără TrueSignal: lipsa de {tons} t (~{eur} mil. € la {p0}–{p1} €/t, de verificat) apare la descărcare și e pusă pe seama cântăririi (draft survey)."],
        "cargo_respond_n": "Nu oprim furtul. Scurtăm timpul până la reacție și dăm dovada.",
    },
}


def _label(src: str, sv: dict, lang: str) -> str:
    ev = sv["streams"][sv["decided_by"]]["event"] if sv["streams"] else {}
    if src == "galileo" and (ev.get("details") or {}).get("check") == "time":
        return tr(lang, "src_galileo_time")
    return tr(lang, f"src_{src}")


_iso = iso_utc  # events.iso_utc: un singur formatator ISO UTC


def _hm(s: str | None) -> str:
    """HH:MM in ora Romaniei: orele din replici (03:00 la parcul eolian, 23:55 pe mare) sunt ora locala; datele raman UTC."""
    return local_time(s, "%H:%M")


def _num(x, lang: str, nd: int = 1) -> str:
    s = f"{x:.{nd}f}"
    return s.replace(".", ",") if lang == "ro" else s


def _fmt(v, **kw):
    if isinstance(v, list):
        return [x.format(**kw) for x in v]
    return v.format(**kw)


def _known_at(df: pd.DataFrame, at: datetime) -> pd.DataFrame:
    """Ce se stia la ora `at`: evenimentele de pana atunci, fara dovezile publicate mai tarziu (`details.available_at`,
    de exemplu o trecere Sentinel-1 pe care GFW o publica dupa 3-5 zile)."""
    if df.empty:
        return df
    return known_by(df[df["time"] <= at], at)


def _n(v):
    """Un numar din details (finit), altfel None: pagina pune valorile in SVG, deci nu trec siruri (C4)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")):
        return None
    return v


def _rows(df: pd.DataFrame, src: str) -> list[dict]:
    return df[df["source"] == src].to_dict("records") if not df.empty else []


def build_story(repo: Path, case: str, lang: str = "en", stale: dict | None = None) -> dict:
    """`stale`: limitele de vechime efective (server.STALE, cu TRUESIGNAL_STALE_MIN), ca /story si /?mode=wind|cargo
    sa dea acelasi verdict pe aceleasi date."""
    lang = norm_lang(lang)
    stale = STALE_DEFAULT_MIN if stale is None else stale
    T = TEXT[lang]
    directory = repo / "data" / CASES[case]
    meta_path = directory / "story.json"
    base = {"case": case, "lang": lang, "t": {k: v for k, v in T.items() if not k.startswith(("wind_", "cargo_"))},
            "pieces": PIECES, "events_dir": str(directory.relative_to(repo))}
    if not meta_path.exists():
        return {**base, "ready": False}
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    res = load_events(directory)
    df = res.events
    site = meta["site"]
    steps = []
    for s in meta["steps"]:
        at = pd.Timestamp(s["at"]).to_pydatetime()
        cut = _known_at(df, at)
        v = site_verdict(cut, site, at, stale, present_only=True)
        corrs = correlate(cut, site, at, stale_min=stale)
        steps.append({"id": s["id"], "at": s["at"], "status": v["status"],
                      "sources": {k: {"status": x["status"], "simulated": x["simulated"], "label": _label(k, x, lang),
                                      "reason": event_reason(x["streams"][x["decided_by"]]["event"].get("reason"),
                                                             x["streams"][x["decided_by"]]["event"].get("details"), lang)
                                      if x["streams"] else ""} for k, x in v["sources"].items()},
                      "correlations": [{"type": c["type"], "confidence": c["confidence"], "title": c["title"][lang]}
                                       for c in corrs],
                      **STEP_META[case][s["id"]]})
    series = _series_wind(df) if case == "wind" else _series_cargo(df)
    texts = _texts_wind(T, meta, df, steps, lang) if case == "wind" else _texts_cargo(T, meta, df, steps, lang)
    for st in steps:
        st.update(texts[st["id"]])
    return {**base, "ready": True, "site": site, "site_name": tr(lang, f"site_{site}"), "meta": meta,
            "title": T[f"title_{case}"], "subtitle": T[f"sub_{case}"], "steps": steps, "series": series,
            "simulated": bool(df["simulated"].all()) if not df.empty else True}


# ---------------------------------------------------------------- vant

def _series_wind(df: pd.DataFrame) -> dict:
    return {
        "scada": [{"t": _iso(e["time"]), "mw": _n(e["details"].get("export_mw")), "status": e["status"]} for e in _rows(df, "scada")],
        "box": [{"t": _iso(e["time"]), "mw": _n(e["details"].get("export_mw")), "status": e["status"],
                 "counter": _n(e["details"].get("counter"))} for e in _rows(df, "kineis")],
        "time": [{"t": _iso(e["time"]), "us": _n(e["details"].get("gps_minus_galileo_us")), "status": e["status"],
                  "clock": e["details"].get("station_clock")} for e in _rows(df, "galileo")],
    }


def _at(rows: list[dict], at: str, key: str):
    vals = [r[key] for r in rows if r["t"] <= at and r.get(key) is not None]
    return vals[-1] if vals else None


def _texts_wind(T, meta, df, steps, lang) -> dict:
    s = _series_wind(df)
    out = {}
    for st in steps:
        at, sid = st["at"], st["id"]
        kw = {"t": _hm(at), "n": meta.get("turbines", 12), "silent": _hm(meta["scada_silent_at"]),
              "drag": _hm(meta["drag_from"]), "hold": _hm(meta["holdover_at"]),
              "mw": _num(_at(s["scada"], at, "mw") or 0, lang), "box": _num(_at(s["box"], at, "mw") or 0, lang),
              "us": _num(abs(_at(s["time"], at, "us") or 0), lang, 2 if abs(_at(s["time"], at, "us") or 0) < 1 else 1)}
        out[sid] = {"headline": _fmt(T[f"wind_{sid}_h"], **kw), "beats": _fmt(T[f"wind_{sid}_b"], **kw),
                    "without": T.get(f"wind_{sid}_w"), "note": _fmt(T[f"wind_{sid}_n"], **kw) if f"wind_{sid}_n" in T else None}
    return out


# ---------------------------------------------------------------- marfa

def _series_cargo(df: pd.DataFrame) -> dict:
    cargo = {_iso(e["time"]): e for e in _rows(df, "cargo")}
    msgs = []
    for e in _rows(df, "kineis"):
        d, t = e["details"], _iso(e["time"])
        c = cargo.get(t) or {}
        cd = c.get("details") or {}
        msgs.append({"t": t, "verified": d.get("verified") is True, "cn0": _n(d.get("potentiometer")), "jam": _n(d.get("sound")),
                     "open": bool(cd.get("open")), "jamming": bool(cd.get("jamming")), "fix": bool(cd.get("fix")),
                     "lat": e.get("lat") if cd.get("fix") else None, "lon": e.get("lon") if cd.get("fix") else None,
                     "ais": cd.get("ais"), "ais_nm": _n(cd.get("ais_distance_nm")), "status": c.get("status", "unknown"),
                     "theft": bool(cd.get("theft_probable"))})
    s1 = [{"t": _iso(e["time"]), "available_at": (e["details"] or {}).get("available_at"),
           "positions": (e["details"] or {}).get("without_ais_positions") or []} for e in _rows(df, "maritime")]
    return {"msgs": msgs, "s1": s1}


def _texts_cargo(T, meta, df, steps, lang) -> dict:
    s = _series_cargo(df)
    m = s["msgs"]
    chk = next((x for x in m if x["ais"] == "contradicts"), None)
    jam = next((x for x in m if x["jamming"]), None)
    hatch = next((x for x in m if x["open"]), None)
    hatch_end = next((x for x in m if hatch and x["t"] > hatch["t"] and not x["open"]), None)
    last = [x for x in m if x["fix"] and jam and x["t"] < jam["t"]]
    lo, hi = meta["eur_per_t"]
    out = {}
    for st in steps:
        at, sid = st["at"], st["id"]
        seen = [x for x in m if x["t"] <= at and x["cn0"] is not None]
        kw = {"t": _hm(at), "cn0": seen[-1]["cn0"] if seen else "–", "divert": _hm(meta["divert_at"]),
              "aisoff": _hm(meta["ais_off"][0]), "spoof": _hm(meta["ais_spoof"][0]), "jam": jam["jam"] if jam else "–", "jamt": _hm(meta["jam"][0]),
              "crane": _hm(meta["crane"][0]), "chk": _hm(chk["t"]) if chk else "–",
              "nm": _num(chk["ais_nm"], lang, 0) if chk else "–", "cn0j": jam["cn0"] if jam else "–",
              "last": (f"{last[-1]['lat']:.3f}, {last[-1]['lon']:.3f} · {_hm(last[-1]['t'])}" if last else "–"),
              "hatch": _hm(hatch["t"]) if hatch else "–", "hatch_open": _hm(meta["hatch"][0]) if meta.get("hatch") else "–", "hatch_end": _hm(hatch_end["t"]) if hatch_end else "–",
              "call": _hm(meta["call_at"]), "cg": _hm(meta["coast_guard_at"]), "s1": _hm(meta["s1_pass"]),
              "tons": f"{meta['tons']:,}".replace(",", "." if lang == "ro" else ","),
              "eur": f"{meta['tons'] * lo / 1e6:.1f}–{meta['tons'] * hi / 1e6:.1f}".replace(".", "," if lang == "ro" else "."),
              "p0": lo, "p1": hi}
        out[sid] = {"headline": _fmt(T[f"cargo_{sid}_h"], **kw), "beats": _fmt(T[f"cargo_{sid}_b"], **kw),
                    "without": T.get(f"cargo_{sid}_w"), "note": _fmt(T[f"cargo_{sid}_n"], **kw) if f"cargo_{sid}_n" in T else None}
    return out
