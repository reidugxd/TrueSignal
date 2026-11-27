"""Mesaje EGNOS simulate, în formatul real (linii EMS L1 cu mesaje de 250 de biți și CRC-24Q corect).

    .venv/bin/python simulate.py --scenario normal --out sim/normal.ems
    .venv/bin/python simulate.py --scenario lost   --out sim/lost.ems

Fișierul începe cu `# truesignal-simulated scenario=...`; monitorul pune `"simulated": true` în evenimente.

Program pe secundă, pentru fiecare GEO: MT1 la fiecare minut (și la început), apoi ciclu de 6 s
MT2, MT3, MT4, MT6, MT63, MT2... Masca are GPS PRN 1-32 (MT2: 1-13, MT3: 14-26, MT4: 27-32), deci
fiecare UDREI se reîmprospătează în cel mult 6 s.

Scenarii:
  normal  toți sateliții GPS au UDREI între 3 și 11 (monitorizați, utilizabili).
  lost    primele 3 minute normale; între minutul 3 și 4 GEO-ul `--alarm-geo` emite MT0 („Don't use”)
          timp de 10 s; din minutul 4, sateliții GPS cu PRN par au UDREI 15 („Do Not Use”) în MT2-5 și
          MT6, iar mesajele de corecții rapide au IODF = 3 (condiție de alarmă).
Nu e un model al erorilor reale: arată doar ce face monitorul când integritatea se pierde.
"""

from __future__ import annotations

import argparse
import datetime as dt
import random
from pathlib import Path

import sbas

GPS = list(range(1, 33))


def _bits(v: int, n: int) -> list[int]:
    v &= (1 << n) - 1
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]


def mt1(iodp: int) -> list[int]:
    mask = [1 if (i + 1) in GPS else 0 for i in range(210)]
    return sbas.encode(1, mask + _bits(iodp, 2))


def mt_fc(mt: int, iodf: int, iodp: int, udrei: dict[int, int], rng: random.Random) -> list[int]:
    first = 13 * (mt - 2)
    sats = GPS[first:first + 13]
    fc, ud = [], []
    for k in range(13):
        if k < len(sats):
            fc += _bits(rng.randint(-40, 40), 12)  # ±5 m, în pași de 0,125 m
            ud += _bits(udrei[sats[k]], 4)
        else:
            fc += _bits(0, 12)
            ud += _bits(sbas.UDREI_NOT_MONITORED, 4)
    return sbas.encode(mt, _bits(iodf, 2) + _bits(iodp, 2) + fc + ud)


def mt6(iodfs: list[int], udrei: dict[int, int]) -> list[int]:
    data = sum((_bits(x, 2) for x in iodfs), [])
    for i in range(51):
        data += _bits(udrei[GPS[i]] if i < len(GPS) else sbas.UDREI_NOT_MONITORED, 4)
    return sbas.encode(6, data)


def mt_empty(mt: int) -> list[int]:
    return sbas.encode(mt, [0] * 212)


def generate(scenario: str, start: dt.datetime, minutes: int, geos: list[int], alarm_geo: int, seed: int):
    rng = random.Random(seed)
    base = {p: rng.randint(3, 11) for p in GPS}
    iodp = 1
    lines = []
    for s in range(minutes * 60):
        t = start + dt.timedelta(seconds=s)
        alarm = scenario == "lost" and s >= 240
        udrei = {p: (sbas.UDREI_DONT_USE if alarm and p % 2 == 0 else base[p]) for p in GPS}
        cyc = (s // 6) % 3  # IODF 0..2 în mod normal
        iodf = 3 if alarm else cyc
        for gi, geo in enumerate(geos):
            pre = sbas.PREAMBLES[(s + gi) % 3]
            if scenario == "lost" and geo == alarm_geo and 180 <= s < 190:
                bits = mt_empty(0)
            elif s % 60 == 0:
                bits = mt1(iodp)
            else:
                k = s % 6
                if k in (0, 5):
                    bits = mt_fc(2, iodf, iodp, udrei, rng)
                elif k == 1:
                    bits = mt_fc(3, iodf, iodp, udrei, rng)
                elif k == 2:
                    bits = mt_fc(4, iodf, iodp, udrei, rng)
                elif k == 3:
                    bits = mt6([iodf] * 4, udrei)
                else:
                    bits = mt_empty(63)
            bits = _with_preamble(bits, pre)
            lines.append(sbas.format_ems_line(geo, t, bits))
    return lines


def _with_preamble(bits: list[int], pre: int) -> list[int]:
    mt = int("".join(map(str, bits[8:14])), 2)
    return sbas.encode(mt, bits[14:226], preamble=pre)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", choices=["normal", "lost"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", help="ISO UTC, de exemplu 2026-11-28T10:00:00Z (implicit: acum minus durata)")
    ap.add_argument("--minutes", type=int, default=8)
    ap.add_argument("--geo", default="121,136", help="PRN-urile GEO simulate")
    ap.add_argument("--alarm-geo", type=int, default=136)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)
    if args.start:
        start = dt.datetime.fromisoformat(args.start.replace("Z", "+00:00"))
    else:
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        start = (now - dt.timedelta(minutes=args.minutes)).replace(second=0)
    geos = [int(x) for x in args.geo.split(",")]
    lines = generate(args.scenario, start, args.minutes, geos, args.alarm_geo, args.seed)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"# truesignal-simulated scenario={args.scenario} start={start:%Y-%m-%dT%H:%M:%SZ}\n"
                   + "\n".join(lines) + "\n")
    print(f"{len(lines)} mesaje simulate ({args.scenario}) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
