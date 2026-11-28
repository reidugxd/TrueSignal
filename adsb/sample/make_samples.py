"""Regenerează răspunsurile de probă SIMULATE: .venv/bin/python sample/make_samples.py

Avioanele sunt inventate (hex `5e0xxx`, zboruri `SIMxxx`); forma urmează răspunsul real adsb.lol `/v2/point`
și produsul NOAA `noaa-planetary-k-index.json` (listă de obiecte), văzute pe 28.11.2026.
"""

import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = (44.155, 28.640)


def ac(i, lat, lon, nic, nacp, alt=34000, typ="adsb_icao", seen_pos=0.4, sil=3, **extra):
    a = {"hex": f"5e0{i:03x}", "type": typ, "flight": f"SIM{i:03d}  ", "alt_baro": alt, "lat": round(lat, 5),
         "lon": round(lon, 5), "seen_pos": seen_pos, "version": 2, "sil": sil, "sil_type": "perhour", **extra}
    if nic is not None:
        a["nic"] = nic
    if nacp is not None:
        a["nac_p"] = nacp
    return a


def make(name, degraded_east: int, kp: float):
    rnd = random.Random(name)
    acs = []
    for i in range(18):
        lat = SITE[0] + rnd.uniform(-1.8, 1.8)
        lon = SITE[1] + rnd.uniform(-2.3, 2.3)
        acs.append(ac(i + 1, lat, lon, 8, rnd.choice([9, 9, 10, 11]), alt=rnd.choice([28000, 34000, 38000])))
    # un avion MLAT, fără integritate proprie
    acs.append(ac(30, SITE[0] + 0.6, SITE[1] - 1.1, None, None, alt=5000, typ="mlat"))
    if name == "normal":
        # un avion cu NIC 0 și SIL 0 (sursă GNSS necalificată): exclus, nu ridică zona
        acs.append(ac(31, SITE[0] - 0.9, SITE[1] - 1.5, 0, 8, sil=0))
    for k in range(degraded_east):
        # grup degradat deasupra mării, la est de Constanța
        lat, lon = SITE[0] + rnd.uniform(-0.8, 0.8), SITE[1] + rnd.uniform(0.8, 2.2)
        # la primele 4, readsb a văzut GPS bun până acum 10 min, cu 0,4° mai la vest (gpsOkBefore/Lat/Lon)
        gok = {"gpsOkBefore": 1795855729.5 - 600, "gpsOkLat": round(lat, 4), "gpsOkLon": round(lon - 0.4, 4)} if k < 4 else {}
        acs.append(ac(40 + k, lat, lon, 0, 0, **gok))
    now_ms = 1795855729501
    point = {"ac": acs, "msg": "No error", "now": now_ms, "total": len(acs), "ctime": now_ms, "ptime": 1}
    kp_rows = [{"time_tag": f"2026-11-28T{h:02d}:00:00", "Kp": v, "a_running": 7, "station_count": 8}
               for h, v in ((0, 1.67), (3, 2.0), (6, kp))]
    return {"_truesignal": {"simulated": True, "note": "răspuns de probă inventat, nu date reale"},
            "point": point, "kp": kp_rows}


if __name__ == "__main__":
    for name, deg, kp in (("normal", 0, 2.33), ("jammed", 8, 2.67)):
        (HERE / f"{name}.json").write_text(json.dumps(make(name, deg, kp), indent=1) + "\n", encoding="utf-8")
        print("scris", name)
