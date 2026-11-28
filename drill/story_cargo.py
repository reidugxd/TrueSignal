"""Povestea 2, Ana: un container frigorific cu carne congelata [exemplu], din Constanta spre Istanbul.

Totul e SIMULAT si marcat `details.simulated: true`. Real: formatul semnat si decodorul Kineis (bridge/), regulile
din drill/cargo_check.py si verdictul (dashboard/verdict.py). Calibrare (docs/use-cases.md, docs/research/incidents.md):
  - consemn -18 °C, cresteri scurte de cel mult 3 °C in transport (Directiva 89/108/CEE); un ciclu de dezghetare
    scurt pana la ~-16 °C e normal;
  - fara alimentare, aerul din container urca ~1 °C/h (ipoteza noastra; marfa congelata are inertie mare);
    dupa reconectare, unitatea coboara ~3 °C/h (ipoteza);
  - pozitia falsificata: tiparul descris de Spire pentru primavara 2025, la est de Constanta: pozitia sare pe uscat,
    apoi se invarte in cerc (raza ~1,5 km, ipoteza noastra);
  - nava: ~14 noduri; ~190 NM pana la Bosfor.

Ceasul (UTC; T0 implicit ieri 22:00, ziua 1 -> ziua 2):
  22:00       containerul in terminal (curtea frigorifica), -18 °C, usa inchisa; un mesaj semnat la 15 min
  00:00       ciclu de dezghetare (~30 min, pana la ~-16 °C): normal
  02:40-02:52 usa se deschide 12 min in terminal, neplanificat (mesaje declansate de usa)
  05:00-05:30 incarcarea pe nava (custodia trece la transportator), plecare la 05:30
  07:00       alimentarea unitatii cade; aerul urca ~1 °C/h
  07:20..08:20 cineva injecteaza mesaje „-18 °C”: 3 cu semnatura gresita, 1 mesaj vechi retrimis
  08:00-09:45 pozitia GNSS a cutiei e falsificata: pe uscat, apoi in cerc; OSNMA esueaza (octetul semnat)
  08:00       avertizare de tendinta (5 mesaje la rand mai calde, +1 °C/h); Ana suna nava la 08:05
  08:40       echipajul gaseste unitatea deconectata si o reconecteaza; la ~09:20 e iar la -18 °C
  12:00       sfarsitul povestii (nava continua spre Istanbul)

  python3 drill/story_cargo.py --out data/events-cargo [--t0 2026-11-27T22:00:00Z]
"""

from __future__ import annotations

import argparse
import json
import math
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import cargo_check
import story_common as sc

SITE = "reefer-1"
YARD = (44.155, 28.640)  # terminalul (acelasi punct ca locul constanta-terminal)
ROUTE = [YARD, (44.09, 28.72), (43.90, 29.05), (43.30, 29.15), (42.50, 29.10), (41.25, 29.13)]  # spre Bosfor
KN = 14.0
SAIL, LOADED = 7 * 60 + 30, 7 * 60           # minute de la T0 (22:00): 05:30 plecare, 05:00 incarcare
POWER_OFF, POWER_ON = 9 * 60, 10 * 60 + 40   # 07:00, 08:40
SPOOF_FROM, SPOOF_TO = 10 * 60, 11 * 60 + 45  # 08:00 .. 09:45
SPOOF_CENTRE, SPOOF_R_KM = (44.06, 28.30), 1.5  # pe uscat, ~27 km de coasta, la vest de Eforie
DOOR_FROM, DOOR_TO = 4 * 60 + 40, 4 * 60 + 52  # 02:40 .. 02:52
DEFROST = 2 * 60                               # 00:00
FORGED = [(9 * 60 + 20, "hmac"), (9 * 60 + 35, "replay"), (9 * 60 + 50, "hmac"), (10 * 60 + 20, "hmac")]
REPLAY_OF = 6 * 60                             # mesajul real de la 04:00, capturat
END = 14 * 60                                  # 12:00
EVERY = 15
ARRIVAL = 21 * 60 + 15                         # ~19:15, pentru linia „fara TrueSignal”
STEPS = [("normal", 4 * 60 + 30), ("attack", 10 * 60 + 10), ("detect", 10 * 60 + 20), ("respond", 12 * 60 + 15)]
CUSTODY = "22:00=Constanța terminal (reefer yard) [example];05:00=Loading onto the vessel [example];05:30=Carrier, at sea [example]"
FLAT = [-18.0, -18.2, -17.9, -18.1, -18.0, -17.8, -18.1, -18.2, -17.9, -18.0]  # fluctuatia normala a unitatii


def leg_km(a, b) -> float:
    return cargo_check.dist_km(a, b)


def along(km: float) -> tuple[float, float]:
    for a, b in zip(ROUTE, ROUTE[1:]):
        L = leg_km(a, b)
        if km <= L:
            f = km / L
            return round(a[0] + f * (b[0] - a[0]), 5), round(a[1] + f * (b[1] - a[1]), 5)
        km -= L
    return ROUTE[-1]


def true_pos(m: float) -> tuple[float, float]:
    if m < SAIL:
        return YARD
    return along((m - SAIL) / 60 * KN * 1.852)


def reported_pos(m: float, i: int) -> tuple[float, float]:
    if SPOOF_FROM <= m <= SPOOF_TO:
        ang = (m - SPOOF_FROM) / 15 * 1.1  # un pas pe cerc la fiecare mesaj
        dlat = SPOOF_R_KM / 111.0 * math.cos(ang)
        dlon = SPOOF_R_KM / (111.0 * math.cos(math.radians(SPOOF_CENTRE[0]))) * math.sin(ang)
        return round(SPOOF_CENTRE[0] + dlat, 5), round(SPOOF_CENTRE[1] + dlon, 5)
    return true_pos(m)


