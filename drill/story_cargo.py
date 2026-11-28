"""Povestea 2, Ana: graul ei e furat pe mare, de la nava la nava, cu AIS oprit si apoi falsificat si cu bruiaj GNSS.

Totul e SIMULAT si marcat `details.simulated: true`. Real: formatul semnat si decodorul Kineis (bridge/), regulile
din drill/cargo_check.py si verdictul (dashboard/verdict.py).

Calibrare (docs/research/use-case-options.md, fisele a si g; docs/jamming-faq.md):
  - tiparul documentat in Marea Neagra, 2022-2024: cereale mutate cu AIS oprit si transbordate pe mare, de la nava la
    nava, cu nave dotate cu macara (Windward, iunie 2022; Lloyd's List; WSJ; AP/FRONTLINE, nava Laodicea). Acolo,
    langa Kerci; aici, mutat in larg de Constanta [exemplu];
  - AIS falsificat (nava pare pe ruta) e documentat mai ales la petrol, in afara Marii Negre: aici e combinat cu
    AIS oprit, la cererea utilizatorului;
  - bruiajul GNSS de la bord: C/N0 cade de la ~42-46 dB-Hz la ~8-12, indicatorul de bruiaj de la ~15 la ~220/255,
    receptorul pierde fixul [ipoteza, ordine de marime dupa docs/jamming-faq.md];
  - Kineis: mesajul pleaca la trecerea satelitului; aici o trecere la 15 min (:08, :23, :38, :53), deci alarma
    bruiajului de la 23:10 ajunge la 23:23 [ipoteza; revizita ~15 min dintr-o sursa secundara, neconfirmata];
  - nava: vrachier handysize, 30.000 t de grau [exemplu], 12 noduri; se fura 3.000 t in ~5 h cu macaralele [ipoteza];
  - Sentinel-1: trecerea de dimineata ~04:25 ora Romaniei [exemplu] vede doua nave alaturate fara AIS potrivit; datele GFW apar abia
    dupa 3-5 zile (`details.available_at`), deci sunt dovada intarziata, nu alarma.

Ceasul (ORA ROMANIEI, cum o arata dashboard-ul; T0 implicit acum doua zile, 18:00 ora Romaniei = 16:00 UTC iarna):
  18:00       nava pleaca din Constanta spre Bosfor; trapele sunt sigilate de inspector; cutia pe capacul magaziei 3
  19:30       nava paraseste ruta planificata spre est
  21:41       ajunge la punctul de intalnire, ~40 NM est de Constanta, si sta
  22:40-23:05 AIS oprit; de la 23:05 AIS falsificat: nava „continua” pe ruta spre sud
  23:10-05:00 bruiaj GNSS la bord; cutia pierde fixul (ultimul fix autentificat: 23:08)
  23:30-04:45 o nava cu macara, fara AIS, langa ea
  23:40-04:40 trapa magaziei 3 deschisa (vazuta de un contact magnetic pe capac [ipoteza, senzor v2]); ~3.000 t
              transbordate
  05:10       nava pleaca spre ruta; 05:30 AIS-ul revine adevarat
  06:08       sfarsitul povestii

  python3 drill/story_cargo.py --out data/events-cargo [--t0 2026-11-26T16:00:00Z]   (--t0 in UTC)
"""

from __future__ import annotations

import argparse
import json
import math
import random
from datetime import timedelta
from pathlib import Path

import cargo_check
import story_common as sc

SITE = "cargo-1"
BERTH = (44.155, 28.640)  # danele de cereale din Constanta (acelasi punct ca locul constanta-terminal)
ROUTE = [BERTH, (44.09, 28.72), (43.90, 29.05), (43.30, 29.15), (42.50, 29.10), (41.25, 29.13)]  # spre Bosfor
MEET = (44.05, 29.55)  # ~40 NM est de Constanta, in ZEE romana [exemplu]
KN = 12.0
DIVERT, AIS_OFF, AIS_SPOOF, JAM_ON, HATCH_OPEN = 90, 280, 305, 310, 340  # minute de la T0 (18:00)
CRANE_ON, S1_PASS, HATCH_CLOSE, CRANE_OFF, JAM_OFF, LEAVE, AIS_TRUE, END = 330, 625, 640, 645, 660, 670, 690, 728
CALL, COAST_GUARD = 358, 370  # Ana anunta navlositorul si asiguratorul; apoi Garda de Coasta [exemplu]
PASSES = (8, 23, 38, 53)      # minutele trecerilor Kineis in fiecare ora [ipoteza]
STEPS = [("normal", 83), ("attack", 330), ("detect", 355), ("respond", END)]
CUSTODY = "18:00=Carrier: bulk carrier MV [example], hatches sealed by the surveyor"
TONS, TOTAL_T = 3000, 30000


