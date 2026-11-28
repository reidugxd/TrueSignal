"""Povestea 1, „noaptea lui Mihai”: parcul eolian din Dobrogea, monitorizarea orbita si timpul GPS falsificat.

Totul e SIMULAT si marcat `details.simulated: true`. Real: formatul semnat si decodorul Kineis (bridge/), regulile
de verdict si corelare (dashboard/verdict.py). Calibrare (docs/use-cases.md, docs/research/incidents.md):
  - BSI 2022: ~5.800 de turbine fara mentenanta de la distanta, au mers singure. Deci aici turbinele produc in
    continuare (~12 MW); doar operatorul nu le mai vede. Nicio avarie, nicio cifra dramatica.
  - Parcul [exemplu]: 12 turbine x 2,5 MW = 30 MW; vant de noapte ~40 % -> ~12 MW.
  - Timpul: ceasul GPS al statiei e tras lent, ~1 µs/min (rata e ipoteza noastra; tragerea lenta e aratata de
    Shepard, Humphreys si Fansler, 2012, pe PMU), pana la ~30 µs. Avertizare peste 1 µs (precizia PTP din
    IEC 61850-9-3), alerta peste 10 µs. 30 µs ~ 1 % TVE la 50 Hz (calculul nostru: 0,01 rad / (2π·50 Hz) ≈ 32 µs).

Ceasul (minute de la T0, implicit ieri 02:00 UTC):
  0..59   SCADA raporteaza la fiecare minut (12/12 turbine, ~12 MW); cutia trimite semnat la 10 min (~12 MW)
  60      legatura SCADA tace (bruiata sau taiata); cutia continua pe calea ei prin satelit
  63..93  timpul GPS al statiei e tras de la timpul Galileo autentificat (OSNMA): 0 -> 30 µs
  80      (raspuns) ceasul statiei trece pe rezerva (holdover), dupa planul de raspuns

  python3 drill/story_wind.py --out data/events-wind [--t0 2026-11-27T02:00:00Z]
"""

from __future__ import annotations

import argparse
import json
import math
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import story_common as sc

SITE = "dobrogea-wind"
LAT, LON = 44.580, 28.550
TURBINES = 12
CAP_MW = 30.0           # 12 x 2,5 MW [exemplu]
WARN_US, ALERT_US = 1.0, 10.0
SCADA_SILENT_AT = 60    # minutul de la care SCADA tace
DRAG_FROM, DRAG_RATE, END = 63, 1.0, 93  # µs/min, pana la ~30 µs
HOLDOVER_AT = 80
BOX_EVERY = 10
STEPS = [("normal", 55), ("attack", 63), ("detect", 75), ("respond", 93)]


def export_mw(m: float, rng: random.Random) -> float:
    """Puterea parcului: ~12 MW, cu variatia lenta a vantului de noapte. Turbinele merg si cand SCADA tace (BSI)."""
    return round(12.0 + 0.6 * math.sin(m / 23.0) + rng.uniform(-0.15, 0.15), 1)


def time_offset_us(m: int, rng: random.Random) -> float:
    noise = rng.uniform(-0.04, 0.04)  # un receptor de timp bun: zeci de nanosecunde
    return round(max(0, m - DRAG_FROM) * DRAG_RATE + noise, 2)


def fmt(x: float, lang: str) -> str:
    s = f"{x:.1f}" if abs(x) >= 1 else f"{x:.2f}"
    return s.replace(".", ",") if lang == "ro" else s


def galileo_event(t: datetime, m: int, off: float) -> dict:
    a = abs(off)
    status = "alert" if a > ALERT_US else "warning" if a > WARN_US else "ok"
    clock = "holdover" if m >= HOLDOVER_AT else "gps"
    ro = f"Timpul GPS al stației diferă cu {fmt(off, 'ro')} µs de timpul Galileo autentificat (OSNMA)"
    en = f"Station GPS time differs by {fmt(off, 'en')} µs from OSNMA-authenticated Galileo time"
    if status != "ok":
        ro += f"; prag {'alertă' if status == 'alert' else 'avertizare'} {fmt(ALERT_US if status == 'alert' else WARN_US, 'ro')} µs"
        en += f"; {'alert' if status == 'alert' else 'warning'} threshold {fmt(ALERT_US if status == 'alert' else WARN_US, 'en')} µs"
    if clock == "holdover":
        ro += "; ceasul stației e pe rezervă (holdover)"
        en += "; station clock on holdover"
    return {"time": sc.iso(t), "source": "galileo", "site": SITE, "status": status, "reason": ro, "lat": LAT, "lon": LON,
            "details": {"simulated": True, "check": "time", "gps_minus_galileo_us": off, "warn_us": WARN_US,
                        "alert_us": ALERT_US, "osnma": "ok", "station_clock": clock,
                        "sensor": "GNSS integrity sensor at the substation (not built yet; simulated)",
                        "reason_en": en}}


