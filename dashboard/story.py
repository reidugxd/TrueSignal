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

from events import load_events
from i18n import event_reason, norm_lang, tr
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
        "normal": {"pieces": [], "show": ["signed"]},
        "attack": {"pieces": [], "show": ["screen", "reported", "bands"], "hide_verdict": True},
        "detect": {"pieces": ["sensor", "box", "analysis"], "show": ["signed", "claimed", "reported", "trusted", "bands", "route"]},
        "respond": {"pieces": ["analysis"], "show": ["signed", "claimed", "trusted", "without", "bands", "route"], "export": "custody"},
    },
}

TEXT = {
    "en": {
        "title_wind": "Mihai's night", "sub_wind": "Wind farm in Dobrogea · remote monitoring blinded, GPS time spoofed",
        "title_cargo": "Ana's container", "sub_cargo": "Frozen cargo at -18 °C · Constanța → Istanbul",
        "step_normal": "Normal", "step_attack": "Attack", "step_detect": "Detection", "step_respond": "Response",
        "simulated": "SIMULATED", "simulated_long": "Simulated scenario. Real: the signed message format, the Kineis decoder, the checks and the verdict.",
        "without": "Without TrueSignal", "with": "With TrueSignal", "verdict": "Verdict", "screen": "What the screen says",
        "open_full": "Open the full dashboard", "prev": "Back", "next": "Next", "step_of": "Step {n} of {m}",
        "nis2": "NIS2 early warning (draft)", "custody_md": "Custody log (Markdown)", "custody_json": "Custody log (JSON)",
        "piece_sensor": "GNSS integrity sensor", "piece_box": "Signed field box", "piece_analysis": "Analysis layer",
        "piece_sensor_sub": "Galileo OSNMA, interference", "piece_box_sub": "HMAC, counter, Kineis satellite",
        "piece_analysis_sub": "correlation, verdict, response, evidence",
        "no_data": "No story data yet. Run drill/run_stories.sh, then reload.",
        "no_alarm": "No alarm", "st_ok": "OK", "st_warning": "WARNING", "st_alert": "ALERT", "st_unknown": "UNKNOWN",
        "ch_frozen": "last value still on screen", "ch_time_none": "Nobody checks the station's GPS clock. The drift raises no error.",
        "ch_screen": "what the tracker shows", "ch_rejected": "rejected", "ch_arrival": "≈ {v} °C on arrival ({t})",
        "ch_trusted_at": "last trusted {t}", "ch_on_land": "on land", "brand_sub": "Use-case story",
        "nav_sites": "Sites", "nav_watch": "Watch", "nav_story": "Story", "case_wind": "Mihai · wind farm", "case_cargo": "Ana · cargo",
        "time_utc": "UTC",
        # chart labels
        "ch_power": "Export power (MW)", "ch_scada": "SCADA reports", "ch_box": "Signed field box", "ch_time": "GPS time − Galileo OSNMA time (µs)",
        "ch_warn": "warning 1 µs", "ch_alert": "alert 10 µs", "ch_silent": "SCADA silent", "ch_holdover": "station clock on holdover",
        "ch_temp": "Air temperature in the container (°C)", "ch_signed": "Signed (accepted)", "ch_claimed": "Fake “-18 °C” (rejected)",
        "ch_limit": "-15 °C: limit of brief rises (Dir. 89/108/EEC)", "ch_without": "Without TrueSignal (no one acts)",
        "ch_door": "door open", "ch_power_off": "reefer power off", "ch_spoof": "GNSS spoofed",
        "map_route": "True route", "map_reported": "Position the box reports", "map_trusted": "Last trusted position",
        "map_land": "Land", "map_sea": "Black Sea",
        # wind story
        "wind_normal_h": "{t} · All normal at the wind farm.",
        "wind_normal_b": ["SCADA reports {n} of {n} turbines, about {mw} MW.",
                          "The signed field box, on its own satellite path, says the same: {box} MW.",
                          "The station's GPS time agrees with Galileo's authenticated time within {us} µs."],
        "wind_attack_h": "{silent} · The SCADA link goes silent. Then the station's GPS time starts to drift.",
        "wind_attack_b": ["Someone jams or cuts the monitoring link. Mihai's screen freezes on the last values.",
                          "From {drag}, a spoofer pulls the station's GPS clock, about 1 µs a minute. No error, no alarm.",
                          "In 2022, ~5,800 wind turbines in Germany lost remote maintenance this way and ran on their own (BSI)."],
        "wind_attack_w": "“Link lost.” Looks like an ordinary outage. Mihai waits for it to come back.",
        "wind_detect_h": "{t} · The operator is blind, but the site is alive, and the time is wrong.",
        "wind_detect_b": ["SCADA silent for more than 5 minutes: marked unknown, never ok.",
                          "The signed box keeps arriving over Kineis: {box} MW, valid signature, new counter. The turbines are running; only the link is lost.",
                          "GPS time is {us} µs off Galileo's OSNMA-authenticated time (alert above 10 µs): the time is being spoofed."],
        "wind_respond_h": "{t} · Mihai acts on evidence, not on guesses.",
        "wind_respond_b": ["{hold}: the station clock goes to holdover, so logs and protection keep the right time.",
                           "The field team is sent; the SCADA link is isolated and checked.",
                           "The signed timeline becomes the NIS2 early warning, due within 24 hours (OUG 155/2024, art. 15)."],
        "wind_respond_n": "GPS stays spoofed ({us} µs by now); the station no longer uses it.",
        # cargo story
        "cargo_normal_h": "{t} · Frozen meat at {temp} °C waits in the Constanța reefer yard.",
        "cargo_normal_b": ["Every 15 minutes the box on the container sends signed values: temperature, door, position.",
                           "The position is checked with Galileo OSNMA. A short defrost cycle at 00:00 (to ~-16 °C) is normal."],
        "cargo_attack_h": "{t} · Four things happen overnight and at sea. An ordinary tracker sees none of them.",
        "cargo_attack_b": ["{door}: the door opens for {door_min} minutes in the terminal, outside any planned stop.",
                           "{off}: the reefer unit loses power. The air warms about 1 °C an hour.",
                           "{fake}: fake “-18 °C, all normal” messages start to arrive.",
                           "{spoof}: GNSS is spoofed. The container “jumps” onto land west of Eforie, then circles (the pattern Spire reported east of Constanța in spring 2025)."],
        "cargo_attack_w": "The tracker says -18 °C, door closed. The map shows a glitch on land.",
        "cargo_detect_h": "{t} · TrueSignal separates what is signed from what is claimed.",
        "cargo_detect_b": ["Door: the opening at {door} is recorded as a custody break, while the terminal had custody.",
                           "Fake messages: rejected, {hmac} with a wrong signature and {replay} old message sent again.",
                           "Temperature: the signed values rise for an hour (+{rate} °C/h). Warning at {trend}: is the unit still cooling?",
                           "Position: OSNMA failed at the box, plus a {kn}-knot jump onto land. Position not trusted; the last trusted one is at sea."],
        "cargo_respond_h": "{t} · The cargo is saved, and the log proves it.",
        "cargo_respond_b": ["{call}: Ana calls the vessel. {on}: the crew finds the unit unplugged and reconnects it.",
                            "The signed temperature peaks at {peak} °C and never goes above -15 °C.",
                            "Without TrueSignal: about {arr} °C on arrival at {arrival}, and the cargo is rejected.",
                            "The custody log lists every message, its signature, counter, position status and custodian, in a hash chain. The seal is checked at Istanbul because of the door opening."],
    },
    "ro": {
        "title_wind": "Noaptea lui Mihai", "sub_wind": "Parc eolian în Dobrogea · monitorizare orbită, timp GPS falsificat",
        "title_cargo": "Containerul Anei", "sub_cargo": "Marfă congelată la -18 °C · Constanța → Istanbul",
        "step_normal": "Normal", "step_attack": "Atac", "step_detect": "Detecție", "step_respond": "Răspuns",
        "simulated": "SIMULAT", "simulated_long": "Scenariu simulat. Real: formatul semnat al mesajului, decodorul Kineis, verificările și verdictul.",
        "without": "Fără TrueSignal", "with": "Cu TrueSignal", "verdict": "Verdict", "screen": "Ce arată ecranul",
        "open_full": "Deschide dashboard-ul complet", "prev": "Înapoi", "next": "Înainte", "step_of": "Pasul {n} din {m}",
        "nis2": "Avertizare timpurie NIS2 (ciornă)", "custody_md": "Jurnal de custodie (Markdown)", "custody_json": "Jurnal de custodie (JSON)",
        "piece_sensor": "Senzor GNSS de integritate", "piece_box": "Cutie de teren semnată", "piece_analysis": "Stratul de analiză",
        "piece_sensor_sub": "Galileo OSNMA, interferență", "piece_box_sub": "HMAC, contor, satelit Kineis",
        "piece_analysis_sub": "corelare, verdict, răspuns, dovezi",
        "no_data": "Încă nu sunt date pentru poveste. Rulează drill/run_stories.sh, apoi reîncarcă.",
        "no_alarm": "Nicio alarmă", "st_ok": "OK", "st_warning": "AVERTIZARE", "st_alert": "ALERTĂ", "st_unknown": "NECUNOSCUT",
        "ch_frozen": "ultima valoare rămâne pe ecran", "ch_time_none": "Nimeni nu verifică ceasul GPS al stației. Alunecarea nu dă nicio eroare.",
        "ch_screen": "ce arată trackerul", "ch_rejected": "respins", "ch_arrival": "≈ {v} °C la sosire ({t})",
        "ch_trusted_at": "ultima de încredere {t}", "ch_on_land": "pe uscat", "brand_sub": "Povestea unui use case",
        "nav_sites": "Locuri", "nav_watch": "Urmărire", "nav_story": "Poveste", "case_wind": "Mihai · parc eolian", "case_cargo": "Ana · marfă",
        "time_utc": "UTC",
        "ch_power": "Puterea exportată (MW)", "ch_scada": "SCADA raportează", "ch_box": "Cutia de teren semnată", "ch_time": "Timpul GPS − timpul Galileo OSNMA (µs)",
        "ch_warn": "avertizare 1 µs", "ch_alert": "alertă 10 µs", "ch_silent": "SCADA tace", "ch_holdover": "ceasul stației pe rezervă",
        "ch_temp": "Temperatura aerului din container (°C)", "ch_signed": "Semnat (acceptat)", "ch_claimed": "„-18 °C” fals (respins)",
        "ch_limit": "-15 °C: limita creșterilor scurte (Dir. 89/108/CEE)", "ch_without": "Fără TrueSignal (nimeni nu intervine)",
        "ch_door": "ușa deschisă", "ch_power_off": "fără alimentare", "ch_spoof": "GNSS falsificat",
        "map_route": "Traseul real", "map_reported": "Poziția raportată de cutie", "map_trusted": "Ultima poziție de încredere",
        "map_land": "Uscat", "map_sea": "Marea Neagră",
        "wind_normal_h": "{t} · Totul e normal la parcul eolian.",
        "wind_normal_b": ["SCADA raportează {n} din {n} turbine, aproximativ {mw} MW.",
                          "Cutia de teren semnată, pe calea ei prin satelit, spune același lucru: {box} MW.",
                          "Timpul GPS al stației se potrivește cu timpul Galileo autentificat, la {us} µs."],
        "wind_attack_h": "{silent} · Legătura SCADA tace. Apoi timpul GPS al stației începe să alunece.",
        "wind_attack_b": ["Cineva bruiază sau taie legătura de monitorizare. Ecranul lui Mihai îngheață pe ultimele valori.",
                          "De la {drag}, un atacator trage ceasul GPS al stației, cam 1 µs pe minut. Nicio eroare, nicio alarmă.",
                          "În 2022, ~5.800 de turbine din Germania au pierdut așa mentenanța de la distanță și au mers singure (BSI)."],
        "wind_attack_w": "„Legătură pierdută.” Pare o pană obișnuită. Mihai așteaptă să revină.",
        "wind_detect_h": "{t} · Operatorul e orb, dar locul e viu, iar timpul e greșit.",
        "wind_detect_b": ["SCADA tace de peste 5 minute: marcată necunoscută, niciodată ok.",
                          "Cutia semnată sosește în continuare prin Kineis: {box} MW, semnătură validă, contor nou. Turbinele merg; doar legătura s-a pierdut.",
                          "Timpul GPS e la {us} µs de timpul Galileo autentificat prin OSNMA (alertă peste 10 µs): timpul e falsificat."],
        "wind_respond_h": "{t} · Mihai acționează pe dovezi, nu pe presupuneri.",
        "wind_respond_b": ["{hold}: ceasul stației trece pe rezervă, deci jurnalele și protecțiile țin ora corectă.",
                           "Echipa de teren pleacă; legătura SCADA e izolată și verificată.",
                           "Cronologia semnată devine avertizarea timpurie NIS2, de trimis în 24 de ore (OUG 155/2024, art. 15)."],
        "wind_respond_n": "GPS-ul rămâne falsificat ({us} µs acum); stația nu-l mai folosește.",
        "cargo_normal_h": "{t} · Carnea congelată, la {temp} °C, așteaptă în curtea frigorifică din Constanța.",
        "cargo_normal_b": ["La 15 minute, cutia de pe container trimite valori semnate: temperatura, ușa, poziția.",
                           "Poziția e verificată cu Galileo OSNMA. Un ciclu scurt de dezghețare la 00:00 (până la ~-16 °C) e normal."],
        "cargo_attack_h": "{t} · Patru lucruri se întâmplă noaptea și pe mare. Un tracker obișnuit nu vede niciunul.",
        "cargo_attack_b": ["{door}: ușa se deschide {door_min} minute în terminal, în afara oricărei opriri planificate.",
                           "{off}: unitatea frigorifică rămâne fără alimentare. Aerul se încălzește cu ~1 °C pe oră.",
                           "{fake}: încep să sosească mesaje false „-18 °C, totul normal”.",
                           "{spoof}: GNSS-ul e falsificat. Containerul „sare” pe uscat, la vest de Eforie, apoi se învârte în cerc (tiparul raportat de Spire la est de Constanța, în primăvara 2025)."],
        "cargo_attack_w": "Trackerul spune -18 °C, ușa închisă. Harta arată o eroare pe uscat.",
        "cargo_detect_h": "{t} · TrueSignal desparte ce e semnat de ce e doar pretins.",
        "cargo_detect_b": ["Ușa: deschiderea de la {door} e înregistrată ca rupere a custodiei, cât terminalul avea custodia.",
                           "Mesajele false: respinse, {hmac} cu semnătura greșită și {replay} mesaj vechi trimis din nou.",
                           "Temperatura: valorile semnate urcă de o oră (+{rate} °C/h). Avertizare la {trend}: mai răcește unitatea?",
                           "Poziția: OSNMA a eșuat la cutie, plus un salt de {kn} noduri pe uscat. Poziția nu e de încredere; ultima de încredere e pe mare."],
        "cargo_respond_h": "{t} · Marfa e salvată, iar jurnalul o dovedește.",
        "cargo_respond_b": ["{call}: Ana sună nava. {on}: echipajul găsește unitatea deconectată și o reconectează.",
                            "Temperatura semnată atinge maximum {peak} °C și nu trece niciodată de -15 °C.",
                            "Fără TrueSignal: aproximativ {arr} °C la sosire, la {arrival}, iar marfa e respinsă.",
                            "Jurnalul de custodie arată fiecare mesaj, semnătura, contorul, starea poziției și custodia, într-un lanț de hash-uri. Sigiliul se verifică la Istanbul, din cauza ușii deschise."],
    },
}