def along(km: float, route=ROUTE) -> tuple[float, float]:
    for a, b in zip(route, route[1:]):
        L = cargo_check.dist_km(a, b)
        if km <= L:
            f = km / L
            return round(a[0] + f * (b[0] - a[0]), 5), round(a[1] + f * (b[1] - a[1]), 5)
        km -= L
    return route[-1]


def planned(m: float) -> tuple[float, float]:
    """Unde ar fi nava pe ruta planificata (si unde o arata AIS-ul falsificat)."""
    return along(m / 60 * KN * 1.852)


DIVERT_AT = planned(DIVERT)
ARRIVE = DIVERT + cargo_check.dist_km(DIVERT_AT, MEET) / (KN * 1.852) * 60


def true_pos(m: float, rng: random.Random) -> tuple[float, float]:
    if m <= DIVERT:
        return planned(m)
    if m < ARRIVE:
        f = (m - DIVERT) / (ARRIVE - DIVERT)
        return round(DIVERT_AT[0] + f * (MEET[0] - DIVERT_AT[0]), 5), round(DIVERT_AT[1] + f * (MEET[1] - DIVERT_AT[1]), 5)
    if m < LEAVE:  # sta, cu o deriva mica
        return round(MEET[0] + rng.uniform(-0.004, 0.004), 5), round(MEET[1] + rng.uniform(-0.005, 0.005), 5)
    back = (m - LEAVE) / 60 * KN * 1.852  # inapoi spre ruta, spre sud-vest
    tgt = (43.30, 29.15)
    L = cargo_check.dist_km(MEET, tgt)
    f = min(back / L, 1.0)
    return round(MEET[0] + f * (tgt[0] - MEET[0]), 5), round(MEET[1] + f * (tgt[1] - MEET[1]), 5)