def temperature(m: float, i: int) -> float:
    base = FLAT[i % len(FLAT)]
    if DEFROST <= m <= DEFROST + 30:  # dezghetarea: urca ~2 °C in 15 min, apoi revine
        base = {0: -16.9, 15: -16.2, 30: -17.3}[int(m - DEFROST)]
    if DOOR_FROM <= m <= DOOR_TO + 40:  # aerul cald intra pe usa, apoi unitatea il coboara
        base = {DOOR_FROM: -17.6, DOOR_FROM + 5: -16.4, DOOR_TO: -15.6, DOOR_TO + 8: -16.8, DOOR_TO + 23: -17.6,
                DOOR_TO + 38: -18.0}.get(int(m), base)
    if POWER_OFF < m <= POWER_ON:
        base = -18.0 + (m - POWER_OFF) / 60 * 1.0
    elif POWER_ON < m <= POWER_ON + 60:
        peak = -18.0 + (POWER_ON - POWER_OFF) / 60 * 1.0
        base = max(-18.0, peak - (m - POWER_ON) / 60 * 3.0)
    return round(base, 2)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--t0", default=None, help="implicit: ieri, 22:00 UTC (povestea trece in ziua urmatoare)")
    a = ap.parse_args()
    t0 = sc.parse_t(a.t0) if a.t0 else (datetime.now(timezone.utc) - timedelta(days=2)).replace(
        hour=22, minute=0, second=0, microsecond=0)
    out = a.out
    key = sc.story_key()
    attacker_key = secrets.token_bytes(32)  # atacatorul nu stie cheia cutiei
    dec = sc.new_decoder(key, out, SITE, *YARD)

    plan = [(m, "regular") for m in range(0, END + 1, EVERY)] + [(DOOR_FROM, "door"), (DOOR_TO, "door")]
    plan += [(m, kind) for m, kind in FORGED]
    plan.sort()
    counter, captured, i = 1, None, 0
    for m, kind in plan:
        t = sc.at(t0, m)
        if kind in ("regular", "door"):
            door_open = DOOR_FROM <= m < DOOR_TO
            osnma = 2 if SPOOF_FROM <= m <= SPOOF_TO else 1
            raw = sc.build(key, counter, temperature_c=temperature(m, i), humidity=88, pressure_mbar=1016,
                           light=165 if door_open else 1, sound=52 if m >= SAIL else 38, potentiometer=0, osnma=osnma)
            if m == REPLAY_OF:
                captured = raw
            sc.decode(dec, raw, t, *reported_pos(m, i))
            counter += 1
            i += 1
        elif kind == "hmac":  # „-18 °C, usa inchisa, totul normal”, semnat cu alta cheie
            raw = sc.build(attacker_key, counter, temperature_c=-18.0, humidity=88, pressure_mbar=1016, light=1,
                           sound=52, potentiometer=0, osnma=1)
            sc.decode(dec, raw, t, None, None)
        else:  # mesajul real de la 04:00, retrimis
            sc.decode(dec, captured, t, None, None)
    cargo = cargo_check.check(sc.read_jsonl(out / "kineis.jsonl"), SITE, cargo_check.parse_custody(CUSTODY))
    sc.write_jsonl(out / "cargo.jsonl", cargo, mode="w")

    route = [{"time": sc.iso(sc.at(t0, m)), "lat": p[0], "lon": p[1]}
             for m in range(SAIL, END + 1, EVERY) for p in [true_pos(m)]]
    sc.write_story(out, "cargo", t0, [(sid, sc.at(t0, m)) for sid, m in STEPS], {
        "site": SITE, "setpoint": cargo_check.SETPOINT, "limit": cargo_check.LIMIT,
        "door": [sc.iso(sc.at(t0, DOOR_FROM)), sc.iso(sc.at(t0, DOOR_TO))],
        "loaded_at": sc.iso(sc.at(t0, LOADED)), "sail_at": sc.iso(sc.at(t0, SAIL)),
        "power_off": sc.iso(sc.at(t0, POWER_OFF)), "power_on": sc.iso(sc.at(t0, POWER_ON)),
        "spoof": [sc.iso(sc.at(t0, SPOOF_FROM)), sc.iso(sc.at(t0, SPOOF_TO))],
        "spoof_centre": {"lat": SPOOF_CENTRE[0], "lon": SPOOF_CENTRE[1], "radius_km": SPOOF_R_KM},
        "call_at": sc.iso(sc.at(t0, POWER_OFF + 65)),
        "route_true": route, "coast": [{"lat": la, "lon": lo} for la, lo in cargo_check.COAST],
        "without": [{"time": sc.iso(sc.at(t0, POWER_OFF)), "temperature": -18.0},
                    {"time": sc.iso(sc.at(t0, ARRIVAL)), "temperature": round(-18.0 + (ARRIVAL - POWER_OFF) / 60, 1)}],
        "arrival": sc.iso(sc.at(t0, ARRIVAL)), "custody": CUSTODY})
    n = {p.stem: len(sc.read_jsonl(p)) for p in sorted(out.glob("*.jsonl"))}
    print(f"  cargo: {json.dumps(n)} · T0 {sc.iso(t0)} · usa {sc.iso(sc.at(t0, DOOR_FROM))[11:16]}, "
          f"alimentarea cade {sc.iso(sc.at(t0, POWER_OFF))[11:16]}, pozitia falsificata "
          f"{sc.iso(sc.at(t0, SPOOF_FROM))[11:16]}-{sc.iso(sc.at(t0, SPOOF_TO))[11:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