def _label(src: str, sv: dict, lang: str) -> str:
    ev = sv["streams"][sv["decided_by"]]["event"] if sv["streams"] else {}
    if src == "galileo" and (ev.get("details") or {}).get("check") == "time":
        return tr(lang, "src_galileo_time")
    return tr(lang, f"src_{src}")


def _iso(t) -> str | None:
    return None if t is None else pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _hm(s: str | None) -> str:
    return (s or "")[11:16]


def _num(x, lang: str, nd: int = 1) -> str:
    s = f"{x:.{nd}f}"
    return s.replace(".", ",") if lang == "ro" else s


def _fmt(v, **kw):
    if isinstance(v, list):
        return [x.format(**kw) for x in v]
    return v.format(**kw)


def _rows(df: pd.DataFrame, src: str) -> list[dict]:
    return df[df["source"] == src].to_dict("records") if not df.empty else []


def build_story(repo: Path, case: str, lang: str = "en") -> dict:
    lang = norm_lang(lang)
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
        cut = df[df["time"] <= at]
        v = site_verdict(cut, site, at, STALE_DEFAULT_MIN, present_only=True)
        corrs = correlate(cut, site, at)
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
        "scada": [{"t": _iso(e["time"]), "mw": e["details"].get("export_mw"), "status": e["status"]} for e in _rows(df, "scada")],
        "box": [{"t": _iso(e["time"]), "mw": e["details"].get("export_mw"), "status": e["status"],
                 "counter": e["details"].get("counter")} for e in _rows(df, "kineis")],
        "time": [{"t": _iso(e["time"]), "us": e["details"].get("gps_minus_galileo_us"), "status": e["status"],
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
    signed, claimed, positions = [], [], []
    cargo = {_iso(e["time"]): e for e in _rows(df, "cargo")}
    for e in _rows(df, "kineis"):
        d, t = e["details"], _iso(e["time"])
        if d.get("verified") is True:
            c = cargo.get(t) or {}
            cd = c.get("details") or {}
            signed.append({"t": t, "temp": d.get("temperature"), "status": c.get("status", "unknown"),
                           "door": cd.get("door"), "osnma": d.get("osnma"), "kineis": e["status"]})
            if cd.get("reported_position"):
                positions.append({"t": t, **cd["reported_position"], "trusted": cd.get("position_check") == "ok",
                                  "trusted_pos": cd.get("trusted_position")})
        else:
            kind = "replay" if "replay" in (d.get("reason_en") or "").lower() else "hmac"
            claimed.append({"t": t, "temp": d.get("temperature"), "kind": kind})
    return {"signed": signed, "claimed": claimed, "positions": positions}


def _texts_cargo(T, meta, df, steps, lang) -> dict:
    s = _series_cargo(df)
    trend = next((e for e in _rows(df, "cargo") if (e["details"] or {}).get("trend_c_per_h")), None)
    jump = max((e["details"].get("speed_kn") or 0 for e in _rows(df, "cargo")
                if e["details"].get("position_check") == "untrusted"), default=0)
    peak = max((x["temp"] for x in s["signed"] if x["temp"] is not None and x["t"] >= meta["power_off"]), default=None)
    door_min = round((pd.Timestamp(meta["door"][1]) - pd.Timestamp(meta["door"][0])).total_seconds() / 60)
    out = {}
    for st in steps:
        at, sid = st["at"], st["id"]
        temps = [x["temp"] for x in s["signed"] if x["t"] <= at]
        claimed = [x for x in s["claimed"] if x["t"] <= at]
        kw = {"t": _hm(at), "temp": _num(temps[-1] if temps else -18, lang),
              "door": _hm(meta["door"][0]), "door_min": door_min, "off": _hm(meta["power_off"]),
              "fake": _hm(s["claimed"][0]["t"]) if s["claimed"] else "–", "spoof": _hm(meta["spoof"][0]),
              "hmac": sum(1 for x in claimed if x["kind"] == "hmac"), "replay": sum(1 for x in claimed if x["kind"] == "replay"),
              "rate": _num(trend["details"]["trend_c_per_h"], lang) if trend else "–", "trend": _hm(_iso(trend["time"])) if trend else "–",
              "kn": f"{jump:.0f}", "call": _hm(meta["call_at"]), "on": _hm(meta["power_on"]),
              "peak": _num(peak, lang) if peak is not None else "–", "arr": _num(meta["without"][-1]["temperature"], lang, 0),
              "arrival": _hm(meta["arrival"])}
        out[sid] = {"headline": _fmt(T[f"cargo_{sid}_h"], **kw), "beats": _fmt(T[f"cargo_{sid}_b"], **kw),
                    "without": T.get(f"cargo_{sid}_w"), "note": None}
    return out


def story_dirs(repo: Path) -> dict[str, Path]:
    return {c: repo / "data" / d for c, d in CASES.items()}


def now_of(directory: Path) -> datetime | None:
    res = load_events(directory)
    return None if res.events.empty else res.events["time"].max().to_pydatetime()