def ais_track(rng: random.Random) -> list[dict]:
    out = []
    for m in range(0, END + 1, 5):
        if AIS_OFF <= m < AIS_SPOOF:
            continue
        if AIS_SPOOF <= m < AIS_TRUE:
            p, st = planned(m), "spoofed"
        else:
            p, st = true_pos(m, rng), "true"
        out.append({"time": None, "m": m, "lat": p[0], "lon": p[1], "truth": st})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--t0", default=None, help="in UTC; implicit: acum doua zile, 18:00 ora Romaniei (povestea trece in ziua urmatoare)")
    a = ap.parse_args()
    t0 = sc.parse_t(a.t0) if a.t0 else sc.local_t0(2, 18)
    out = a.out
    rng = random.Random(2022)
    key = sc.story_key()
    dec = sc.new_decoder(key, out, SITE, *BERTH)

    ais = ais_track(random.Random(7))
    for x in ais:
        x["time"] = sc.iso(sc.at(t0, x["m"]))

    counter = 1
    for m in [h * 60 + p - 18 * 60 for h in range(18, 31) for p in PASSES]:
        if m < 0 or m > END:
            continue
        jam = JAM_ON <= m < JAM_OFF
        opened = HATCH_OPEN <= m < HATCH_CLOSE
        p = true_pos(m, rng)
        raw = sc.build(key, counter, temperature_c=round(9.0 + rng.uniform(-0.3, 0.3), 1), humidity=78,
                       pressure_mbar=1016, light=rng.randint(95, 140) if opened else rng.randint(0, 3),
                       sound=rng.randint(205, 235) if jam else rng.randint(10, 25),
                       potentiometer=rng.randint(8, 12) if jam else rng.randint(42, 46), osnma=0 if jam else 1)
        if jam:  # fara fix: cutia nu are pozitie
            dec.lat = dec.lon = None
            sc.decode(dec, raw, sc.at(t0, m))
        else:
            sc.decode(dec, raw, sc.at(t0, m), *p)
        counter += 1
    # campurile v1 care tin locul masuratorilor marfii in demo (ca puterea la parcul eolian)
    kin = sc.read_jsonl(out / "kineis.jsonl")
    for e in kin:
        # [ipoteza, v2] trapa se deschide noaptea (23:40): un senzor de lumina n-ar vedea-o fara reflectoarele de
        # punte, deci `light` tine locul unui contact magnetic (reed) pe capacul trapei: 0-3 inchis, 95-140 deschis
        e["details"]["stands_for"] = {"light": "hatch cover contact sensor (magnetic/reed, hypothetical v2 sensor): "
                                               "low = closed, > 40 = open; a light sensor would only see a night "
                                               "opening under deck floodlights",
                                      "sound": "GNSS jamming indicator 0-255 (like u-blox jamInd)",
                                      "potentiometer": "mean GNSS C/N0, dB-Hz", "temperature": "air in the hold, °C"}
    sc.write_jsonl(out / "kineis.jsonl", kin, mode="w")

    ais_in = [{"time": x["time"], "lat": x["lat"], "lon": x["lon"]} for x in ais]
    cargo = cargo_check.check(kin, SITE, cargo_check.parse_custody(CUSTODY), ais=ais_in, route=ROUTE)
    sc.write_jsonl(out / "cargo.jsonl", cargo, mode="w")

    # Sentinel-1 (trecerea de dimineata): doua nave alaturate fara AIS potrivit, la punctul de intalnire.
    # GFW le publica dupa 3-5 zile: `available_at` (pagina /story nu le arata inainte; dashboard-ul complet da tot dosarul).
    pass_t = sc.at(t0, S1_PASS)
    s1 = {"time": sc.iso(pass_t), "source": "maritime", "site": SITE, "status": "warning",
          "reason": "Sentinel-1: 2 nave detectate de radar, niciuna cu AIS potrivit, la ultima poziție autentificată a mărfii",
          "lat": MEET[0], "lon": MEET[1],
          "details": {"simulated": True, "method": "gfw", "pass_time": sc.iso(pass_t), "detections": 2, "with_ais": 0,
                      "without_ais": 2, "available_at": sc.iso(pass_t + timedelta(days=4)),
                      "without_ais_positions": [{"lat": MEET[0] + 0.002, "lon": MEET[1] - 0.003, "detections": 1},
                                                {"lat": MEET[0] - 0.001, "lon": MEET[1] + 0.003, "detections": 1}],
                      "reason_en": "Sentinel-1: 2 vessels detected by radar, none with matching AIS, at the cargo's last authenticated position",
                      "note": "simulated GFW-style detection; published 3-5 days after the pass"}}
    sc.write_jsonl(out / "maritime.jsonl", [s1], mode="w")

    at = lambda m: sc.iso(sc.at(t0, m))  # noqa: E731
    sc.write_story(out, "cargo", t0, [(sid, sc.at(t0, m)) for sid, m in STEPS], {
        "site": SITE, "route_planned": [{"lat": la, "lon": lo} for la, lo in ROUTE],
        "meet": {"lat": MEET[0], "lon": MEET[1]}, "divert_at": at(DIVERT), "arrive_at": at(round(ARRIVE)),
        "ais": ais, "ais_off": [at(AIS_OFF), at(AIS_SPOOF)], "ais_spoof": [at(AIS_SPOOF), at(AIS_TRUE)],
        "jam": [at(JAM_ON), at(JAM_OFF)], "hatch": [at(HATCH_OPEN), at(HATCH_CLOSE)],
        "crane": [at(CRANE_ON), at(CRANE_OFF)], "s1_pass": at(S1_PASS), "s1_available": s1["details"]["available_at"],
        "call_at": at(CALL), "coast_guard_at": at(COAST_GUARD), "leave_at": at(LEAVE),
        "tons": TONS, "total_t": TOTAL_T, "eur_per_t": [200, 230], "passes_min": list(PASSES),
        "coast": [{"lat": la, "lon": lo} for la, lo in cargo_check.COAST], "custody": CUSTODY})
    n = {p.stem: len(sc.read_jsonl(p)) for p in sorted(out.glob("*.jsonl"))}
    hm = lambda m: sc.local(at(m))  # noqa: E731  (ora Romaniei)
    print(f"  cargo: {json.dumps(n)} · T0 {sc.iso(t0)} · ora Romaniei: deviere {hm(DIVERT)}, AIS oprit {hm(AIS_OFF)}, "
          f"falsificat {hm(AIS_SPOOF)}-{hm(AIS_TRUE)}, bruiaj {hm(JAM_ON)}-{hm(JAM_OFF)}, "
          f"trapa {hm(HATCH_OPEN)}-{hm(HATCH_CLOSE)}, Sentinel-1 {hm(S1_PASS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