def scada_event(t: datetime, mw: float, box_mw: float | None) -> dict:
    diff = round(100 * abs(mw - box_mw) / box_mw, 1) if box_mw else None
    status = "alert" if diff is not None and diff > 20 else "ok"
    ro = f"SCADA raportează: {TURBINES}/{TURBINES} turbine, {fmt(mw, 'ro')} MW"
    en = f"SCADA reports: {TURBINES}/{TURBINES} turbines, {fmt(mw, 'en')} MW"
    if box_mw is not None:
        ro += f"; cutia semnată: {fmt(box_mw, 'ro')} MW"
        en += f"; signed box: {fmt(box_mw, 'en')} MW"
    if status == "alert":
        ro += f"; diferență {fmt(diff, 'ro')} %: SCADA contrazice cutia"
        en += f"; {fmt(diff, 'en')} % apart: SCADA contradicts the box"
    return {"time": sc.iso(t), "source": "scada", "site": SITE, "status": status, "reason": ro, "lat": LAT, "lon": LON,
            "details": {"simulated": True, "link": "reporting", "turbines_reporting": TURBINES,
                        "turbines_total": TURBINES, "export_mw": mw, "box_export_mw": box_mw, "difference_pct": diff,
                        "reason_en": en}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--t0", default=None, help="implicit: ieri, 02:00 UTC")
    a = ap.parse_args()
    t0 = sc.parse_t(a.t0) if a.t0 else (datetime.now(timezone.utc) - timedelta(days=1)).replace(
        hour=2, minute=0, second=0, microsecond=0)
    out = a.out
    rng = random.Random(20220224)  # repetabil
    key = sc.story_key()
    dec = sc.new_decoder(key, out, SITE, LAT, LON)

    # cutia de teren: la 10 minute, puterea exportata citita de la contorul statiei (in v1: campul potentiometru)
    counter, box = 1, {}
    for m in range(0, END + 1, BOX_EVERY):
        mw = export_mw(m, rng)
        raw = sc.build(key, counter, temperature_c=6.5, humidity=81, pressure_mbar=1017, light=3, sound=41,
                       potentiometer=round(mw / CAP_MW * 255))
        sc.decode(dec, raw, sc.at(t0, m))
        box[m] = round(round(mw / CAP_MW * 255) / 255 * CAP_MW, 1)
        counter += 1
    # puterea in clar, langa valoarea bruta: campul potentiometru al formatului v1 tine locul puterii in demo
    kin = sc.read_jsonl(out / "kineis.jsonl")
    for e in kin:
        d = e["details"]
        if d.get("potentiometer") is not None:
            d["export_mw"] = round(d["potentiometer"] / 255 * CAP_MW, 1)
            d["stands_for"] = {"potentiometer": f"export power at the substation meter, share of {CAP_MW:g} MW (demo)"}
    sc.write_jsonl(out / "kineis.jsonl", kin, mode="w")

    # SCADA: un minut intre rapoarte, pana tace; compara cu ultima valoare semnata a cutiei
    scada = []
    for m in range(0, SCADA_SILENT_AT):
        last_box = box[max(k for k in box if k <= m)]
        scada.append(scada_event(sc.at(t0, m), export_mw(m, rng), last_box))
    sc.write_jsonl(out / "scada.jsonl", scada)

    # senzorul GNSS de integritate de la statie: timpul GPS fata de timpul Galileo autentificat, la fiecare minut
    sc.write_jsonl(out / "galileo.jsonl", [galileo_event(sc.at(t0, m), m, time_offset_us(m, rng)) for m in range(0, END + 1)])

    sc.write_story(out, "wind", t0, [(sid, sc.at(t0, m)) for sid, m in STEPS], {
        "site": SITE, "scada_silent_at": sc.iso(sc.at(t0, SCADA_SILENT_AT)),
        "drag_from": sc.iso(sc.at(t0, DRAG_FROM)), "holdover_at": sc.iso(sc.at(t0, HOLDOVER_AT)),
        "capacity_mw": CAP_MW, "turbines": TURBINES, "warn_us": WARN_US, "alert_us": ALERT_US})
    n = {p.stem: len(sc.read_jsonl(p)) for p in sorted(out.glob("*.jsonl"))}
    print(f"  wind: {json.dumps(n)} · T0 {sc.iso(t0)} · SCADA tace la {sc.iso(sc.at(t0, SCADA_SILENT_AT))[11:16]}, "
          f"timpul tras de la {sc.iso(sc.at(t0, DRAG_FROM))[11:16]} ({DRAG_RATE:g} µs/min, pana la "
          f"{(END - DRAG_FROM) * DRAG_RATE:g} µs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
