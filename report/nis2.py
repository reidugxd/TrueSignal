"""TrueSignal: ciorna raportului de incident NIS2 (si CER, unde se aplica), din fisa verdictului.

Ciorna NU e formularul oficial DNSC/PNRISC (nu l-am putut citi, vezi README): e structurata dupa continutul cerut de
Directiva (UE) 2022/2555 art. 23 alin. (4) si OUG 155/2024 art. 15 alin. (7), iar pentru CER dupa Directiva (UE)
2022/2557 art. 15. Campurile pe care doar operatorul le stie raman „de completat”. TrueSignal nu raporteaza singur.

  build_report(sheet, events, stage, lang, correlations=None, plans=None) -> dict
  to_markdown(report) -> str
  from_dashboard(mode, site, stage, lang) -> dict     (fisa, evenimentele si corelarea, cu codul din dashboard/)

CLI (din dashboard/.venv, care are pandas):
  dashboard/.venv/bin/python report/nis2.py --mode drill --site constanta-terminal --stage early_warning --lang en
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "dashboard"))  # doar citire: verdict.py, i18n.py, server.py

from i18n import TZ_NAME, both_times, event_reason  # noqa: E402
from verdict import DELAYED_SOURCES, EVIDENCE_KEYS, STALE_DEFAULT_MIN  # noqa: E402

STAGES = ["early_warning", "notification", "final"]
LANGS = ["en", "ro"]
LOOKBACK_H = 24  # fereastra incidentului inainte de ora evaluarii; sursele intarziate (maritime) au limita lor
MAX_EVIDENCE_PER_SOURCE = 6
DEGRADED = ("alert", "warning")

# Chei de dovada in plus fata de EVIDENCE_KEYS din fisa (sumele de control si cheia fixata, la Copernicus).
EXTRA_KEYS = {
    "copernicus": ["blake3", "cert_cn", "cert_key_sha256", "cert_key_pinned", "file"],
    "galileo": ["svid", "authenticated", "total", "tesla_keys_ok", "tags_ok", "nmas", "cpks"],
    "cams": ["ghi_clear_sky", "ratio"],
}

# Sectorul propus pe loc (NIS2 anexa I, citita pe textul oficial); operatorul confirma.
SECTOR = {
    "constanta-terminal": {
        "en": "Transport, water transport (NIS2 Annex I, point 2(c)): port facility or entity operating works and "
              "equipment within a port",
        "ro": "Transport, transport pe apă (NIS2 anexa I, pct. 2 lit. c): instalație portuară sau entitate care "
              "operează lucrări și echipamente în port",
    },
    "dobrogea-wind": {
        "en": "Energy, electricity (NIS2 Annex I, point 1(a)): electricity producer",
        "ro": "Energie, energie electrică (NIS2 anexa I, pct. 1 lit. a): producător de energie electrică",
    },
}

T = {
    "en": {
        "banner": "DRAFT: to be verified by the operator before submission",
        "to_fill": "TO BE COMPLETED BY THE OPERATOR",
        "proposal": "TrueSignal proposal, to be confirmed by the operator",
        "sim_banner": "CONTAINS SIMULATED DATA ({srcs}). Exercise or demo material: do not submit as a real incident.",
        "title": "Incident report draft: {stage}",
        "stage_early_warning": "early warning (24 h)",
        "stage_notification": "incident notification (72 h)",
        "stage_final": "final report (1 month)",
        "s_meta": "Report", "s_entity": "Entity and site", "s_incident": "Incident summary",
        "s_malicious": "Unlawful or malicious acts", "s_cross": "Cross-border impact",
        "s_assessment": "Initial assessment: severity and impact", "s_indicators": "Technical indicators",
        "s_description": "Detailed description and timeline", "s_cause": "Type of threat or root cause",
        "s_measures": "Measures taken (response plan)", "s_cer": "CER Directive: critical entity notification",
        "s_limits": "What TrueSignal does not see", "s_evidence": "Attached evidence (from TrueSignal events)",
        "f_stage": "Stage", "f_basis": "Legal basis", "f_recipient": "Recipient", "f_deadline": "Deadline",
        "f_deadline_hint": "Indicative deadline", "f_origin": "Data origin", "f_generated": "Draft generated at",
        "f_legal_name": "Legal name of the entity", "f_registration": "DNSC registration / identifier",
        "f_contact": "Contact person for this incident (name, role, phone, e-mail)",
        "f_sector": "Sector and type of entity", "f_site": "Affected site", "f_coords": "Site coordinates",
        "f_detected": "Detected by TrueSignal (first degradation)", "f_first_alert": "First alert",
        "f_aware": "Time the entity became aware of the significant incident",
        "f_significant": "Is the incident significant? (art. 23(3) NIS2 / art. 15(6) OUG 155/2024)",
        "f_verdict": "Site verdict at evaluation", "f_evaluated": "Evaluated at", "f_ongoing": "Ongoing",
        "f_sources": "Affected sources", "f_correlation": "Correlation between sources",
        "f_suspicion": "Suspected unlawful or malicious acts", "f_why": "Reason",
        "f_cross": "Could it have a cross-border impact?", "f_cross_hint": "Context for the operator",
        "f_severity": "Severity and impact on services (operator assessment)",
        "f_tech_severity": "Technical severity seen by TrueSignal", "f_duration": "Duration of the degradation so far",
        "f_iocs": "Indicators (of the anomaly, not network IoCs)",
        "f_timeline": "Timeline (status changes at the site)", "f_description": "Description of the incident",
        "f_cause": "Likely threat type or root cause", "f_planned": "Planned steps from the response plan",
        "f_applied": "Applied and ongoing mitigation measures, with times",
        "f_cer_applies": "Does CER apply?", "f_cer_authority": "CER competent authority",
        "f_cer_deadline": "CER deadlines", "f_cer_content": "Content required (art. 15(2) CER)",
        "f_cer_params": "Significance parameters (art. 15(1) CER)", "f_progress": "Progress report",
        "yes": "yes", "no": "no",
        "susp_yes": "yes (suspected)", "susp_no": "no", "susp_und": "undetermined",
        "why_corr": "{n} independent sources degraded together at the site ({srcs}), confidence {conf}.",
        "why_crypto": "A cryptographic check failed ({srcs}). In normal operation this does not happen: possible "
                      "benign causes (wrong key or configuration, corrupted download, receiver fault) must be ruled "
                      "out by the operator.",
        "why_und": "Only plausibility or availability checks are degraded ({srcs}); they also have natural causes "
                   "(weather, outages, vessels with AIS off).",
        "why_none": "No source degraded in the window.",
        "basis_early_warning": "Directive (EU) 2022/2555 art. 23(4)(a); OUG 155/2024 art. 15(7)(a)",
        "basis_notification": "Directive (EU) 2022/2555 art. 23(4)(b); OUG 155/2024 art. 15(7)(b)",
        "basis_final": "Directive (EU) 2022/2555 art. 23(4)(d) (and (e) if ongoing); OUG 155/2024 art. 15(7)(d)-(e)",
        "recipient": "DNSC, national CSIRT and competent authority (OUG 155/2024 art. 24), via the PNRISC platform "
                     "(art. 15(2))",
        "deadline_early_warning": "within 24 h of becoming aware of the significant incident",
        "deadline_notification": "within 72 h of becoming aware of the significant incident",
        "deadline_final": "at most one month after the 72 h incident notification",
        "deadline_if": "{t} if the entity became aware at the first TrueSignal alert ({aware}); "
                       "also 6 h from any information showing a cross-border impact (OUG 155/2024 art. 15(3))",
        "deadline_final_hint": "one month after the date the incident notification was submitted (operator)",
        "origin_real": "real events ({dir})", "origin_mixed": "events from {dir}; simulated sources: {srcs}",
        "hint_aware": "The operator decides when it became aware; TrueSignal gives the detection time above.",
        "hint_significant": "Significant if it caused or can cause severe operational disruption or financial loss, "
                            "or considerable damage to others. TrueSignal cannot judge this.",
        "hint_cross": "TrueSignal does not assess this.",
        "cross_site": {
            "constanta-terminal": "GNSS interference over the sea also affects vessels and users of other Member "
                                  "States; the port serves international traffic.",
            "dobrogea-wind": "The power system is interconnected with neighbouring states: check whether services "
                             "to them depend on the affected data (for example GNSS time).",
        },
        "hint_severity": "Services affected, users affected, duration and operational impact.",
        "hint_applied": "Which planned steps were applied, by whom and at what time; what is still ongoing.",
        "hint_cause": "Confirm or correct after the investigation.",
        "no_corr": "no correlation between sources in the {w} min window",
        "corr_item": "{title}: confidence {conf}, sources {srcs}, {first} .. {last}",
        "src_item": "{src}: {status} now; degraded {first} .. {last} ({n} events){sim}",
        "simulated": ", SIMULATED", "delayed": " (delayed source: time is the satellite pass)",
        "tech_sev": "verdict `{v}`; {na} sources in alert, {nw} in warning",
        "ongoing_yes": "yes: the site is not `ok` at evaluation", "ongoing_no": "no: the site is `ok` at evaluation",
        "progress_yes": "The incident is ongoing: send a progress report now and the final report within one month "
                        "of handling it (art. 23(4)(e) NIS2; art. 15(7)(e) OUG 155/2024).",
        "progress_no": "Not needed (the site is `ok` at evaluation).",
        "cause": {
            "gnss_interference": "GNSS interference (jamming or spoofing) in the site area",
            "field_compromise": "Compromise of the field device or its data (tampering, replay, covered sensor)",
            "galileo": "Spoofing of Galileo navigation data, or a receiver fault",
            "copernicus": "Modification of a Copernicus product after publication (supply-chain integrity)",
            "kineis": "Tampered or replayed satellite IoT messages from the field device",
            "cams": "Field sensor covered, moved or fed false data",
            "egnos": "Loss of EGNOS integrity for GPS in the area",
            "maritime": "Vessels without AIS in the port area (AIS off, spoofing, or small or military vessels)",
        },
        "description": "TrueSignal reported verdict `{v}` at {site} from {det}. Affected sources: {srcs}. {corr}",
        "plan_hint": "Planned, not confirmed as applied.",
        "cer_applies": "Only if the operator has been identified as a critical entity under Law 294/2024 "
                       "(transposing Directive (EU) 2022/2557). Such an entity is also an NIS2 essential entity "
                       "(OUG 155/2024 art. 5(1)(c)).",
        "cer_authority": "Romanian competent authority under Law 294/2024: not verified by TrueSignal.",
        "cer_deadline": "initial notification within 24 h of becoming aware, unless operationally unable; detailed "
                        "report within one month, where relevant (art. 15(1) CER)",
        "cer_content": "nature, cause and possible consequences of the incident, and information to determine any "
                       "cross-border impact (art. 15(2) CER). Use the sections above.",
        "cer_params": "number and proportion of users affected; duration of the disruption; geographical area "
                      "affected, including whether it is isolated.",
        "ev_more": "... {n} more degraded events for this source in the window",
        "none": "none", "na": "n/a",
        "footer": "Generated by TrueSignal from the verdict sheet. It is a draft, not the official DNSC/PNRISC "
                  "form; the operator decides whether the incident is significant and submits the report.",
    },
    "ro": {
        "banner": "DRAFT: de verificat de operator înainte de trimitere",
        "to_fill": "DE COMPLETAT DE OPERATOR",
        "proposal": "propunere TrueSignal, de confirmat de operator",
        "sim_banner": "CONȚINE DATE SIMULATE ({srcs}). Material de exercițiu sau demo: nu se trimite ca incident real.",
        "title": "Ciornă de raport de incident: {stage}",
        "stage_early_warning": "avertizare timpurie (24 h)",
        "stage_notification": "notificarea incidentului (72 h)",
        "stage_final": "raport final (1 lună)",
        "s_meta": "Raport", "s_entity": "Entitatea și locul", "s_incident": "Rezumatul incidentului",
        "s_malicious": "Acțiuni ilicite sau rău-intenționate", "s_cross": "Impact transfrontalier",
        "s_assessment": "Evaluarea inițială: gravitate și impact", "s_indicators": "Indicatori tehnici",
        "s_description": "Descriere detaliată și cronologie", "s_cause": "Tipul amenințării sau cauza",
        "s_measures": "Măsuri luate (planul de răspuns)", "s_cer": "Directiva CER: notificarea entității critice",
        "s_limits": "Ce nu vede TrueSignal", "s_evidence": "Dovezi atașate (din evenimentele TrueSignal)",
        "f_stage": "Etapa", "f_basis": "Temei legal", "f_recipient": "Destinatar", "f_deadline": "Termen",
        "f_deadline_hint": "Termen orientativ", "f_origin": "Originea datelor", "f_generated": "Ciornă generată la",
        "f_legal_name": "Denumirea entității", "f_registration": "Înregistrarea la DNSC / identificator",
        "f_contact": "Persoana de contact pentru incident (nume, rol, telefon, e-mail)",
        "f_sector": "Sectorul și tipul entității", "f_site": "Locul afectat", "f_coords": "Coordonatele locului",
        "f_detected": "Detectat de TrueSignal (prima degradare)", "f_first_alert": "Prima alertă",
        "f_aware": "Ora la care entitatea a luat cunoștință de incidentul semnificativ",
        "f_significant": "Este incidentul semnificativ? (art. 23 alin. 3 NIS2 / art. 15 alin. 6 OUG 155/2024)",
        "f_verdict": "Verdictul locului la evaluare", "f_evaluated": "Evaluat la", "f_ongoing": "În desfășurare",
        "f_sources": "Surse afectate", "f_correlation": "Corelarea între surse",
        "f_suspicion": "Suspiciune de acțiuni ilicite sau rău-intenționate", "f_why": "Motivul",
        "f_cross": "Poate avea impact transfrontalier?", "f_cross_hint": "Context pentru operator",
        "f_severity": "Gravitatea și impactul asupra serviciilor (evaluarea operatorului)",
        "f_tech_severity": "Gravitatea tehnică văzută de TrueSignal", "f_duration": "Durata degradării până acum",
        "f_iocs": "Indicatori (ai anomaliei, nu IoC de rețea)",
        "f_timeline": "Cronologie (schimbările de stare la loc)", "f_description": "Descrierea incidentului",
        "f_cause": "Tipul probabil al amenințării sau cauza", "f_planned": "Pașii prevăzuți în planul de răspuns",
        "f_applied": "Măsuri de atenuare aplicate și în curs, cu ora",
        "f_cer_applies": "Se aplică CER?", "f_cer_authority": "Autoritatea competentă CER",
        "f_cer_deadline": "Termene CER", "f_cer_content": "Conținutul cerut (art. 15 alin. 2 CER)",
        "f_cer_params": "Parametrii de semnificație (art. 15 alin. 1 CER)", "f_progress": "Raport de progres",
        "yes": "da", "no": "nu",
        "susp_yes": "da (suspiciune)", "susp_no": "nu", "susp_und": "nedeterminat",
        "why_corr": "{n} surse independente s-au degradat împreună la loc ({srcs}), încredere {conf}.",
        "why_crypto": "O verificare criptografică a eșuat ({srcs}). În funcționare normală nu se întâmplă: cauzele "
                      "nevinovate (cheie sau configurare greșită, descărcare coruptă, defect de receptor) trebuie "
                      "excluse de operator.",
        "why_und": "Sunt degradate doar verificări de plauzibilitate sau de disponibilitate ({srcs}); ele au și "
                   "cauze naturale (vreme, întreruperi, nave cu AIS oprit).",
        "why_none": "Nicio sursă degradată în fereastră.",
        "basis_early_warning": "Directiva (UE) 2022/2555 art. 23 alin. (4) lit. a; OUG 155/2024 art. 15 alin. (7) lit. a",
        "basis_notification": "Directiva (UE) 2022/2555 art. 23 alin. (4) lit. b; OUG 155/2024 art. 15 alin. (7) lit. b",
        "basis_final": "Directiva (UE) 2022/2555 art. 23 alin. (4) lit. d (și e, dacă e în desfășurare); "
                       "OUG 155/2024 art. 15 alin. (7) lit. d-e",
        "recipient": "DNSC, CSIRT național și autoritate competentă (OUG 155/2024 art. 24), prin platforma PNRISC "
                     "(art. 15 alin. 2)",
        "deadline_early_warning": "în cel mult 24 h de la luarea la cunoștință a incidentului semnificativ",
        "deadline_notification": "în cel mult 72 h de la luarea la cunoștință a incidentului semnificativ",
        "deadline_final": "în cel mult o lună de la notificarea de 72 h",
        "deadline_if": "{t} dacă entitatea a luat cunoștință la prima alertă TrueSignal ({aware}); "
                       "plus 6 h de la orice informație care arată impact transfrontalier (OUG 155/2024 art. 15 alin. 3)",
        "deadline_final_hint": "o lună de la data trimiterii notificării incidentului (operator)",
        "origin_real": "evenimente reale ({dir})", "origin_mixed": "evenimente din {dir}; surse simulate: {srcs}",
        "hint_aware": "Operatorul decide când a luat cunoștință; TrueSignal dă mai sus ora detectării.",
        "hint_significant": "Semnificativ dacă a cauzat sau poate cauza perturbări operaționale grave ori pierderi "
                            "financiare, sau prejudicii considerabile altora. TrueSignal nu poate judeca asta.",
        "hint_cross": "TrueSignal nu evaluează asta.",
        "cross_site": {
            "constanta-terminal": "Interferența GNSS pe mare afectează și nave și utilizatori din alte state membre; "
                                  "portul deservește trafic internațional.",
            "dobrogea-wind": "Sistemul energetic e interconectat cu statele vecine: de verificat dacă serviciile "
                             "către ele depind de datele afectate (de exemplu timpul GNSS).",
        },
        "hint_severity": "Serviciile afectate, utilizatorii afectați, durata și impactul operațional.",
        "hint_applied": "Ce pași prevăzuți s-au aplicat, de cine și la ce oră; ce e încă în curs.",
        "hint_cause": "De confirmat sau corectat după investigație.",
        "no_corr": "nicio corelare între surse în fereastra de {w} min",
        "corr_item": "{title}: încredere {conf}, surse {srcs}, {first} .. {last}",
        "src_item": "{src}: acum {status}; degradată {first} .. {last} ({n} evenimente){sim}",
        "simulated": ", SIMULAT", "delayed": " (sursă întârziată: ora e trecerea satelitului)",
        "tech_sev": "verdict `{v}`; {na} surse în alertă, {nw} în avertizare",
        "ongoing_yes": "da: locul nu e `ok` la evaluare", "ongoing_no": "nu: locul e `ok` la evaluare",
        "progress_yes": "Incidentul e în desfășurare: se trimite acum un raport de progres, iar raportul final în "
                        "cel mult o lună de la gestionarea lui (art. 23 alin. 4 lit. e NIS2; art. 15 alin. 7 lit. e "
                        "OUG 155/2024).",
        "progress_no": "Nu e cazul (locul e `ok` la evaluare).",
        "cause": {
            "gnss_interference": "Interferență GNSS (bruiaj sau falsificare) în zona locului",
            "field_compromise": "Compromiterea dispozitivului de teren sau a datelor lui (modificare, repetare, "
                                "senzor acoperit)",
            "galileo": "Falsificarea datelor de navigație Galileo sau un defect al receptorului",
            "copernicus": "Modificarea unui produs Copernicus după publicare (integritatea lanțului de aprovizionare)",
            "kineis": "Mesaje IoT prin satelit modificate sau repetate, de la dispozitivul de teren",
            "cams": "Senzor de teren acoperit, mutat sau alimentat cu date false",
            "egnos": "Pierderea integrității EGNOS pentru GPS în zonă",
            "maritime": "Nave fără AIS în zona portului (AIS oprit, falsificare, ori nave mici sau militare)",
        },
        "description": "TrueSignal a dat verdictul `{v}` la {site} de la {det}. Surse afectate: {srcs}. {corr}",
        "plan_hint": "Prevăzut, neconfirmat ca aplicat.",
        "cer_applies": "Doar dacă operatorul a fost identificat ca entitate critică după Legea 294/2024 "
                       "(transpunerea Directivei (UE) 2022/2557). O astfel de entitate e și entitate esențială NIS2 "
                       "(OUG 155/2024 art. 5 alin. 1 lit. c).",
        "cer_authority": "Autoritatea competentă română după Legea 294/2024: neverificată de TrueSignal.",
        "cer_deadline": "notificare inițială în cel mult 24 h de la luarea la cunoștință, dacă nu e imposibil "
                        "operațional; raport detaliat în cel mult o lună, dacă e cazul (art. 15 alin. 1 CER)",
        "cer_content": "natura, cauza și consecințele posibile ale incidentului, plus informațiile pentru impactul "
                       "transfrontalier (art. 15 alin. 2 CER). Se folosesc secțiunile de mai sus.",
        "cer_params": "numărul și proporția utilizatorilor afectați; durata perturbării; zona geografică afectată, "
                      "inclusiv dacă e izolată.",
        "ev_more": "... încă {n} evenimente degradate ale acestei surse în fereastră",
        "none": "niciuna", "na": "n/a",
        "footer": "Generat de TrueSignal din fișa verdictului. E o ciornă, nu formularul oficial DNSC/PNRISC; "
                  "operatorul decide dacă incidentul e semnificativ și trimite raportul.",
    },
}

CRYPTO = {"galileo", "copernicus", "kineis"}  # alerta lor = o verificare criptografica esuata
SECTIONS = {  # ce sectiuni intra in fiecare etapa
    "early_warning": ["meta", "entity", "incident", "malicious", "cross", "measures", "cer", "limits"],
    "notification": ["meta", "entity", "incident", "malicious", "cross", "assessment", "indicators", "measures",
                     "cer", "limits"],
    "final": ["meta", "entity", "incident", "malicious", "cross", "assessment", "indicators", "description",
              "cause", "measures", "cer", "limits"],
}


# ---------------------------------------------------------------- utilitare

def _ts(x) -> datetime | None:
    if x is None or (isinstance(x, float) and x != x):
        return None
    if isinstance(x, datetime):  # include pandas.Timestamp
        return (x if x.tzinfo else x.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    if isinstance(x, str) and x:
        try:
            return _ts(datetime.fromisoformat(x.replace("Z", "+00:00")))
        except ValueError:
            return None
    return None


def _iso(t) -> str | None:
    t = _ts(t)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def _hum(t, lang: str) -> str | None:
    """Ora pentru oameni, in textul raportului: ora Romaniei si UTC („23:55:00 ora României (21:55:00 UTC)”).
    Campurile-masina (detected_at, evidence[].time) raman ISO 8601 UTC."""
    return both_times(_ts(t), lang) or None


def _plain(x):
    """Valori JSON simple (fara numpy/pandas)."""
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, datetime):
        return _iso(x)
    if hasattr(x, "item") and not isinstance(x, (str, bytes)):
        return x.item()
    return x


def _site_of(ev: dict) -> str | None:
    s = ev.get("site")
    return s if isinstance(s, str) else None


def _field(fid: str, label: str, value, by: str = "data", hint: str | None = None) -> dict:
    """by: data (din TrueSignal), proposal (propus, de confirmat), operator (de completat)."""
    f = {"id": fid, "label": label, "value": value, "by": by}
    if hint:
        f["hint"] = hint
    return f


def _evidence(src: str, d: dict) -> dict:
    keys = EVIDENCE_KEYS.get(src, []) + EXTRA_KEYS.get(src, [])
    out = {k: d[k] for k in keys if k in d}
    if src == "egnos" and isinstance(d.get("geos"), list):  # lista completa e mare; pastram ce conteaza
        out["geos"] = [{"geo_prn": g.get("geo_prn"), "mt0": (g.get("mt_counts") or {}).get("0", 0),
                        "dont_use": g.get("dont_use", []), "crc_fail": g.get("crc_fail")}
                       for g in d["geos"] if isinstance(g, dict)]
    return _plain(out)


def _plan_steps(text: str) -> tuple[str, list[str]]:
    title = next((ln[3:].strip() for ln in text.splitlines() if ln.startswith("## ")), "")
    steps = [re.sub(r"\s+", " ", m.group(1)).strip() for m in re.finditer(r"^\d+\.\s+(.*)$", text, re.M)]
    return title, steps


# ---------------------------------------------------------------- analiza evenimentelor

def _affected(events: list[dict], site: str, now: datetime, lookback_h: float) -> dict[str, dict]:
    """Sursele cu evenimente alert/warning in fereastra, la loc sau globale (ca verdictul)."""
    start = now - timedelta(hours=lookback_h)
    by_src: dict[str, list[dict]] = {}
    for ev in events:
        if _site_of(ev) not in (site, None):
            continue
        t = _ts(ev.get("time"))
        if t is None or t > now:
            continue
        by_src.setdefault(ev["source"], []).append({**ev, "_t": t})
    out = {}
    for src, evs in by_src.items():
        evs.sort(key=lambda e: e["_t"])
        if src in DELAYED_SOURCES:  # trecerea Sentinel-1 vine cu zile de intarziere: conteaza ultima, daca e recenta
            last = evs[-1]
            limit = STALE_DEFAULT_MIN.get(src, 0)
            deg = [last] if last["status"] in DEGRADED and (now - last["_t"]) <= timedelta(minutes=limit) else []
        else:
            deg = [e for e in evs if e["_t"] >= start and e["status"] in DEGRADED]
        if deg:
            out[src] = {"events": deg, "first": deg[0]["_t"], "last": deg[-1]["_t"],
                        "delayed": src in DELAYED_SOURCES,
                        "alert": any(e["status"] == "alert" for e in deg),
                        "simulated": any(bool((e.get("details") or {}).get("simulated")) or bool(e.get("simulated"))
                                         for e in deg)}
    return out


def _timeline(events: list[dict], site: str, now: datetime, start: datetime, lang: str, limit: int = 40) -> list[str]:
    """Schimbarile de stare pe fiecare sir (sursa x loc/global) in fereastra."""
    last: dict[tuple, str] = {}
    lines = []
    for ev in sorted((e for e in events if _site_of(e) in (site, None)), key=lambda e: _ts(e.get("time")) or now):
        t = _ts(ev.get("time"))
        if t is None or t > now:
            continue
        key = (ev["source"], _site_of(ev) or "global")
        prev = last.get(key)
        last[key] = ev["status"]
        if t < start or prev == ev["status"]:
            continue
        scope = "site" if _site_of(ev) else "global"
        lines.append(f"{_hum(t, lang)} {ev['source']} ({scope}): {prev or '-'} -> {ev['status']}: "
                     f"{event_reason(ev.get('reason'), ev.get('details'), lang)}")
    return lines[-limit:]


def _indicators(src: str, evs: list[dict], lang: str = "en") -> list[str]:
    ds = [e.get("details") or {} for e in evs]
    out = []
    if src == "galileo":
        sats = sorted({s for d in ds for s in (d.get("sats_failed") or [])} |
                      {d["svid"] for d in ds if d.get("svid")}, key=str)
        if sats:
            out.append("OSNMA failed satellites: " + ", ".join(f"E{s:02d}" if isinstance(s, int) else str(s)
                                                              for s in sats))
        tf = max((d.get("tags_failed") or 0 for d in ds), default=0)
        kf = max((d.get("tesla_keys_failed") or 0 for d in ds), default=0)
        if tf or kf:
            out.append(f"OSNMA tags failed (max per subframe): {tf}; TESLA keys failed: {kf}")
        pk = {d.get("pkid") for d in ds if d.get("pkid") is not None}
        if pk:
            out.append("OSNMA public key id (PKID): " + ", ".join(map(str, sorted(pk))))
    elif src == "copernicus":
        for e, d in zip(evs, ds):
            if d.get("product"):
                bad = [k for k, v in (d.get("checks") or {}).items() if v is False]
                out.append(f"product {d['product']}; files changed: {', '.join(d.get('files_changed') or []) or '-'}"
                           f"; failed checks: {', '.join(bad) or '-'}"
                           + (f"; archive BLAKE3 {d['blake3']}" if d.get("blake3") else "")
                           + (f": {event_reason(e.get('reason'), d, lang)}" if not d.get("checks") else ""))
    elif src == "kineis":
        for e, d in zip(evs, ds):
            if d.get("verified") is False or e["status"] == "alert":
                out.append(f"{_hum(e['_t'], lang)} counter {d.get('counter')}"
                           + (f", raw {d['raw']}" if d.get("raw") else "")
                           + f": {event_reason(e.get('reason'), d, lang)}")
    elif src == "egnos":
        geos = {}
        for d in ds:
            for prn, st in (d.get("geo_status") or {}).items():
                if st in DEGRADED:
                    geos.setdefault(prn, set())
            for g in d.get("geos") or []:
                if isinstance(g, dict) and (g.get("dont_use") or (g.get("mt_counts") or {}).get("0")):
                    geos.setdefault(str(g.get("geo_prn")), set()).update(g.get("dont_use") or [])
        for prn, sats in sorted(geos.items()):
            out.append(f"EGNOS GEO PRN {prn}" + (f": Do Not Use on {', '.join(sorted(sats))}" if sats else
                                                 ": MT0 / degraded"))
    elif src == "maritime":
        for d in ds:
            pos = "; ".join(f"{p.get('lat')},{p.get('lon')}" for p in d.get("without_ais_positions") or []
                            if isinstance(p, dict))
            out.append(f"Sentinel-1 pass {_hum(d.get('pass_time'), lang) or d.get('pass_time')}: {d.get('without_ais')} of {d.get('detections')} "
                       f"vessels without AIS" + (f" at {pos}" if pos else ""))
    elif src == "cams":
        for e, d in zip(evs, ds):
            ref = d.get("ghi_clear_wm2", d.get("ghi_clear_sky"))
            out.append(f"{_hum(e['_t'], lang)} light {d.get('light')}/255 vs clear-sky {ref} W/m²"
                       + (f", sun elevation {d['sun_elevation_deg']}°" if "sun_elevation_deg" in d else ""))
    seen, uniq = set(), []
    for x in out:  # fara duplicate, ordinea pastrata
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq[:12] or [event_reason(evs[-1].get("reason"), evs[-1].get("details"), lang)]


def _corr_since(c: dict):
    """De cand sunt degradate sursele corelarii (`first` din correlate() e taiat la inceputul ferestrei)."""
    ts = [_ts(x.get("since") or x.get("time")) for x in c.get("sources", []) if not x.get("delayed")]
    ts = [x for x in ts if x]
    return min(ts) if ts else c.get("first")


# ---------------------------------------------------------------- raportul

def build_report(sheet: dict, events: list[dict], stage: str = "early_warning", lang: str = "en",
                 correlations: list[dict] | None = None, plans: dict[str, str] | None = None,
                 lookback_h: float = LOOKBACK_H) -> dict:
    """Ciorna raportului pentru un loc. `sheet` = verdict_sheet() din dashboard/verdict.py; `events` = evenimentele
    (dict-uri ca in events.load_events: time, source, site, status, reason, details, file, line); `correlations` =
    rezultatul correlate() pentru acelasi loc (optional); `plans` = load_plans_for(lang) (optional, altfel se
    folosesc planurile din fisa)."""
    if stage not in STAGES:
        raise ValueError(f"stage must be one of {STAGES}")
    lang = lang if lang in LANGS else "en"
    t = T[lang]
    site = sheet["site"]
    now = _ts(sheet.get("evaluated_at")) or datetime.now(timezone.utc)
    start = now - timedelta(hours=lookback_h)
    aff = _affected(events, site, now, lookback_h)
    timed = [a["first"] for a in aff.values() if not a["delayed"]] or [a["first"] for a in aff.values()]
    detected = min(timed) if timed else None
    alerts = [a["first"] for a in aff.values() if a["alert"] and not a["delayed"]]
    first_alert = min(alerts) if alerts else None
    status_now = {x["source"]: x["status"] for x in sheet.get("sources", [])}
    corrs = correlations or []
    sim_srcs = sorted(set(sheet.get("simulated_sources") or []) | {s for s, a in aff.items() if a["simulated"]})
    ongoing = sheet.get("verdict") != "ok"
    to_fill = lambda fid, label, hint=None: _field(fid, label, None, "operator", hint)  # noqa: E731

    def srcs_txt(names):
        return ", ".join(names) or t["none"]

    # --- suspiciunea de act rau-intentionat
    gnss = [c for c in corrs if c.get("type") == "gnss_interference"]
    crypto = sorted(s for s, a in aff.items() if s in CRYPTO and a["alert"])
    if gnss:
        c = max(gnss, key=lambda c: len(c["sources"]))
        susp, why = "yes", t["why_corr"].format(n=len(c["sources"]), srcs=srcs_txt([x["source"] for x in c["sources"]]),
                                                conf=c.get("confidence"))
        if crypto:
            why += " " + t["why_crypto"].format(srcs=srcs_txt(crypto))
    elif crypto:
        susp, why = "yes", t["why_crypto"].format(srcs=srcs_txt(crypto))
    elif aff:
        susp, why = "undetermined", t["why_und"].format(srcs=srcs_txt(sorted(aff)))
    else:
        susp, why = "no", t["why_none"]
    susp_label = {"yes": t["susp_yes"], "no": t["susp_no"], "undetermined": t["susp_und"]}[susp]

    # --- texte reutilizate
    src_lines = [t["src_item"].format(src=s, status=status_now.get(s, "?"), first=_hum(a["first"], lang),
                                      last=_hum(a["last"], lang), n=len(a["events"]),
                                      sim=t["simulated"] if a["simulated"] else "")
                 + (t["delayed"] if a["delayed"] else "")
                 for s, a in sorted(aff.items(), key=lambda kv: kv[1]["first"])]
    corr_lines = [t["corr_item"].format(title=(c.get("title") or {}).get(lang, c.get("type")),
                                        conf=c.get("confidence"), srcs=srcs_txt([x["source"] for x in c["sources"]]),
                                        first=_hum(_corr_since(c), lang), last=_hum(c.get("last"), lang))
                  for c in corrs]
    window = corrs[0].get("window_min") if corrs else 30
    if correlations is None:
        corr_value = [t["na"]]
    else:
        corr_value = corr_lines or [t["no_corr"].format(w=window)]

    # --- planurile de raspuns: din fisa, plus planul corelarii
    plan_texts = dict(sheet.get("response_plan") or {})
    for c in corrs:
        k = c.get("plan_key")
        if k and k not in plan_texts and plans and k in plans:
            plan_texts[k] = plans[k]
    planned = []
    for k, text in plan_texts.items():
        title, steps = _plan_steps(text)
        planned.append({"plan_key": k, "title": title, "steps": steps})

    S: dict[str, dict] = {}
    deadline = t[f"deadline_{stage}"]
    if stage == "final":
        dl_hint = t["deadline_final_hint"]
    else:
        hours = 24 if stage == "early_warning" else 72
        dl_hint = t["deadline_if"].format(t=_hum(first_alert + timedelta(hours=hours), lang) if first_alert else t["na"],
                                          aware=_hum(first_alert, lang) or t["na"])
    origin = (t["origin_mixed"].format(dir=sheet.get("events_dir"), srcs=srcs_txt(sim_srcs)) if sim_srcs
              else t["origin_real"].format(dir=sheet.get("events_dir")))
    S["meta"] = [
        _field("stage", t["f_stage"], t[f"stage_{stage}"]),
        _field("legal_basis", t["f_basis"], t[f"basis_{stage}"]),
        _field("recipient", t["f_recipient"], t["recipient"]),
        _field("deadline", t["f_deadline"], deadline),
        _field("deadline_hint", t["f_deadline_hint"], dl_hint, "proposal"),
        _field("data_origin", t["f_origin"], origin),
        _field("generated_at", t["f_generated"], _hum(datetime.now(timezone.utc), lang)),
    ]
    S["entity"] = [
        to_fill("legal_name", t["f_legal_name"]),
        to_fill("registration", t["f_registration"]),
        to_fill("contact", t["f_contact"]),
        _field("sector", t["f_sector"], SECTOR.get(site, {}).get(lang), "proposal"),
        _field("site", t["f_site"], f"{sheet.get('site_name')} ({site})"),
        _field("coordinates", t["f_coords"], f"{sheet.get('site_lat')}, {sheet.get('site_lon')}"),
    ]
    S["incident"] = [
        _field("detected_at", t["f_detected"], _hum(detected, lang) or t["na"]),
        _field("first_alert_at", t["f_first_alert"], _hum(first_alert, lang) or t["na"]),
        to_fill("aware_at", t["f_aware"], t["hint_aware"]),
        to_fill("significant", t["f_significant"], t["hint_significant"]),
        _field("verdict", t["f_verdict"], f"`{sheet.get('verdict')}` ({sheet.get('sources_live')})"),
        _field("evaluated_at", t["f_evaluated"], f"{_hum(sheet.get('evaluated_at'), lang) or t['na']} ({sheet.get('clock')})"),
        _field("ongoing", t["f_ongoing"], t["ongoing_yes"] if ongoing else t["ongoing_no"]),
        _field("affected_sources", t["f_sources"], src_lines or [t["none"]]),
        _field("correlation", t["f_correlation"], corr_value),
    ]
    S["malicious"] = [
        _field("suspected", t["f_suspicion"], susp_label, "proposal"),
        _field("suspected_reason", t["f_why"], why, "proposal"),
    ]
    S["cross"] = [
        to_fill("cross_border", t["f_cross"]),
        _field("cross_border_context", t["f_cross_hint"],
               f"{t['hint_cross']} {t['cross_site'].get(site, '')}".strip(), "proposal"),
    ]
    n_alert = sum(1 for s in status_now.values() if s == "alert")
    n_warn = sum(1 for s in status_now.values() if s == "warning")
    dur = f"{(now - detected).total_seconds() / 60:.0f} min" if detected else t["na"]
    S["assessment"] = [
        to_fill("severity_impact", t["f_severity"], t["hint_severity"]),
        _field("technical_severity", t["f_tech_severity"], t["tech_sev"].format(v=sheet.get("verdict"),
                                                                              na=n_alert, nw=n_warn)),
        _field("duration", t["f_duration"], dur),
    ]
    S["indicators"] = [_field(f"indicators_{s}", f"{t['f_iocs']}: {s}", _indicators(s, a["events"], lang))
                       for s, a in sorted(aff.items())] or [_field("indicators", t["f_iocs"], t["none"])]
    S["description"] = [
        _field("description", t["f_description"], t["description"].format(
            v=sheet.get("verdict"), site=sheet.get("site_name"), det=_hum(detected, lang) or t["na"],
            srcs=srcs_txt(sorted(aff)), corr="; ".join(corr_lines)), "proposal"),
        _field("timeline", t["f_timeline"], _timeline(events, site, now, start, lang) or [t["none"]]),
    ]
    causes = [t["cause"][c["type"]] for c in corrs if c.get("type") in t["cause"]] or \
             [t["cause"][s] for s in sorted(aff) if s in t["cause"]]
    S["cause"] = [_field("root_cause", t["f_cause"], causes or [t["na"]], "proposal", t["hint_cause"])]
    if stage == "final":
        S["cause"].append(_field("progress_report", t["f_progress"], t["progress_yes"] if ongoing else t["progress_no"]))
    S["measures"] = [
        _field("planned", t["f_planned"],
               [f"{p['title']} (`{p['plan_key']}`): " + " / ".join(p["steps"]) for p in planned] or [t["none"]],
               "proposal", t["plan_hint"]),
        to_fill("applied", t["f_applied"], t["hint_applied"]),
    ]
    S["cer"] = [
        _field("cer_applies", t["f_cer_applies"], t["cer_applies"], "operator"),
        _field("cer_authority", t["f_cer_authority"], t["cer_authority"], "operator"),
        _field("cer_deadline", t["f_cer_deadline"], t["cer_deadline"]),
        _field("cer_content", t["f_cer_content"], t["cer_content"]),
        to_fill("cer_significance", t["f_cer_params"], t["cer_params"]),
    ]
    limits = {x["source"]: x.get("known_limits", "") for x in sheet.get("sources", [])}
    S["limits"] = [_field(f"limits_{s}", s, limits.get(s, "")) for s in sorted(aff) if limits.get(s)]

    evidence = []
    for s, a in sorted(aff.items()):
        evs = a["events"]
        pick = evs if len(evs) <= MAX_EVIDENCE_PER_SOURCE else evs[:4] + evs[-2:]
        evidence.append({
            "source": s, "status_now": status_now.get(s), "degraded_events": len(evs), "simulated": a["simulated"],
            "items": [{"time": _iso(e["_t"]), "status": e["status"], "scope": "site" if _site_of(e) else "global",
                       "reason": event_reason(e.get("reason"), e.get("details"), lang),
                       "provenance": f"{sheet.get('events_dir')}/{e.get('file')}:{e.get('line')}",
                       "simulated": bool((e.get("details") or {}).get("simulated")),
                       "evidence": _evidence(s, e.get("details") or {})} for e in pick],
            "omitted": len(evs) - len(pick),
        })

    return _plain({
        "report": "TrueSignal NIS2 incident report draft", "draft": True, "banner": t["banner"],
        "simulated": bool(sim_srcs), "simulated_sources": sim_srcs,
        "simulated_banner": t["sim_banner"].format(srcs=", ".join(sim_srcs)) if sim_srcs else None,
        "stage": stage, "lang": lang, "site": site, "title": t["title"].format(stage=t[f"stage_{stage}"]),
        "verdict": sheet.get("verdict"), "detected_at": detected, "first_alert_at": first_alert,
        "evaluated_at": now, "lookback_h": lookback_h, "display_timezone": TZ_NAME,
        "malicious_suspected": susp,
        "sections": [{"id": k, "title": t[f"s_{k}"], "fields": S[k]} for k in SECTIONS[stage] if S.get(k)],
        "evidence": evidence,
        "to_fill": [f["id"] for k in SECTIONS[stage] for f in S.get(k, []) if f["by"] == "operator"],
        "footer": t["footer"],
    })


def to_markdown(report: dict) -> str:
    t = T[report.get("lang", "en")]
    L = [f"> **{report['banner']}**", ""]
    if report.get("simulated_banner"):
        L += [f"> **{report['simulated_banner']}**", ""]
    L += [f"# {report['title']}: {report['site']}", ""]
    for sec in report["sections"]:
        L += [f"## {sec['title']}", ""]
        for f in sec["fields"]:
            v = f["value"]
            tag = ""
            if f["by"] == "operator":
                tag = f" **[{t['to_fill']}]**"
            elif f["by"] == "proposal":
                tag = f" _({t['proposal']})_"
            if isinstance(v, list):
                L.append(f"- **{f['label']}**{tag}:")
                L += [f"  - {x}" for x in v]
            elif v is None:
                L.append(f"- **{f['label']}**:{tag}")
            else:
                L.append(f"- **{f['label']}**{tag}: {v}")
            if f.get("hint"):
                L.append(f"  - _{f['hint']}_")
        L.append("")
    L += [f"## {t['s_evidence']}", ""]
    if not report["evidence"]:
        L += [f"- {t['none']}", ""]
    for ev in report["evidence"]:
        sim = t["simulated"].lstrip(", ") if ev["simulated"] else ""
        L.append(f"### {ev['source']}: `{ev['status_now']}` ({ev['degraded_events']}) {sim}".rstrip())
        for it in ev["items"]:
            L.append(f"- {_hum(it['time'], report.get('lang', 'en')) or it['time']} `{it['status']}` ({it['scope']}), `{it['provenance']}`"
                     f"{t['simulated'] if it['simulated'] else ''}: {it['reason']}")
            if it["evidence"]:
                L.append(f"  - `{json.dumps(it['evidence'], ensure_ascii=False)[:700]}`")
        if ev["omitted"]:
            L.append(f"- {t['ev_more'].format(n=ev['omitted'])}")
        L.append("")
    L += [f"_{report['footer']}_", "", f"> **{report['banner']}**", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- legatura cu dashboard-ul

def from_dashboard(mode: str, site: str, stage: str, lang: str, window: float | None = None) -> dict:
    """Ciorna pentru un loc, cu aceleasi date si acelasi „acum” ca /api/sheet din dashboard/server.py."""
    import server  # dashboard/server.py: doar functiile load() si MODES, fara sa porneasca serverul
    from i18n import tr
    from plan import load_plans_for
    from verdict import CORRELATION_WINDOW_MIN, correlate, site_verdict, verdict_sheet

    res, now, stale = server.load(mode)
    v = site_verdict(res.events, site, now, stale)
    clock = tr(lang, f"clock_{ {'live': 'wall', 'drill': 'drill', 'mock': 'demo'}[mode] }_sheet")
    plans = load_plans_for(lang)
    sheet = verdict_sheet(v, now, clock, str(server.MODES[mode].relative_to(REPO)), plans, lang=lang)
    corrs = correlate(res.events, site, now, window or CORRELATION_WINDOW_MIN, stale)
    events = res.events.to_dict("records") if not res.events.empty else []
    return build_report(sheet, events, stage, lang, correlations=corrs, plans=plans)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="TrueSignal: NIS2/CER incident report draft from the verdict sheet")
    ap.add_argument("--mode", choices=["live", "drill", "mock"], default="live")
    ap.add_argument("--site", choices=["constanta-terminal", "dobrogea-wind"], default="constanta-terminal")
    ap.add_argument("--stage", choices=STAGES, default="early_warning")
    ap.add_argument("--lang", choices=LANGS, default="en")
    ap.add_argument("--fmt", choices=["md", "json"], default="md")
    ap.add_argument("--window", type=float, default=None, help="correlation window, minutes (default 30)")
    ap.add_argument("--out", help="output file (default: stdout)")
    a = ap.parse_args(argv)
    rep = from_dashboard(a.mode, a.site, a.stage, a.lang, a.window)
    text = json.dumps(rep, ensure_ascii=False, indent=1) if a.fmt == "json" else to_markdown(rep)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
        print(f"written {a.out}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
