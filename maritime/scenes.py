"""Trecerile Sentinel-1 IW GRDH peste zona din gfw.py, din catalogul CDSE (OData, fără cont, fără descărcare).

    .venv/bin/python scenes.py --start 2026-11-01 --end 2026-11-23

Pentru fiecare produs spune câte colțuri ale zonei (plus centrul) cade în amprenta lui: 5/5 = scena acoperă
toată zona. Scena de referință aleasă e în README („Scena de referință”).
"""

from __future__ import annotations

import argparse
import sys

import requests

from gfw import AREA_CENTER, AREA_RING

ODATA = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"


def inside(pt, ring) -> bool:
    x, y = pt
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def coverage(footprint: dict) -> int:
    ring = footprint["coordinates"][0] if footprint["type"] == "Polygon" else footprint["coordinates"][0][0]
    pts = [tuple(p) for p in AREA_RING[:4]] + [(AREA_CENTER[1], AREA_CENTER[0])]
    return sum(inside(p, ring) for p in pts)


def search(start: str, end: str, top: int = 100) -> list[dict]:
    wkt = "POLYGON((" + ",".join(f"{lon} {lat}" for lon, lat in AREA_RING) + "))"
    flt = (f"Collection/Name eq 'SENTINEL-1' and contains(Name,'IW_GRDH') and "
           f"OData.CSC.Intersects(area=geography'SRID=4326;{wkt}') and "
           f"ContentDate/Start gt {start}T00:00:00.000Z and ContentDate/Start lt {end}T00:00:00.000Z")
    r = requests.get(ODATA, params={"$filter": flt, "$orderby": "ContentDate/Start desc", "$top": top}, timeout=60)
    r.raise_for_status()
    return r.json().get("value", [])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--all", action="store_true", help="arată și variantele _COG")
    a = ap.parse_args(argv)
    for p in search(a.start, a.end):
        if p["Name"].endswith("_COG.SAFE") and not a.all:
            continue
        print(f"{p['ContentDate']['Start'][:19]}Z  {coverage(p['GeoFootprint'])}/5  "
              f"{p['ContentLength'] / 1e9:.1f} GB  {p['Name']}  {p['Id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
