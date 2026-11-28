"""Verificarea marfii (sursa propusa `cargo`): stratul de analiza peste mesajele SEMNATE ale cutiei de pe container.

Citeste evenimentele `kineis` ale locului (doar cele verificate: `details.verified` true; cele respinse nu se
folosesc, ca la CAMS) si scrie cate un eveniment `cargo` pe mesaj, in `cargo.jsonl`. Regulile (aprobate pe choice
board, docs/use-cases.md):

  Temperatura (aerul de la cutie, `details.temperature`; consemn -18 °C):
    - `ok` pana la -15 °C: -18 °C cu cresteri scurte de cel mult 3 °C in transport (Directiva 89/108/CEE);
    - peste -15 °C la un mesaj: `warning`; la doua mesaje la rand: `alert`;
    - tendinta: 5 mesaje semnate la rand, fiecare mai cald decat cel dinainte, pe cel putin 60 de minute si cu
      cel putin +0,8 °C: `warning` („unitatea nu mai raceste?”). Un ciclu de dezghetare (~30 min) nu ajunge.
  Usa (senzorul de lumina din container, `details.light`; intuneric = inchisa): lumina peste 40 = usa deschisa.
    Deschisa in afara unei opriri planificate: `alert` cat e deschisa; dupa, `warning` pana la verificarea sigiliului.
  Pozitia (raportata de GNSS-ul cutiei; in v1 nu e semnata, doar indicatorul OSNMA e):
    - nu e de incredere daca OSNMA a esuat (octetul semnat), daca sare de pe mare pe uscat (linie de coasta
      grosiera, ~2 km; containerul porneste dintr-un terminal, deci pe mal) sau
      daca viteza fata de ultima pozitie de incredere e peste 30 de noduri: `alert`.
    - lat/lon ale evenimentului `cargo` sunt ULTIMA POZITIE DE INCREDERE; cea raportata sta in `reported_position`.

  python3 drill/cargo_check.py --dir data/events-cargo --site reefer-1 [--custody "22:00=...;05:00=..."]
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import story_common as sc

SETPOINT, LIMIT = -18.0, -15.0
DOOR_LIGHT = 40
MAX_KN = 30.0
TREND_N, TREND_MIN, TREND_RISE = 5, 60, 0.8

# Linia de coasta a Marii Negre de vest, grosiera (lat, lon), de la nord la sud; vestul ei e uscat.
# Valabila intre 42,5° si 45,2° N (ruta din poveste nu iese din banda asta pana la sfarsitul ei).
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


def fmt(x: float, lang: str) -> str:
    s = f"{x:.1f}"
    return s.replace(".", ",") if lang == "ro" else s


def parse_custody(text: str) -> list[tuple[str, str]]:
    out = []
    for item in filter(None, (text or "").split(";")):
        hhmm, _, who = item.partition("=")
        out.append((hhmm.strip(), who.strip()))
    return out


def check(kineis: list[dict], site: str, custody: list[tuple[str, str]], planned_door: set[str] = frozenset()) -> list[dict]:
    """Un eveniment `cargo` pe fiecare mesaj semnat al locului. Functie pura: aceleasi mesaje, acelasi rezultat."""
    msgs = [e for e in kineis if e.get("site") == site and (e.get("details") or {}).get("verified") is True]
    msgs.sort(key=lambda e: e["time"])
    out, temps, above, door_open_since, door_note = [], [], 0, None, None
    trusted = None  # (time, lat, lon)
    for e in msgs:
        d = e["details"]
        t = sc.parse_t(e["time"])
        holder = _holder(custody, e["time"], msgs[0]["time"])
        problems = []  # (gravitate, ro, en)
        # usa
        light = d.get("light")
        door = "open" if light is not None and light > DOOR_LIGHT else "closed"
        if door == "open":
            if door_open_since is None:
                door_open_since = t
            if e["time"][11:16] not in planned_door:
                mins = round((t - door_open_since).total_seconds() / 60)
                when = sc.iso(door_open_since)[11:16]
                dur_ro, dur_en = (f" ({mins} min)", f" ({mins} min)") if mins else ("", "")
                problems.append(("alert", f"ușa e deschisă de la {when} UTC{dur_ro}, în afara unei opriri planificate",
                                 f"door open since {when} UTC{dur_en}, outside a planned stop"))
        elif door_open_since is not None:
            mins = round((t - door_open_since).total_seconds() / 60)
            when = sc.iso(door_open_since)[11:16]
            door_note = (f"ușa a fost deschisă {mins} min la {when} UTC, neplanificat: verificați sigiliul",
                         f"door was open {mins} min at {when} UTC, unplanned: check the seal")
            door_open_since = None
        # temperatura (mesajele cu usa deschisa nu intra in tendinta: aerul cald intra pe usa)
        temp = d.get("temperature")
        trend = None
        if temp is not None:
            above = above + 1 if temp > LIMIT else 0
            if above >= 2:
                problems.append(("alert", f"temperatura {fmt(temp, 'ro')} °C, peste {fmt(LIMIT, 'ro')} °C la {above} mesaje la rând",
                                 f"temperature {fmt(temp, 'en')} °C, above {fmt(LIMIT, 'en')} °C on {above} messages in a row"))
            elif above == 1:
                problems.append(("warning", f"temperatura {fmt(temp, 'ro')} °C, peste {fmt(LIMIT, 'ro')} °C",
                                 f"temperature {fmt(temp, 'en')} °C, above {fmt(LIMIT, 'en')} °C"))
            if door == "closed":
                temps.append((t, temp))
                last = temps[-TREND_N:]
                if (len(last) == TREND_N and all(b[1] > a[1] for a, b in zip(last, last[1:]))
                        and (last[-1][0] - last[0][0]).total_seconds() >= TREND_MIN * 60
                        and last[-1][1] - last[0][1] >= TREND_RISE):
                    rate = (last[-1][1] - last[0][1]) / ((last[-1][0] - last[0][0]).total_seconds() / 3600)
                    trend = round(rate, 1)
                    problems.append(("warning", f"temperatura urcă de {TREND_MIN} min (+{fmt(rate, 'ro')} °C/h): unitatea frigorifică nu mai răcește?",
                                     f"temperature rising for {TREND_MIN} min (+{fmt(rate, 'en')} °C/h): is the reefer unit still cooling?"))
        # pozitia
        osnma = d.get("osnma")
        rep = (e.get("lat"), e.get("lon")) if e.get("lat") is not None else None
        pos_check, speed, land = "ok", None, None
        if rep:
            land = on_land(*rep)
            if trusted:
                h = (t - trusted[0]).total_seconds() / 3600
                speed = round(dist_km(trusted[1:], rep) / 1.852 / h, 1) if h > 0 else None
            why_ro, why_en = [], []
            if osnma == "fail":
                why_ro.append("OSNMA a eșuat la cutie"); why_en.append("OSNMA failed at the box")
            # „pe uscat” conteaza doar ca salt de pe mare pe uscat: containerul porneste dintr-un terminal, pe mal
            land = bool(land and trusted and on_land(trusted[1], trusted[2]) is False)
            if land:
                why_ro.append("poziția raportată e pe uscat"); why_en.append("reported position is on land")
            if speed is not None and speed > MAX_KN:
                why_ro.append(f"salt de {fmt(speed, 'ro')} noduri față de ultima poziție de încredere")
                why_en.append(f"{fmt(speed, 'en')}-knot jump from the last trusted position")
            if why_ro:
                pos_check = "untrusted"
                since = sc.iso(trusted[0])[11:16] if trusted else "–"
                problems.append(("alert", "poziția nu e de încredere: " + ", ".join(why_ro) + f"; ultima de încredere {since} UTC",
                                 "position not trustworthy: " + ", ".join(why_en) + f"; last trusted {since} UTC"))
            else:
                trusted = (t, *rep)
        else:
            pos_check = "missing"
        if door == "closed" and door_note:  # ultima: e o problema veche, de verificat la destinatie
            problems.append(("warning", *door_note))
        status = "alert" if any(p[0] == "alert" for p in problems) else "warning" if problems else "ok"
        ro = "Marfa în regulă: " if status == "ok" else ""
        en = "Cargo fine: " if status == "ok" else ""
        if status == "ok":
            ro += f"{fmt(temp, 'ro')} °C, ușa închisă, poziția autentificată"
            en += f"{fmt(temp, 'en')} °C, door closed, position authenticated"
        else:
            order = sorted(problems, key=lambda p: p[0] != "alert")
            ro, en = (_cap("; ".join(p[i] for p in order)) for i in (1, 2))
        ev = {"time": e["time"], "source": "cargo", "site": site, "status": status, "reason": ro,
              "details": {"simulated": bool(d.get("simulated")), "temperature": temp, "setpoint": SETPOINT,
                          "limit": LIMIT, "door": door, "light": light, "trend_c_per_h": trend,
                          "position_check": pos_check, "speed_kn": speed, "on_land": land,
                          "reported_position": {"lat": rep[0], "lon": rep[1]} if rep else None,
                          "trusted_position": ({"lat": trusted[1], "lon": trusted[2], "time": sc.iso(trusted[0])}
                                               if trusted else None),
                          "osnma": osnma, "kineis_counter": d.get("counter"), "kineis_time": e["time"],
                          "custody": holder, "reason_en": en}}
        if trusted:
            ev["lat"], ev["lon"] = trusted[1], trusted[2]
        out.append(ev)
    return out


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _holder(custody: list[tuple[str, str]], time: str, first: str) -> str | None:
    """Custodia la ora mesajului. Orele HH:MM sunt pe ceasul povestii, care trece de miezul noptii (ziua 1, apoi 2)."""
    if not custody:
        return None
    day0 = first[:10]
    def key(t: str) -> tuple[int, str]:
        return (0 if t[:10] == day0 else 1, t[11:16])
    cur = custody[0][1]
    start_hhmm = custody[0][0]
    for hhmm, who in custody:
        day = 0 if hhmm >= start_hhmm else 1
        if (day, hhmm) <= key(time):
            cur = who
    return cur


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--site", required=True)
    ap.add_argument("--custody", default="", help="HH:MM=cine;HH:MM=cine (pe ceasul povestii)")
    a = ap.parse_args()
    evs = check(sc.read_jsonl(a.dir / "kineis.jsonl"), a.site, parse_custody(a.custody))
    sc.write_jsonl(a.dir / "cargo.jsonl", evs, mode="w")
    st: dict[str, int] = {}
    for e in evs:
        st[e["status"]] = st.get(e["status"], 0) + 1
    print(f"  cargo site={a.site}: {len(evs)} evenimente ({', '.join(f'{k}={v}' for k, v in sorted(st.items()))})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
