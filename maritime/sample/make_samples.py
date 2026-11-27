"""Generează sample/normal.json și sample/dark.json: răspunsuri 4Wings SIMULATE, în forma răspunsului real GFW v3 (verificat pe 27.11.2026).

    ../.venv/bin/python make_samples.py   (din maritime/sample) sau  .venv/bin/python sample/make_samples.py

Navele (poziții, pavilioane) sunt inventate. Orele urmează tiparul real de treceri Sentinel-1 peste
Constanța (≈ 04:12 UTC descendent, ≈ 15:59 UTC ascendent, la 6 zile), dar zilele sunt alese de noi.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = "public-global-sar-presence:v5.0"  # cheia din răspunsul real, 27.11.2026
INTERVAL = ["2026-11-08", "2026-11-22"]


def vessel(i, date, lat, lon, vtype="CARGO", flag="MLT"):
    # Forma rândului real cu group-by=FLAG: fără identitate, doar pavilionul și numărul de nave din celulă.
    # `i` și `vtype` rămân doar ca să fie lizibil scriptul.
    return {"date": date, "detections": 1, "flag": flag, "lat": lat, "lon": lon, "vesselIDs": 1}


def dark(date, lat, lon):
    # Detecție fără potrivire AIS: fără câmpuri de identitate.
    return {"date": date, "detections": 1, "flag": "", "lat": lat, "lon": lon, "vesselIDs": 1}


def response(rows):
    return {"total": 1, "limit": None, "offset": None, "nextOffset": None, "metadata": {}, "entries": [{KEY: rows}]}


def meta(scenario, note):
    return {"simulated": True, "scenario": scenario, "interval": INTERVAL,
            "format": "GFW API v3 4Wings report, format=JSON, group-by=FLAG, temporal-resolution=HOURLY, "
                      "spatial-resolution=HIGH; o cerere cu filters[0]=matched='true', una cu matched='false'",
            "note": note}


p1, p2 = "2026-11-16 04:00", "2026-11-19 15:00"  # formatul real la HOURLY
matched_p1 = [vessel(1, p1, 44.12, 28.78), vessel(2, p1, 44.14, 28.82, "TANKER", "LBR"),
              vessel(3, p1, 44.09, 28.86), vessel(4, p1, 44.17, 28.74, "CARGO", "PAN")]
matched_p2 = [vessel(1, p2, 44.12, 28.79), vessel(5, p2, 44.06, 28.84, "TANKER", "MHL"),
              vessel(6, p2, 44.15, 28.90, "CARGO", "TUR")]

normal = {"_truesignal": meta("normal", "toate navele detectate au AIS -> ok la fiecare trecere"),
          "matched=true": response(matched_p1 + matched_p2), "matched=false": response([])}
dark_ = {"_truesignal": meta("dark", "a doua trecere are 2 nave fără AIS în radă -> warning"),
         "matched=true": response(matched_p1 + matched_p2),
         "matched=false": response([dark(p2, 44.10, 28.88), dark(p2, 44.03, 28.95)])}

for name, obj in (("normal", normal), ("dark", dark_)):
    (HERE / f"{name}.json").write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    print(f"scris {name}.json")
