"""Verdictul pe loc (contracts/README.md, „Verdictul pe loc”) si fisa verdictului pentru audit.

Pentru fiecare loc si sursa: ultimul eveniment al locului si ultimul eveniment global, separat, fiecare
cu limita lui de vechime. Starea sursei e cea mai grava dintre cele doua; verdictul locului e cea mai
grava dintre surse: alert > warning > unknown > ok.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pandas as pd

from events import SEVERITY, SOURCES, iso_utc, known_by
from i18n import TZ_NAME, both_times, event_reason, local_time, norm_lang, tr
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
        # fara copernicus: produsul Sentinel-2 T35TPJ verificat are `site: constanta-terminal` (o cerinta fara date
        # ar face locul `unknown` mereu). Un eveniment copernicus cu `site: dobrogea-wind` apare in continuare.
        "sources": ["galileo", "kineis", "cams"],
        "note": "Wind farm with the Kineis field kit (light sensor checked against CAMS).",
    },
    # Loc mobil (propus lui reidu): o marfa pe drum (aici graul de pe un vrachier). lat/lon de aici sunt doar punctul de
    # plecare (danele din Constanta); pozitia vine pe fiecare eveniment. Apare doar cand are evenimente (visible_sites).
    "cargo-1": {
        "name": "Wheat cargo (bulk carrier, Constanța → Bosphorus)",
        "lat": 44.155, "lon": 28.640,
        "sources": ["kineis", "cargo"],
        "mobile": True,
        "note": "30,000 t of wheat; signed box on the hatch cover (hatch light sensor, GNSS jamming, OSNMA position).",
    },
}


def visible_sites(df: pd.DataFrame, only_with_events: bool = False) -> list[str]:
    """Locurile de aratat: cele fixe mereu (sau doar cele cu evenimente), cele mobile doar cand au evenimente.
    Un container fara date nu trebuie sa faca verdictul general `unknown`."""
    from events import MOBILE_SITES, SITES  # noqa: PLC0415
    present = set(df["site"].dropna()) if df is not None and not df.empty else set()
    return [s for s in SITES if s in present or (not only_with_events and s not in MOBILE_SITES)]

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
    "adsb": "Aircraft fly only on routes and at altitude: ADS-B does not see the port at ground level, and a "
            "degraded aircraft 200 km away does not mean jamming in the port. Few aircraft at night means unknown. "
            "Coverage depends on adsb.lol volunteer receivers (little to the east of Constanța, over the sea). "
            "Well-made spoofing that keeps NIC/NACp good is not seen; old avionics can report low integrity "
            "permanently. ADS-B is unauthenticated. Kp is global, per 3 hours. 500 requests/day/IP without a key. "
            "ADS-B data: adsb.lol, ODbL 1.0; Kp: NOAA SWPC.",
    "scada": "We see only whether the SCADA link reports and what it says, not why it stops: an ordinary outage and "
             "jamming look the same here. Silence alone is `unknown`, never `alert`. In the demo the SCADA feed is "
             "SIMULATED; a real one needs a read-only tap at the operator.",
    "cargo": "Checks the signed box messages only (rejected messages are not used). The hatch is inferred from the "
             "light under the cover. Jamming is the receiver's own indicator and C/N0, not a measurement of the jammer. "
             "In the 23-byte v1 message the position is not signed (only the OSNMA flag is); without a fix (jamming) "
             "the last authenticated position stands. AIS is unauthenticated public data; the comparison needs the "
             "vessel's AIS feed. Thresholds are our assumptions (drill/README.md). Sentinel-1 via GFW arrives days later.",
}

LIMITS_RO = {
    "galileo": "OSNMA autentifică datele de navigație, nu măsurarea distanței: o repetare cu întârziere mică "
               "(meaconing) nu e prinsă. Fără receptor pe loc, fluxul global nu spune nimic despre semnalul local. "
               "Nu e în timp real: un tag se verifică după cel puțin 30 s, iar ceasul e presupus (nu verificat) "
               "la cel mult 15 s de GST.",
    "copernicus": "Încrederea e în CDSE: o modificare făcută înainte de urma CREATE nu se vede. Lanțul "
                  "certificatului nu e verificat până la o rădăcină; cheia e fixată în schimb.",
    "kineis": "Placa nu are ceas: ora mesajului nu e semnată (recepția poate întârzia câteva minute, până la "
              "aproximativ 15). Cine are acces fizic la placă poate extrage cheia.",
    "cams": "Senzorul de lumină nu e calibrat; pragurile sunt reglate pe date simulate. Nu prinde o înregistrare "
            "redată care urmează soarele.",
    "egnos": "EGNOS v2 augmentează doar GPS L1 (nu Galileo, GLONASS sau L5). Mesajele vin prin internet (EDAS), "
             "nu de la un receptor pe loc: bruiajul, falsificarea sau multipath-ul local nu se văd, iar mesajele "
             "SBAS L1 nu sunt autentificate. Zona de serviciu se oprește la 40° E (estul Mării Negre e în afară). "
             "Datele sunt SIMULATE până la aprobarea contului EDAS.",
    "maritime": "Doar nave mari (Sentinel-1 ~20 m; majoritatea navelor sub 15 m nu se văd). Nu e în timp real: "
                "datele GFW vin la ~3-5 zile după trecere, iar Sentinel-1 nu trece în fiecare zi și nu acoperă "
                "mereu toată zona. Falsificarea AIS nu e detectată direct. Obiectele la mai puțin de 1 km de mal "
                "nu sunt clasificate. Pozițiile sunt centre de celule de 0,01°. Niciodată `alert`: o singură "
                "sursă întârziată nu poate susține o alertă. Licență necomercială (CC BY-NC 4.0).",
    "adsb": "Avioanele zboară doar pe rute și la altitudine: ADS-B nu vede portul la sol, iar un avion degradat la "
            "200 km nu înseamnă bruiaj în port. Noaptea, puține avioane înseamnă `unknown`. Acoperirea depinde de "
            "receptoarele voluntarilor adsb.lol (puține la est de Constanța, deasupra mării). Un spoofing bine făcut, "
            "care păstrează NIC/NACp bune, nu se vede; avionica veche poate raporta mereu integritate mică. ADS-B nu "
            "e autentificat. Kp e global, pe 3 ore. 500 de cereri/zi/IP fără cheie. Date ADS-B: adsb.lol, ODbL 1.0; "
            "Kp: NOAA SWPC.",
    "scada": "Vedem doar dacă legătura SCADA raportează și ce spune, nu de ce se oprește: o pană obișnuită și "
             "bruiajul arată la fel aici. Tăcerea singură e `unknown`, niciodată `alert`. În demo, fluxul SCADA e "
             "SIMULAT; unul real cere o copie doar-citire la operator.",
    "cargo": "Verifică doar mesajele semnate ale cutiei (cele respinse nu se folosesc). Trapa se deduce din lumina de "
             "sub capac. Bruiajul e indicatorul receptorului și C/N0, nu o măsurare a bruiajului. În mesajul v1 de 23 de "
             "octeți poziția nu e semnată (doar indicatorul OSNMA); fără fix (bruiaj) rămâne ultima poziție autentificată. "
             "AIS e o dată publică neautentificată; comparația cere fluxul AIS al navei. Pragurile sunt ipotezele noastre "
             "(drill/README.md). Sentinel-1 prin GFW vine după câteva zile.",
}

# Vechimea maxima implicita a ultimului eveniment, pe sursa, in minute (C1). Peste ea, sursa e `unknown`.
# maritime: GFW publica trecerile Sentinel-1 cu ~3-5 zile intarziere, deci limita e 7 zile.
# adsb: adsb/monitor.py citeste la cel putin 180 s (implicit 300 s in README); 15 min = 3-5 citiri pierdute.
# scada: SCADA raporteaza la cel mult un minut; 5 min de tacere = legatura pierduta. cargo: urmeaza mesajele cutiei
# (la 15 min pe mare), deci 30 min = doua mesaje pierdute.
STALE_DEFAULT_MIN = {"galileo": 2, "kineis": 15, "cams": 15, "copernicus": 24 * 60, "egnos": 5,
                     "maritime": 7 * 24 * 60, "adsb": 15, "scada": 5, "cargo": 30}


def worst(statuses) -> str:
    statuses = list(statuses)
    return max(statuses, key=SEVERITY.get) if statuses else "unknown"


# Surse legate de un loc (un senzor, o cutie, o citire in jurul lui): un eveniment fara `site` nu spune nimic despre
# un loc anume, deci nu intra nici in verdict, nici in corelare. Globale raman galileo (galmon), egnos, copernicus.
SITE_BOUND = {"kineis", "cams", "scada", "cargo", "adsb", "maritime"}


def site_scope(df: pd.DataFrame, site: str, now: datetime | None = None) -> pd.DataFrame:
    """Evenimentele unui loc: ale lui, plus cele globale ale surselor care nu sunt legate de un loc. Cu `now`, fara
    dovezile publicate dupa el (`details.available_at`, events.known_by)."""
    if df.empty:
        return df
    glob = df["site"].isna()
    scope = df[(df["site"] == site) | (glob & ~df["source"].isin(SITE_BOUND))]
    return known_by(scope, now) if now is not None else scope


def _stream_state(group: pd.DataFrame, limit_min: float, now: datetime) -> dict:
    """Starea unui sir de evenimente (o sursa, un loc sau global): ultimul eveniment, vechimea, de cand."""
    ev = group.iloc[-1]
    t = ev["time"].to_pydatetime()
    age_s = (now - t).total_seconds()
    status, reason = ev["status"], ev["reason"]
    stale = bool(limit_min) and age_s > limit_min * 60
    if stale:
        status = "unknown"
        reason = f"stale (> {limit_min:g} min): last event {ev['status']} at {both_times(t, 'en')}"
        since = t + pd.Timedelta(minutes=limit_min)
    else:
        # de cand: primul eveniment din sirul final cu acelasi status
        st = group["status"].to_numpy()
        i = len(st) - 1
        while i > 0 and st[i - 1] == st[-1]:
            i -= 1
        since = group.iloc[i]["time"].to_pydatetime()
    return {"status": status, "reason": reason, "event": ev.to_dict(), "stale": stale,
            "since": since, "age_s": age_s, "count": len(group), "limit_min": limit_min}


def site_verdict(df: pd.DataFrame, site: str, now: datetime, stale_min: dict[str, float],
                 present_only: bool = False) -> dict:
    """Verdictul unui loc. Intoarce {'status', 'sources': {src: {...}}, 'live', 'monitored'}.

    `present_only`: doar sursele cu evenimente (povestile simulate joaca o parte din surse; o sursa care nu face
    parte din poveste nu trebuie sa apara ca „tacuta”)."""
    info = SITE_INFO[site]
    scope = site_scope(df, site, now)
    present = set(scope["source"]) if not scope.empty else set()
    srcs = [s for s in SOURCES if (s in info["sources"] and not present_only) or s in present]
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
    # verdictul e „simulat” cand toate sursele care il decid (cele in starea locului) sunt simulate
    deciding = [v for v in out.values() if v["status"] == status and v["streams"]]
    simulated = bool(deciding) and all(v["simulated"] for v in deciding)
    return {"site": site, "status": status, "sources": out, "live": live, "total": len(out), "simulated": simulated}


def stream_reason(st: dict, lang: str = "en") -> str:
    """Motivul unui sir in limba aleasa (cel vechi e scris de dashboard, restul vine din eveniment)."""
    ev = st["event"]
    if st["stale"]:
        # ajunge si in fisa exportata: ora Romaniei si UTC
        return tr(lang, "reason_stale", limit=st["limit_min"], status=ev["status"], time=both_times(ev["time"], lang))
    return event_reason(ev.get("reason"), ev.get("details"), lang)


def source_reason(sv: dict, lang: str = "en") -> str:
    """Motivul starii unei surse la un loc, in limba aleasa."""
    if not sv["streams"]:
        return tr(lang, "reason_no_events")
    return stream_reason(sv["streams"][sv["decided_by"]], lang)


# ---------------------------------------------------------------- corelarea intre surse
#
# Valoarea mai multor straturi apare cand se degradeaza IMPREUNA (Novorossiysk 2017: fiecare receptor spunea
# „safe”, iar luate separat sursele pareau normale). Corelarea NU schimba verdictul pe loc (e deja cel mai grav
# dintre surse): il explica si il ridica la nivel de incident.
#
# Reguli, pe un loc, intr-o fereastra (implicit 30 min, care se termina la `now`):
#  - Se iau evenimentele locului si cele globale (fara `site`), ca la verdict. Evenimentele altor locuri nu conteaza.
#  - O sursa e degradata daca are in fereastra un eveniment `alert` sau `warning`, ori un `unknown` care vine DUPA
#    un `ok` al aceluiasi sir (loc sau global) din fereastra. Un `unknown` fara `ok` inainte (sursa care inca
#    porneste) nu conteaza. Ora sursei e primul eveniment degradat din fereastra.
#  - `maritime` (nave fara AIS) e date intarziate: GFW publica trecerea Sentinel-1 la 3-5 zile dupa ea, deci ora
#    evenimentului nu poate cadea in fereastra. Conteaza daca ultima trecere a locului e `warning`/`alert` si nu e
#    mai veche decat limita ei de vechime (7 zile). E un indiciu de navigatie afectata, nu o masuratoare.
#  - „Probable GNSS interference”: cel putin 2 surse independente din {galileo, egnos, maritime, adsb} degradate.
#    Galileo OSNMA si EGNOS sunt sisteme diferite; navele fara AIS vin din radar, nu din GNSS; adsb e integritatea
#    raportata de receptoarele GNSS ale avioanelor din zona. Un Kp mare (furtuna, `details.possible_natural_cause`)
#    nu scade corelarea: doar o noteaza (`possible_natural_cause` pe corelare).
#  - „Possible field compromise”: kineis si cams degradate amandoua la acelasi loc, cu `alert` sau `warning`
#    (mesaj respins plus senzor neplauzibil). Aici un `unknown` nu ajunge: CAMS tace oricum cand Kineis tace.
#  - Increderea: 2 surse = medium, 3 sau mai multe = high.

CORRELATION_WINDOW_MIN = 30
DELAYED_SOURCES = {"maritime"}
CORRELATION_RULES = {
    "gnss_interference": {"sources": ["galileo", "egnos", "maritime", "adsb"], "unknown_after_ok": True,
                          "plan": "gnss-interference"},
    "field_compromise": {"sources": ["kineis", "cams"], "unknown_after_ok": False, "plan": "kineis"},
}
# Un `unknown` al adsb din cauza datelor (prea putine avioane in raza, o citire esuata) nu e o degradare: ADS-B pe
# 80 NM alterneaza des intre ok si unknown, iar altfel ar porni singur „gnss_interference”.
UNKNOWN_NOT_DEGRADED = {"few_aircraft", "fetch_error"}
# EGNOS degradat (integritatea GPS anuntata de EGNOS) e o explicatie alternativa pentru un GNSS degradat la loc, nu
# un vot pentru interferenta locala: apare pe corelare ca `alt_cause`, nu printre sursele ei.
ALT_CAUSE_SOURCES = {"egnos": "egnos_integrity"}
# „Operator blind, site alive” (propus lui reidu): SCADA a tacut (sau e degradata) in fereastra, iar cutia de teren
# trimite in continuare mesaje semnate (`kineis` ok, nevechi). Locul e viu; doar operatorul nu-l mai vede (BSI 2022).
BLIND_RULE = {"type": "monitoring_blind", "plan": "unknown"}


def _onset(sub: pd.DataFrame, start: datetime, now: datetime, unknown_after_ok: bool) -> dict | None:
    """Primul eveniment degradat din fereastra [start, now] al unei surse (sirurile loc si global separat)."""
    best = None
    for _, stream in sub.groupby(sub["site"].fillna("__global__"), sort=False):
        stream = stream[stream["time"] <= now]
        win = stream[stream["time"] >= start]
        seen_ok = False
        for i, ev in win.iterrows():
            if ev["status"] == "ok":
                seen_ok = True
            elif ev["status"] == "unknown" and (ev["details"] or {}).get("unknown_cause") in UNKNOWN_NOT_DEGRADED:
                continue
            elif ev["status"] in ("alert", "warning") or (ev["status"] == "unknown" and unknown_after_ok and seen_ok):
                if best is None or ev["time"] < best["time"]:
                    best = ev.to_dict()
                    # de cand e degradata: inceputul sirului de evenimente degradate, chiar daca e inainte de fereastra
                    st = stream.loc[:i, "status"].to_numpy()
                    j = len(st) - 1
                    while j > 0 and st[j - 1] in ("alert", "warning"):
                        j -= 1
                    best["since"] = stream.loc[:i].iloc[j]["time"]
                break
    return best


def _latest_delayed(sub: pd.DataFrame, now: datetime, max_age_min: float) -> dict | None:
    """Ultima trecere a unei surse intarziate (maritime), daca e degradata si nu e veche."""
    sub = sub[sub["time"] <= now]
    if sub.empty:
        return None
    ev = sub.iloc[-1]
    age_min = (now - ev["time"].to_pydatetime()).total_seconds() / 60
    if ev["status"] in ("alert", "warning") and (not max_age_min or age_min <= max_age_min):
        return ev.to_dict()
    return None


def natural_cause(details: dict | None) -> bool:
    """Kp mare (furtuna geomagnetica) la o citire adsb degradata: cauza posibil naturala; starea nu scade.
    Campurile `possible_natural_cause` si `storm` sunt cele scrise de adsb/monitor.py (contractul adsb e in asteptare)."""
    d = details or {}
    return d.get("possible_natural_cause") is True or d.get("storm") is True


def correlate(events: pd.DataFrame, site: str, now: datetime, window_min: float = CORRELATION_WINDOW_MIN,
              stale_min: dict[str, float] | None = None) -> list[dict]:
    """Corelarile de la un loc (vezi regulile de mai sus). Functie pura: aceleasi date, acelasi rezultat."""
    if events.empty:
        return []
    stale_min = STALE_DEFAULT_MIN if stale_min is None else stale_min
    start = now - timedelta(minutes=window_min)
    scope = site_scope(events, site, now)
    if scope.empty:
        return []
    out = []
    for kind, rule in CORRELATION_RULES.items():
        involved, alt = [], []
        for src in rule["sources"]:
            sub = scope[scope["source"] == src]
            if sub.empty:
                continue
            if src in DELAYED_SOURCES:
                ev = _latest_delayed(sub, now, stale_min.get(src, STALE_DEFAULT_MIN.get(src, 0)))
            else:
                ev = _onset(sub, start, now, rule["unknown_after_ok"])
            if ev is not None and kind == "gnss_interference" and src in ALT_CAUSE_SOURCES:
                alt.append(ALT_CAUSE_SOURCES[src])
            elif ev is not None:
                involved.append({"source": src, "status": ev["status"], "time": ev["time"],
                                 "since": ev.get("since", ev["time"]),
                                 "reason": ev.get("reason") or "", "details": ev.get("details") or {},
                                 "scope": "global" if not isinstance(ev.get("site"), str) else "site",
                                 "delayed": src in DELAYED_SOURCES, "simulated": bool(ev.get("simulated"))})
        if len(involved) < 2:
            continue
        # interferenta LOCALA cere cel putin o sursa a locului, fara intarziere: galileo global (galmon) si maritime
        # (vechi de zile) nu pot fi singurele
        if kind == "gnss_interference" and not any(x["scope"] == "site" and not x["delayed"] for x in involved):
            continue
        timed = [x["time"] for x in involved if not x["delayed"]] or [x["time"] for x in involved]
        out.append({
            "type": kind, "site": site, "sources": involved,
            "confidence": "high" if len(involved) >= 3 else "medium",
            "window_min": window_min, "first": min(timed), "last": max(timed), "plan_key": rule["plan"],
            "title": {lg: tr(lg, f"corr_{kind}", site=tr(lg, f"site_{site}")) for lg in ("en", "ro")},
            "simulated": any(x["simulated"] for x in involved),
            "possible_natural_cause": any(natural_cause(x["details"]) for x in involved),
            "alt_cause": alt,
        })
    blind = _monitoring_blind(scope, site, now, start, stale_min)
    if blind:
        out.append(blind)
    theft = _probable_theft(scope, site, now, start)
    if theft:
        out.append(theft)
    return out


THEFT_RULE = {"type": "probable_theft", "plan": "unknown"}


def _probable_theft(scope: pd.DataFrame, site: str, now: datetime, start: datetime) -> dict | None:
    """„Probable theft in progress” (propus lui reidu): un eveniment `cargo` din fereastra spune `theft_probable`
    (marfa deschisa pe mare, cu bruiaj GNSS sau AIS oprit/falsificat), iar cutia trimite in continuare semnat."""
    cg = scope[(scope["source"] == "cargo") & (scope["site"] == site) & (scope["time"] <= now) & (scope["time"] >= start)]
    hits = [e for e in cg.to_dict("records") if (e["details"] or {}).get("theft_probable") is True]
    if not hits:
        return None
    first, last = hits[0], hits[-1]
    d = last["details"] or {}
    kn = scope[(scope["source"] == "kineis") & (scope["site"] == site) & (scope["time"] <= now)]
    signs = sum([bool(d.get("open")), bool(d.get("jamming")), d.get("ais") in ("off", "contradicts") or bool(d.get("ais_suspect_since"))])
    involved = [{"source": "cargo", "status": last["status"], "time": first["time"], "since": first["time"],
                 "reason": last["reason"] or "", "details": d, "scope": "site", "delayed": False,
                 "simulated": bool(last["simulated"])}]
    if not kn.empty:
        k = kn.iloc[-1]
        involved.append({"source": "kineis", "status": k["status"], "time": k["time"], "since": k["time"],
                         "reason": k["reason"] or "", "details": k["details"] or {}, "scope": "site", "delayed": False,
                         "simulated": bool(k["simulated"])})
    return {"type": THEFT_RULE["type"], "site": site, "sources": involved, "confidence": "high" if signs >= 3 else "medium",
            "window_min": (now - start).total_seconds() / 60, "first": first["time"], "last": last["time"],
            "plan_key": THEFT_RULE["plan"],
            "title": {lg: tr(lg, "corr_probable_theft", site=tr(lg, f"site_{site}")) for lg in ("en", "ro")},
            "simulated": any(x["simulated"] for x in involved), "possible_natural_cause": False}


def _monitoring_blind(scope: pd.DataFrame, site: str, now: datetime, start: datetime, stale_min: dict) -> dict | None:
    """SCADA tace (ultimul ok mai vechi decat limita; tacerea poate incepe cu pana la 6 h inainte de fereastra) sau e
    degradata, iar cutia raspunde semnat (kineis ok, mai nou decat limita lui de vechime)."""
    sc = scope[(scope["source"] == "scada") & (scope["site"] == site) & (scope["time"] <= now)]
    kn = scope[(scope["source"] == "kineis") & (scope["site"] == site) & (scope["time"] <= now)]
    if sc.empty or kn.empty:
        return None
    last_sc, last_kn = sc.iloc[-1], kn.iloc[-1]
    lim_sc = stale_min.get("scada", STALE_DEFAULT_MIN["scada"]) or STALE_DEFAULT_MIN["scada"]
    lim_kn = stale_min.get("kineis", STALE_DEFAULT_MIN["kineis"]) or STALE_DEFAULT_MIN["kineis"]
    silent_since = last_sc["time"] + pd.Timedelta(minutes=lim_sc)
    silent = silent_since <= now
    degraded = last_sc["status"] in ("alert", "warning", "unknown")
    if not (silent or degraded) or (silent and last_sc["time"] < start - pd.Timedelta(hours=6)):
        return None
    if last_kn["status"] != "ok" or (now - last_kn["time"].to_pydatetime()).total_seconds() > lim_kn * 60:
        return None
    since = silent_since if silent else last_sc["time"]
    involved = [
        {"source": "scada", "status": "unknown" if silent else last_sc["status"], "time": since, "since": since,
         "reason": last_sc["reason"] or "", "details": last_sc["details"] or {}, "scope": "site", "delayed": False,
         "simulated": bool(last_sc["simulated"])},
        {"source": "kineis", "status": "ok", "time": last_kn["time"], "since": last_kn["time"],
         "reason": last_kn["reason"] or "", "details": last_kn["details"] or {}, "scope": "site", "delayed": False,
         "simulated": bool(last_kn["simulated"])},
    ]
    return {"type": BLIND_RULE["type"], "site": site, "sources": involved, "confidence": "medium",
            "window_min": (now - start).total_seconds() / 60, "first": since, "last": last_kn["time"],
            "plan_key": BLIND_RULE["plan"],
            "title": {lg: tr(lg, "corr_monitoring_blind", site=tr(lg, f"site_{site}")) for lg in ("en", "ro")},
            "simulated": any(x["simulated"] for x in involved), "possible_natural_cause": False}


# ---------------------------------------------------------------- fisa verdictului

EVIDENCE_KEYS = {
    "galileo": ["sats_failed", "sats_authenticated", "tags_ok", "tags_failed", "tesla_keys_failed", "pkid",
                "gst", "recording", "feed", "tampered_svid", "recorded_time",
                "check", "gps_minus_galileo_us", "warn_us", "alert_us", "station_clock"],
    "copernicus": ["product", "files_changed", "files_missing", "checks", "metadata_source", "files_checked",
                   "product_footprint"],
    "kineis": ["counter", "verified", "source_path", "light", "raw", "time_unsigned", "osnma", "temperature", "export_mw"],
    "cams": ["light", "ghi_clear_wm2", "ghi_allsky_wm2", "sun_elevation_deg", "ref_source", "kineis_counter",
             "kineis_time", "note"],
    "maritime": ["detections", "with_ais", "without_ais", "pass_time", "pass_time_resolution",
                 "without_ais_positions", "with_ais_cells", "with_ais_vessels", "dataset", "area", "interval",
                 "data_source", "attribution"],
    "egnos": ["geo_status", "geos", "data_source", "input", "location_source", "scenario", "window_s"],
    "adsb": ["n_aircraft", "n_with_integrity", "n_degraded", "share_degraded", "radius_nm", "kp", "kp_time", "storm",
             "possible_natural_cause", "degraded_positions", "data_source", "attribution"],
    "scada": ["link", "turbines_reporting", "turbines_total", "export_mw", "box_export_mw", "difference_pct"],
    "cargo": ["open", "light", "jamming", "jam_indicator", "cn0_dbhz", "fix", "trusted_position", "reported_position",
              "ais", "ais_distance_nm", "ais_suspect_since", "off_route_nm", "theft_probable", "osnma",
              "kineis_counter", "custody", "temperature"],
}


_iso = iso_utc  # events.iso_utc: un singur formatator ISO UTC


def verdict_sheet(v: dict, now: datetime, clock: str, events_dir: str, plans: dict[str, str],
                  lang: str = "en") -> dict:
    """Fisa verdictului (JSON): ce surse, ce stare, de cand, ce e simulat, ce dovezi, ce nu stim.

    Cheile raman in engleza; textele (motive, limite, regula, decizia) sunt in limba aleasa."""
    lang = norm_lang(lang)
    info = SITE_INFO[v["site"]]
    sources = []
    for s, sv in v["sources"].items():
        streams = []
        for kind, st in sv["streams"].items():
            ev = st["event"]
            d = ev.get("details") or {}
            streams.append({
                "scope": kind, "status": st["status"], "reason": stream_reason(st, lang), "stale": st["stale"],
                "last_event_time": _iso(ev["time"]), "since": _iso(st["since"]),
                "events_in_scope": st["count"], "simulated": bool(ev.get("simulated")),
                "provenance": f"{ev.get('file')}:{ev.get('line')}",
                "evidence": {k: d[k] for k in EVIDENCE_KEYS.get(s, []) if k in d},
                **({"drill": d["drill"]} if "drill" in d else {}),
            })
        entry = {"source": s, "status": sv["status"], "reason": source_reason(sv, lang), "since": _iso(sv["since"]),
                 "monitored_at_site": sv["monitored"], "simulated": sv["simulated"], "streams": streams,
                 "known_limits": (LIMITS_RO if lang == "ro" else LIMITS).get(s, "")}
        if sv["status"] in ("alert", "warning", "unknown"):
            entry["response_plan_key"] = plan_key(plans, s, sv["status"])
        sources.append(entry)
    sim = [x["source"] for x in sources if x["simulated"]]
    return {
        "sheet": "TrueSignal verdict sheet", "lang": lang,
        "site": v["site"], "site_name": tr(lang, f"site_{v['site']}"), "site_lat": info["lat"], "site_lon": info["lon"],
        "verdict": v["status"],
        "sources_live": f"{v['live']} {tr(lang, 'sh_of')} {v['total']}",
        "generated_at": _iso(datetime.now(timezone.utc)),
        "evaluated_at": _iso(now), "clock": clock, "events_dir": events_dir,
        # orele de mai sus si din surse sunt UTC (ISO 8601); pentru oameni, aceleasi in ora Romaniei
        "display_timezone": TZ_NAME, "evaluated_at_local": local_time(now), "generated_at_local": local_time(datetime.now(timezone.utc)),
        "rule": tr(lang, "sh_rule_text"),
        "simulated_sources": sim,
        "sources": sources,
        "human_decision": tr(lang, "sh_human"),
        "disclaimer": tr(lang, "sh_disclaimer"),
        "response_plan": {x["response_plan_key"]: plans.get(x["response_plan_key"], "")
                          for x in sources if "response_plan_key" in x},
    }


def sheet_markdown(sheet: dict) -> str:
    lang = norm_lang(sheet.get("lang", "en"))

    def t(key: str) -> str:
        return tr(lang, key)

    L = [f"# {t('sh_title')}: {sheet['site_name']} (`{sheet['site']}`)", "",
         f"- **{t('sh_verdict')}:** `{sheet['verdict']}` · {t('sh_live')}: {sheet['sources_live']}",
         f"- {t('sh_evaluated')}: {both_times(sheet['evaluated_at'], lang)} ({sheet['clock']}) · {t('sh_generated')} "
         f"{both_times(sheet['generated_at'], lang)}",
         f"- {t('sh_events')}: `{sheet['events_dir']}`",
         f"- {t('sh_rule')}: {sheet['rule']}",
         f"- {t('sh_simulated')}: {', '.join(sheet['simulated_sources']) or t('sh_none')}", "",
         t("sh_th"), "| --- | --- | --- | --- | --- | --- |"]
    for x in sheet["sources"]:
        scopes = ", ".join(f"{s['scope']}={s['status']}" for s in x["streams"]) or t("sh_none")
        reason = str(x["reason"]).replace("|", "/").replace("\n", " ")
        L.append(f"| {x['source']} | `{x['status']}` | {both_times(x['since'], lang) or '–'} | {scopes} | "
                 f"{t('yes') if x['simulated'] else t('no')} | {reason} |")
    L += ["", f"## {t('sh_evidence')}", ""]
    for x in sheet["sources"]:
        L.append(f"### {x['source']}: `{x['status']}`")
        for s in x["streams"]:
            L.append(f"- {s['scope']}: `{s['status']}`, {t('sh_last')} {both_times(s['last_event_time'], lang)}, "
                     f"{t('sh_since')} {both_times(s['since'], lang) or '–'}, {s['events_in_scope']} {t('sh_events_n')}, "
                     f"{t('sh_sim') if s['simulated'] else t('sh_real')}, {t('sh_from')} `{s['provenance']}`")
            if s["evidence"]:
                L.append(f"  - {t('sh_ev')}: `{json.dumps(s['evidence'], ensure_ascii=False)[:600]}`")
            if s.get("drill"):
                L.append(f"  - {t('sh_drill')}: `{json.dumps(s['drill'], ensure_ascii=False)[:400]}`")
        if not x["streams"]:
            L.append(f"- {t('sh_no_events')}")
        L.append(f"- {t('sh_unknown')}: {x['known_limits']}")
        L.append("")
    if sheet["response_plan"]:
        L += [f"## {t('sh_plan')}", ""]
        for k, text in sheet["response_plan"].items():
            L += [text.strip(), ""]
    if any(x["source"] == "maritime" for x in sheet["sources"]):
        L += [t("sh_gfw"), ""]
    L += [f"## {t('sh_decision')}", "", sheet["human_decision"], "", f"_{sheet['disclaimer']}_", ""]
    return "\n".join(L)
