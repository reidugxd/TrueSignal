"""Verificarea marfii (sursa propusa `cargo`): stratul de analiza peste mesajele SEMNATE ale cutiei de pe marfa.

Citeste evenimentele `kineis` ale locului (doar cele verificate: `details.verified` true; cele respinse nu se
folosesc, ca la CAMS) si, optional, pista AIS raportata de nava si ruta planificata. Scrie cate un eveniment `cargo`
pe mesaj semnat.

Campurile cutiei in formatul v1 de 23 de octeti (in demo; un format v2 pentru marfa le-ar avea pe ale lui):
  light          starea trapei (sau a usii): peste 40 = deschisa. [ipoteza, v2] In demo campul `light` din v1 tine
                 locul unui senzor de contact magnetic (reed) pe capacul trapei: noaptea, un senzor de lumina sub capac
                 ar vedea deschiderea doar cu reflectoarele de punte aprinse; contactul o vede oricand
  sound          indicatorul de bruiaj al receptorului GNSS, 0-255 (ca `jamInd` la u-blox UBX-MON-RF)
  potentiometer  C/N0 mediu, dB-Hz (normal ~40-46 cu cer liber; sub ~20 receptorul nu mai urmareste sateliti)
  osnma          ok = fix autentificat OSNMA, unknown = fara fix, fail = autentificare esuata
  lat/lon        pozitia raportata de GNSS-ul cutiei (in v1 nu e semnata; semnat e doar indicatorul OSNMA)
  temperature    folosita doar daca se da `setpoint` (lantul frigorific)

Reguli (aprobate pe choice board, docs/use-cases.md; pragurile sunt ipoteze, scrise in drill/README.md):
  Trapa/usa deschisa in afara unei opriri planificate: `alert` cat e deschisa; dupa, `warning` (sigiliu, cantitate).
  Bruiaj GNSS (indicator > 100, sau C/N0 < 20 fara fix): `warning` singur (bruiajele sunt dese in Marea Neagra).
  AIS: oprit (nicio pozitie AIS in ultimele 15 min) = `warning`; pozitia AIS la peste 5 NM de pozitia autentificata a
    cutiei in acelasi moment = `alert` (AIS falsificat); dupa o contradictie, AIS ramane suspect (`warning`).
  Ruta: pozitia autentificata la peste 5 NM de ruta planificata = `warning`.
  Furt probabil (`contracts/README.md`): trapa deschisa pe mare SI bruiaj SI AIS oprit/suspect, toate trei = `alert`,
    `details.theft_probable: true`. Trapa deschisa pe mare cu doar unul dintre ele ramane `alert` („trapa deschisa in
    afara unei opriri planificate”), fara `theft_probable`: bruiajul singur e des in Marea Neagra, iar o deschidere
    legitima (aerisire, fumigatie) in timpul lui nu e furt.
  Temperatura (doar cu `setpoint`): peste setpoint + 3 °C la un mesaj = `warning`, la doua la rand = `alert`
    (Directiva 89/108/CEE); tendinta: 5 mesaje la rand mai calde, pe >= 60 min si >= +0,8 °C = `warning`.
  lat/lon ale evenimentului `cargo` = ULTIMA POZITIE AUTENTIFICATA; cea raportata sta in `reported_position`.

  python3 drill/cargo_check.py --dir data/events-cargo --site cargo-1 [--custody "18:00=...;23:30=..."]
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import story_common as sc

DOOR_LIGHT = 40
JAM_IND, JAM_CN0 = 100, 20
AIS_GAP_MIN, AIS_MAX_NM, ROUTE_MAX_NM = 15, 5.0, 5.0
TOL = 3.0
TREND_N, TREND_MIN, TREND_RISE = 5, 60, 0.8

# Linia de coasta a Marii Negre de vest, grosiera (lat, lon), de la nord la sud; vestul ei e uscat.
COAST = [(45.20, 29.70), (44.90, 29.62), (44.70, 28.97), (44.50, 28.80), (44.38, 28.70), (44.30, 28.65),
         (44.25, 28.63), (44.17, 28.66), (44.08, 28.67), (44.05, 28.65), (43.95, 28.64), (43.80, 28.59),
         (43.75, 28.58), (43.54, 28.61), (43.36, 28.47), (43.20, 27.95), (42.70, 27.90), (42.50, 27.48)]


def coast_lon(lat: float) -> float | None:
    for (la1, lo1), (la2, lo2) in zip(COAST, COAST[1:]):
        if la2 <= lat <= la1:
            f = (la1 - lat) / (la1 - la2) if la1 != la2 else 0
            return lo1 + f * (lo2 - lo1)
    return None


def on_land(lat: float, lon: float) -> bool | None:
    c = coast_lon(lat)
    return None if c is None else lon < c


def dist_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def dist_nm(a, b) -> float:
    return dist_km(a, b) / 1.852


def route_dist_nm(p: tuple[float, float], route: list[tuple[float, float]]) -> float:
    """Distanta pana la cea mai apropiata latura a rutei (aproximare plana locala, suficienta la zeci de NM)."""
    best = float("inf")
    k = math.cos(math.radians(p[0]))
    for a, b in zip(route, route[1:]):
        ax, ay, bx, by, px, py = a[1] * k, a[0], b[1] * k, b[0], p[1] * k, p[0]
        dx, dy = bx - ax, by - ay
        f = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, dist_nm(p, (ay + f * dy, (ax + f * dx) / k)))
    return best


def fmt(x: float, lang: str, nd: int = 1) -> str:
    s = f"{x:.{nd}f}"
    return s.replace(".", ",") if lang == "ro" else s


def parse_custody(text: str) -> list[tuple[str, str]]:
    out = []
    for item in filter(None, (text or "").split(";")):
        hhmm, _, who = item.partition("=")
        out.append((hhmm.strip(), who.strip()))
    return out


def _ais_at(ais: list[dict], t) -> dict | None:
    """Ultima pozitie AIS din ultimele AIS_GAP_MIN minute (None = AIS oprit)."""
    best = None
    for a in ais:
        ta = sc.parse_t(a["time"])
        if ta <= t and (t - ta).total_seconds() <= AIS_GAP_MIN * 60:
            best = a
    return best


def check(kineis: list[dict], site: str, custody: list[tuple[str, str]], *, ais: list[dict] | None = None,
          route: list[tuple[float, float]] | None = None, setpoint: float | None = None,
          opening: str = "hatch") -> list[dict]:
    """Un eveniment `cargo` pe fiecare mesaj semnat al locului. Functie pura: aceleasi intrari, acelasi rezultat."""
    msgs = sorted((e for e in kineis if e.get("site") == site and (e.get("details") or {}).get("verified") is True),
                  key=lambda e: e["time"])
    ro_n, en_n = {"hatch": ("trapa magaziei", "hatch"), "door": ("ușa", "door")}[opening]
    out, temps, above = [], [], 0
    open_since, open_note, ais_suspect = None, None, None
    trusted = None  # (time, lat, lon) ultima pozitie autentificata
    for e in msgs:
        d = e["details"]
        t = sc.parse_t(e["time"])
        holder = _holder(custody, e["time"], msgs[0]["time"])
        problems = []  # (gravitate, ro, en)
        rep = (e.get("lat"), e.get("lon")) if e.get("lat") is not None else None
        fix = rep is not None and d.get("osnma") == "ok"
        where = rep if fix else (trusted[1:] if trusted else None)
        at_sea = bool(where) and on_land(*where) is False
        jam_ind, cn0 = d.get("sound"), d.get("potentiometer")
        jamming = bool((jam_ind is not None and jam_ind > JAM_IND) or (cn0 is not None and cn0 < JAM_CN0 and not fix))
        light = d.get("light")
        opened = light is not None and light > DOOR_LIGHT
        if opened and open_since is None:
            open_since = t
        # AIS fata de pozitia autentificata
        ais_state, ais_nm = "n/a", None
        if ais is not None:
            a = _ais_at(ais, t)
            ais_state = "off" if a is None else "ok"
            if a is not None and fix:
                ais_nm = round(dist_nm((a["lat"], a["lon"]), rep), 1)
                if ais_nm > AIS_MAX_NM:
                    ais_state = "contradicts"
                    ais_suspect = ais_suspect or e["time"]
        ais_bad = ais_state in ("off", "contradicts") or bool(ais_suspect)
        off_nm = round(route_dist_nm(rep, route), 1) if (route and fix) else None
        theft = opened and at_sea and jamming and ais_bad  # toate trei, ca in contract (`contracts/README.md`)
        if theft:
            ro = f"furt probabil în curs: {ro_n} deschisă pe mare, bruiaj GNSS, AIS oprit sau falsificat"
            en = f"probable theft in progress: {en_n} open at sea, GNSS jamming, AIS off or spoofed"
            problems.append(("alert", ro, en))
        elif opened:
            mins = round((t - open_since).total_seconds() / 60)
            problems.append(("alert", f"{ro_n} deschisă de la {sc.both(open_since, 'ro')} ({mins} min), în afara unei opriri planificate",
                             f"{en_n} open since {sc.both(open_since, 'en')} ({mins} min), outside a planned stop"))
        if ais_state == "contradicts":
            problems.append(("alert", f"AIS-ul navei e la {fmt(ais_nm, 'ro')} NM de poziția autentificată a cutiei: AIS falsificat",
                             f"the vessel's AIS is {fmt(ais_nm, 'en')} NM from the box's authenticated position: AIS spoofed"))
        elif not theft and ais_state == "off":
            problems.append(("warning", "AIS-ul navei e oprit", "the vessel's AIS is off"))
        elif not theft and ais_suspect:
            problems.append(("warning", f"AIS suspect de la {sc.both(ais_suspect, 'ro')} (a contrazis poziția autentificată)",
                             f"AIS suspect since {sc.both(ais_suspect, 'en')} (it contradicted the authenticated position)"))
        if jamming and not theft:
            problems.append(("warning", f"bruiaj GNSS la cutie (indicator {jam_ind}, C/N0 {cn0} dB-Hz): fără poziție",
                             f"GNSS jamming at the box (indicator {jam_ind}, C/N0 {cn0} dB-Hz): no position fix"))
        if off_nm is not None and off_nm > ROUTE_MAX_NM:
            problems.append(("warning", f"la {fmt(off_nm, 'ro')} NM de ruta planificată", f"{fmt(off_nm, 'en')} NM off the planned route"))
        temp, trend = d.get("temperature"), None
        if setpoint is not None and temp is not None:
            limit = setpoint + TOL
            above = above + 1 if temp > limit else 0
            if above >= 2:
                problems.append(("alert", f"temperatura {fmt(temp, 'ro')} °C, peste {fmt(limit, 'ro')} °C la {above} mesaje la rând",
                                 f"temperature {fmt(temp, 'en')} °C, above {fmt(limit, 'en')} °C on {above} messages in a row"))
            elif above == 1:
                problems.append(("warning", f"temperatura {fmt(temp, 'ro')} °C, peste {fmt(limit, 'ro')} °C",
                                 f"temperature {fmt(temp, 'en')} °C, above {fmt(limit, 'en')} °C"))
            if not opened:
                temps.append((t, temp))
                last = temps[-TREND_N:]
                if (len(last) == TREND_N and all(b[1] > x[1] for x, b in zip(last, last[1:]))
                        and (last[-1][0] - last[0][0]).total_seconds() >= TREND_MIN * 60
                        and last[-1][1] - last[0][1] >= TREND_RISE):
                    trend = round((last[-1][1] - last[0][1]) / ((last[-1][0] - last[0][0]).total_seconds() / 3600), 1)
                    problems.append(("warning", f"temperatura urcă de {TREND_MIN} min (+{fmt(trend, 'ro')} °C/h)",
                                     f"temperature rising for {TREND_MIN} min (+{fmt(trend, 'en')} °C/h)"))
        if not opened and open_since is not None:  # deschiderea trecuta ramane de verificat la destinatie
            mins = round((t - open_since).total_seconds() / 60)
            dur = f"{mins // 60} h {mins % 60:02d} min" if mins >= 60 else f"{mins} min"
            open_note = (f"{ro_n} a fost deschisă {dur} de la {sc.both(open_since, 'ro')}{' pe mare' if at_sea else ''}: verificați sigiliul și cantitatea",
                         f"{en_n} was open {dur} from {sc.both(open_since, 'en')}{' at sea' if at_sea else ''}: check the seal and the quantity")
            open_since = None
        if not opened and open_note:
            problems.append(("warning", *open_note))
        if fix:
            trusted = (t, *rep)
        status = "alert" if any(p[0] == "alert" for p in problems) else "warning" if problems else "ok"
        if status == "ok":
            ro = f"Marfa în regulă: {ro_n} închisă, poziția autentificată" + (", AIS concordant" if ais_state == "ok" else "")
            en = f"Cargo fine: {en_n} closed, position authenticated" + (", AIS consistent" if ais_state == "ok" else "")
        else:
            order = sorted(problems, key=lambda p: p[0] != "alert")
            ro, en = (_cap("; ".join(p[i] for p in order)) for i in (1, 2))
        ev = {"time": e["time"], "source": "cargo", "site": site, "status": status, "reason": ro,
              "details": {"simulated": bool(d.get("simulated")), "opening": opening, "open": opened, "light": light,
                          "jamming": jamming, "jam_indicator": jam_ind, "cn0_dbhz": cn0, "fix": fix,
                          "position_check": "ok" if fix else "no_fix",
                          "reported_position": {"lat": rep[0], "lon": rep[1]} if rep else None,
                          "trusted_position": {"lat": trusted[1], "lon": trusted[2], "time": sc.iso(trusted[0])} if trusted else None,
                          "ais": ais_state, "ais_distance_nm": ais_nm, "ais_suspect_since": ais_suspect,
                          "off_route_nm": off_nm, "theft_probable": theft, "temperature": temp, "trend_c_per_h": trend,
                          "osnma": d.get("osnma"), "kineis_counter": d.get("counter"), "kineis_time": e["time"],
                          "custody": holder, "reason_en": en}}
        if trusted:
            ev["lat"], ev["lon"] = trusted[1], trusted[2]
        out.append(ev)
    return out


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _holder(custody: list[tuple[str, str]], time: str, first: str) -> str | None:
    """Custodia la ora mesajului. Orele HH:MM sunt pe ceasul povestii (ora Romaniei), care trece de miezul noptii
    (ziua 1, apoi 2)."""
    if not custody:
        return None
    key = (0 if sc.local(time, "%Y-%m-%d") == sc.local(first, "%Y-%m-%d") else 1, sc.local(time))
    cur, start = custody[0][1], custody[0][0]
    for hhmm, who in custody:
        if (0 if hhmm >= start else 1, hhmm) <= key:
            cur = who
    return cur


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--site", required=True)
    ap.add_argument("--custody", default="", help="HH:MM=cine;HH:MM=cine (pe ceasul povestii, ora Romaniei)")
    a = ap.parse_args()
    evs = check(sc.read_jsonl(a.dir / "kineis.jsonl"), a.site, parse_custody(a.custody))
    sc.write_jsonl(a.dir / "cargo.jsonl", evs, mode="w")
    print(f"  cargo site={a.site}: {len(evs)} evenimente")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
