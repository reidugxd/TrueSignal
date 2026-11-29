"""Integritatea unui produs Copernicus (CDSE): catalog OData + Traceability semnat.

Comenzi:
  search                  produse Sentinel-2 L1C mici, online
  meta NAME               ia (anonim) catalogul si urma CREATE, le salveaza in downloads/
  download NAME           descarca .SAFE.zip (cere CDSE_USERNAME/CDSE_PASSWORD in .env)
  tamper ZIP [--file B04] copie cu un octet schimbat intr-un fisier de banda
  verify ZIP [--name NAME] verifica si scrie un eveniment in data/events/copernicus.jsonl

NAME e numele produsului, cu sau fara .SAFE / .SAFE.zip.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import blake3
import requests
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DOWNLOADS = HERE / "downloads"
EVENTS = REPO / "data" / "events" / "copernicus.jsonl"

CATALOG = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
DOWNLOAD = "https://download.dataspace.copernicus.eu/odata/v1/Products({id})/$value"
TRACE = "https://trace.dataspace.copernicus.eu/api/v1/traces/name/{name}"
TOKEN = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
TRACE_CERT_CN = "trace.dataspace.copernicus.eu"
# Cheile publice (SHA-256 peste SubjectPublicKeyInfo DER) acceptate pentru semnaturile Traceability (C5).
# Lantul pana la CA nu e verificat (urma contine doar certificatul final), deci fixam cheia: un
# certificat autosemnat cu CN-ul corect nu mai trece. Cand CDSE schimba certificatul, semnatura
# valida cu o cheie noua da `warning`; dupa verificare manuala (`meta`, issuer, perioada) se adauga aici.
TRACE_KEY_PINS = {
    # CN=trace.dataspace.copernicus.eu, emis de GeoTrust TLS RSA CA G1, valid 2025-12-19 .. 2026-12-30
    "84b646237ddc710cde9ce0a6c41a6bc1b1e931222726858a5a7d97864c6dfec7",
}
CDSE_DOMAIN = "dataspace.copernicus.eu"
TIMEOUT = 60
ATTEMPTS = 3  # incercari de descarcare


def base_name(name: str) -> str:
    """S2..._xxx.SAFE.zip / .SAFE / fara sufix -> S2..._xxx.SAFE"""
    name = Path(name).name
    for suf in (".zip", ".SAFE"):
        if name.endswith(suf):
            name = name[: -len(suf)]
    if name.endswith(".tampered"):
        name = name[: -len(".tampered")]
    return name + ".SAFE"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- metadate

class NotInCatalog(LookupError):
    def __init__(self, safe: str):
        super().__init__(f"produsul {safe} nu e in catalog")
        self.safe = safe


def fetch_catalog(safe: str) -> dict:
    r = requests.get(CATALOG, params={"$filter": f"Name eq '{safe}'", "$expand": "Attributes"}, timeout=TIMEOUT)
    r.raise_for_status()
    vals = r.json().get("value", [])
    if not vals:
        raise NotInCatalog(safe)
    return vals[0]


def fetch_trace(safe: str) -> list:
    r = requests.get(TRACE.format(name=safe + ".zip"), headers={"accept": "application/json"}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def meta_path(safe: str) -> Path:
    return DOWNLOADS / f"{safe}.meta.json"


def get_meta(safe: str, offline_ok: bool = True) -> tuple[dict, list, str]:
    """Catalog + urme, online; daca reteaua cade, din cache (si se spune asta)."""
    try:
        cat, trace = fetch_catalog(safe), fetch_trace(safe)
        DOWNLOADS.mkdir(exist_ok=True)
        meta_path(safe).write_text(json.dumps({"catalog": cat, "trace": trace, "fetched": now_iso()}, indent=1))
        return cat, trace, "online"
    except (requests.RequestException, LookupError) as e:
        p = meta_path(safe)
        if offline_ok and p.exists():
            m = json.loads(p.read_text())
            print(f"[warn] metadate online indisponibile ({e}); folosesc cache din {m['fetched']}", file=sys.stderr)
            return m["catalog"], m["trace"], f"cache {m['fetched']}"
        raise


# ---------------------------------------------------------------- verificari

def file_hashes(path: Path) -> tuple[str, str]:
    # MD5 doar ca a doua comparatie cu catalogul; verificarea principala e BLAKE3 + urma semnata (C8).
    b3, md5 = blake3.blake3(), hashlib.md5(usedforsecurity=False)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            b3.update(chunk)
            md5.update(chunk)
    return b3.hexdigest(), md5.hexdigest()


def spki_sha256(cert: x509.Certificate) -> str:
    der = cert.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(der).hexdigest()


def verify_trace_signature(tr: dict) -> tuple[bool, str, dict, str]:
    """RSA-SHA256 (PKCS#1 v1.5) peste signature.message, cu certificatul din urma.

    La fel ca trace-cli (signature.go): semnatura + certificat valid la momentul semnarii.
    In plus verificam ca certificatul e emis pentru trace.dataspace.copernicus.eu.
    Lantul de certificate pana la o radacina de incredere NU e verificat; in locul lui, apelantul
    compara info["cert_key_pinned"] cu TRACE_KEY_PINS (C5).
    Al patrulea element e motivul in engleza (details.reason_en).
    """
    try:
        return _verify_trace_signature(tr)
    except (KeyError, ValueError, TypeError, AttributeError) as e:
        # urma malformata (camp lipsa, base64/x509 stricat, timestamp ilizibil): nu se verifica, nu crapa
        return (False, f"urma malformata: {type(e).__name__}", {}, f"malformed trace: {type(e).__name__}")


def _verify_trace_signature(tr: dict) -> tuple[bool, str, dict, str]:
    sig = tr.get("signature") or {}
    if sig.get("algorithm") != "RSA-SHA256":
        return (False, f"algoritm de semnatura necunoscut: {sig.get('algorithm')}", {},
                f"unknown signature algorithm: {sig.get('algorithm')}")
    cert = x509.load_der_x509_certificate(base64.b64decode(sig["certificate"]))
    cn = cert.subject.get_attributes_for_oid(x509.NameOID.COMMON_NAME)
    cn = cn[0].value if cn else ""
    info = {"cert_cn": cn, "cert_issuer": cert.issuer.rfc4514_string(),
            "cert_not_after": cert.not_valid_after_utc.isoformat(),
            "cert_key_sha256": spki_sha256(cert)}
    info["cert_key_pinned"] = info["cert_key_sha256"] in TRACE_KEY_PINS
    ts = datetime.fromisoformat(tr["timestamp"].replace("Z", "+00:00"))
    if not (cert.not_valid_before_utc <= ts <= cert.not_valid_after_utc):
        return (False, "certificatul nu era valid la momentul semnarii", info,
                "certificate was not valid at signing time")
    if cn != TRACE_CERT_CN:
        return (False, f"certificat emis pentru {cn!r}, nu {TRACE_CERT_CN}", info,
                f"certificate issued for {cn!r}, not {TRACE_CERT_CN}")
    try:
        cert.public_key().verify(base64.b64decode(sig["signature"]), sig["message"].encode(),
                                 padding.PKCS1v15(), hashes.SHA256())
    except InvalidSignature:
        return False, "semnatura urmei nu se verifica", info, "trace signature does not verify"
    return True, "semnatura valida", info, "valid signature"


# Locurile monitorizate (copie din dashboard/verdict.py SITE_INFO; nu importam dashboard/). Evenimentul primeste
# `site` doar daca amprenta produsului acopera terminalul din port; altfel e global (`contracts/README.md`).
SITE_FOOTPRINT = ("constanta-terminal", 44.155, 28.640)


def _rings(fp: dict) -> list:
    if not isinstance(fp, dict):
        return []
    if fp.get("type") == "Polygon":
        return [fp["coordinates"][0]]
    if fp.get("type") == "MultiPolygon":
        return [poly[0] for poly in fp["coordinates"]]
    return []


def footprint_covers(cat: dict, lat: float, lon: float) -> bool:
    """Punctul (lat, lon) e in amprenta GeoFootprint a produsului (ray casting, coordonate [lon, lat])."""
    try:
        for ring in _rings(cat.get("GeoFootprint")):
            inside = False
            for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
                if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                    inside = not inside
            if inside:
                return True
    except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError):
        return False
    return False


def verify(zip_path: Path, safe: str) -> dict:
    try:
        return _verify(zip_path, safe)
    except (KeyError, ValueError, TypeError, AttributeError, zipfile.BadZipFile, OSError) as e:
        # intrare malformata sau ilizibila: eveniment cu motivul, nu traceback (si nu tacere 6 ore in live.sh)
        details = {"product": safe, "file": zip_path.name, "error": f"{type(e).__name__}: {e}"[:300]}
        if isinstance(e, OSError) and not isinstance(e, zipfile.BadZipFile):
            return event("unknown", f"arhiva ilizibila: {type(e).__name__}", None, None, details,
                         f"archive unreadable: {type(e).__name__}")
        return event("alert", f"urma sau arhiva malformata: {type(e).__name__}", None, None, details,
                     f"malformed trace or archive: {type(e).__name__}")


def _verify(zip_path: Path, safe: str) -> dict:
    lat = lon = None
    details: dict = {"product": safe, "file": zip_path.name}
    if ".tampered." in zip_path.name:
        # copie facuta de `tamper` (atac pus in scena): datele sunt simulate (`contracts/README.md`)
        details["simulated"] = True
    # fiecare motiv e o pereche (romana, engleza): reason si details.reason_en
    problems: list[tuple[str, str]] = []   # -> alert
    gaps: list[tuple[str, str]] = []       # -> unknown
    doubts: list[tuple[str, str]] = []     # -> cel mult warning (C5)

    try:
        cat, traces, src = get_meta(safe)
    except Exception as e:  # noqa: BLE001
        detail_en = f"product {e.safe} not in catalogue" if isinstance(e, NotInCatalog) else str(e)
        return event("unknown", f"metadate indisponibile: {e}", None, None, details,
                     f"metadata unavailable: {detail_en}")
    details["metadata_source"] = src
    if src != "online":
        # downloads/*.meta.json nu e protejat: din cache rezultatul nu poate fi mai bun de warning (C5)
        doubts.append((f"metadate din cache local, nu online ({src})",
                       f"metadata from local cache, not online ({src})"))
    lat, lon = centroid(cat)
    site = SITE_FOOTPRINT[0] if footprint_covers(cat, SITE_FOOTPRINT[1], SITE_FOOTPRINT[2]) else None
    details["covers_site"] = site

    # 1. Suma de control din catalog, peste .SAFE.zip ca intreg
    b3, md5 = file_hashes(zip_path)
    details["blake3"] = b3
    sums = {c.get("Algorithm"): c.get("Value") for c in cat.get("Checksum") or []}
    checks = {}
    if sums.get("BLAKE3"):
        checks["catalog_blake3"] = sums["BLAKE3"] == b3
    if sums.get("MD5"):
        checks["catalog_md5"] = sums["MD5"] == md5
    if not checks:
        gaps.append(("catalogul nu are suma de control", "catalogue has no checksum"))
    elif not all(checks.values()):
        problems.append(("suma de control a arhivei difera de catalog", "archive checksum differs from catalogue"))

    # 2. Urma CREATE semnata
    create = [t for t in traces if t.get("event") == "CREATE"]
    signed = None
    if not create:
        gaps.append(("nu exista urma CREATE in Traceability", "no CREATE trace in Traceability"))
    else:
        tr = create[0]
        ok, why, info, why_en = verify_trace_signature(tr)
        details.update(info)
        checks["trace_signature"] = ok
        if not ok:
            problems.append((why, why_en))
        else:
            if not info.get("cert_key_pinned"):
                doubts.append(("urma e semnata cu o cheie necunoscuta (nu e in TRACE_KEY_PINS)",
                               "trace is signed with an unknown key (not in TRACE_KEY_PINS)"))
            signed = json.loads(tr["signature"]["message"])  # folosim DOAR continutul semnat
            if not isinstance(signed, dict):
                raise ValueError("mesajul semnat nu e un obiect JSON")
            # numele, evenimentul si marimea din mesajul SEMNAT trebuie sa fie ale acestui produs si acestei arhive
            # (altfel o urma valida a altui produs, cu arhiva lui, ar trece sub alt nume)
            size = zip_path.stat().st_size
            checks["trace_name"] = signed.get("name") == f"{safe}.zip"
            checks["trace_event"] = signed.get("event") == "CREATE"
            checks["trace_size"] = signed.get("size") == size
            if not checks["trace_name"]:
                problems.append((f"urma semnata e pentru alt produs ({signed.get('name')})",
                                 f"signed trace is for another product ({signed.get('name')})"))
            if not checks["trace_event"]:
                problems.append((f"evenimentul semnat nu e CREATE ({signed.get('event')})",
                                 f"signed event is not CREATE ({signed.get('event')})"))
            if not checks["trace_size"]:
                problems.append((f"marimea arhivei ({size}) difera de cea semnata ({signed.get('size')})",
                                 f"archive size ({size}) differs from the signed size ({signed.get('size')})"))
            if sums.get("BLAKE3") and signed.get("hash") != sums["BLAKE3"]:
                problems.append(("catalogul si urma semnata nu sunt de acord asupra sumei",
                                 "catalogue and signed trace disagree on the checksum"))
            checks["trace_blake3"] = signed.get("hash") == b3
            if not checks["trace_blake3"]:  # C6
                problems.append(("arhiva difera de suma din urma semnata",
                                 "archive differs from the checksum in the signed trace"))

    # 3. BLAKE3 pe fiecare fisier din SAFE, fata de lista semnata
    if signed and signed.get("contents"):
        expected = {c["path"]: c["hash"] for c in signed["contents"]}
        changed, missing = [], []
        with zipfile.ZipFile(zip_path) as z:
            names = set(z.namelist())
            for path, h in expected.items():
                if path not in names:
                    missing.append(path)
                    continue
                hb = blake3.blake3()
                with z.open(path) as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        hb.update(chunk)
                if hb.hexdigest() != h:
                    changed.append(path)
        details["files_checked"] = len(expected)
        details["files_changed"] = [p.split("/")[-1] for p in changed]
        details["files_missing"] = [p.split("/")[-1] for p in missing]
        if changed or missing:
            names = ', '.join(details['files_changed'] + details['files_missing'])
            problems.append((f"{len(changed)} fisiere modificate, {len(missing)} lipsa: {names}",
                             f"{len(changed)} {'file' if len(changed) == 1 else 'files'} modified, "
                             f"{len(missing)} missing: {names}"))
    elif signed:
        gaps.append(("urma semnata nu listeaza fisierele", "signed trace does not list the files"))

    details["checks"] = checks
    def ro(items):
        return "; ".join(r for r, _ in items)

    def en(items):
        return "; ".join(e for _, e in items)

    if problems:
        return event("alert", ro(problems), lat, lon, details, en(problems), site)
    if gaps or not checks.get("trace_signature"):
        return event("unknown", ro(gaps) or "verificare incompleta", lat, lon, details,
                     en(gaps) or "verification incomplete", site)
    n = details.get('files_checked', 0)
    match = f"arhiva si {n} fisiere corespund catalogului si urmei semnate"
    match_en = f"archive and {n} files match the catalogue and the signed trace"
    if doubts:
        return event("warning", f"{match}, dar: " + ro(doubts), lat, lon, details,
                     f"{match_en}, but: " + en(doubts), site)
    return event("ok", match, lat, lon, details, match_en, site)


def centroid(cat: dict) -> tuple[float | None, float | None]:
    try:
        ring = cat["GeoFootprint"]["coordinates"][0]
        if cat["GeoFootprint"]["type"] == "MultiPolygon":
            ring = ring[0]
        pts = ring[:-1] if ring[0] == ring[-1] else ring
        return round(sum(p[1] for p in pts) / len(pts), 4), round(sum(p[0] for p in pts) / len(pts), 4)
    except (KeyError, IndexError, TypeError, ZeroDivisionError):
        return None, None


def event(status, reason, lat, lon, details, reason_en, site=None) -> dict:
    ev = {"time": now_iso(), "source": "copernicus", "status": status, "reason": reason}
    if site:
        ev["site"] = site
    if lat is not None and lon is not None:
        ev["lat"], ev["lon"] = lat, lon
    details["reason_en"] = reason_en
    ev["details"] = details
    return ev


# ---------------------------------------------------------------- descarcare, modificare

def token() -> str:
    load_dotenv(REPO / ".env")  # un singur .env, in radacina repo-ului
    user, pw = os.getenv("CDSE_USERNAME"), os.getenv("CDSE_PASSWORD")
    if not user or not pw:
        sys.exit("Lipsesc CDSE_USERNAME / CDSE_PASSWORD (in .env din radacina repo-ului sau in mediu)")
    r = requests.post(TOKEN, data={"grant_type": "password", "username": user, "password": pw,
                                   "client_id": "cdse-public"}, timeout=TIMEOUT)
    if r.status_code != 200:
        sys.exit(f"Token refuzat ({r.status_code}): {r.text[:200]}")
    return r.json()["access_token"]


def open_stream(url: str, tok: str):
    """GET cu Authorization, urmarind redirecturile doar spre CDSE."""
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {tok}"
    # requests scoate Authorization la redirect catre alt host; il pastram manual
    # (echivalentul lui curl --location-trusted), doar spre domenii CDSE.
    for _ in range(5):
        r = s.get(url, stream=True, allow_redirects=False, timeout=TIMEOUT)
        if r.status_code in (301, 302, 303, 307, 308):
            url = requests.compat.urljoin(url, r.headers["Location"])
            u = requests.utils.urlparse(url)
            host = (u.hostname or "").lower()
            # tokenul Bearer pleaca doar pe https, spre CDSE sau subdomeniile lui (C7)
            if u.scheme != "https" or not (host == CDSE_DOMAIN or host.endswith("." + CDSE_DOMAIN)):
                sys.exit(f"redirect refuzat spre {u.scheme}://{host}")
            continue
        break
    return r


def download(safe: str) -> Path:
    """Descarca in downloads/NAME.SAFE.part si redenumeste doar daca are marimea din catalog.

    O descarcare intrerupta se ia de la zero, cu token nou: serverul nu accepta HTTP Range pe
    arhivele .SAFE (416 DAT-ZIP-116, verificat pe 28 nov 2026).
    """
    cat = fetch_catalog(safe)
    size = cat["ContentLength"]
    DOWNLOADS.mkdir(exist_ok=True)
    out = DOWNLOADS / f"{safe}.zip"
    tmp = out.with_suffix(".part")
    url = DOWNLOAD.format(id=cat["Id"])
    for attempt in range(1, ATTEMPTS + 1):
        start = shown = time.monotonic()
        try:
            with open_stream(url, token()) as r:
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.ConnectionError(f"HTTP {r.status_code}")
                r.raise_for_status()  # alte erori (401, 404...) opresc imediat
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        if time.monotonic() - shown >= 30:
                            shown = time.monotonic()
                            print(f"  {f.tell() / 1e6:.0f} / {size / 1e6:.0f} MB, {shown - start:.0f} s", flush=True)
            got = tmp.stat().st_size
            if got == size:
                break
            why = f"{got} din {size} octeti"
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError) as e:
            why = str(e)
        if attempt == ATTEMPTS:
            tmp.unlink(missing_ok=True)
            sys.exit(f"descarcare esuata dupa {ATTEMPTS} incercari ({why})")
        print(f"descarcare intrerupta ({why}); reiau de la zero", flush=True)
        time.sleep(5 * attempt)
    tmp.rename(out)
    print(f"descarcat {out} ({size} octeti, cat in catalog, {time.monotonic() - start:.0f} s)")
    return out


def tamper(zip_path: Path, band: str) -> Path:
    """Copie a arhivei in care un singur octet dintr-un fisier de banda e schimbat.

    Arhiva e rescrisa corect (CRC recalculat), ca sa simuleze un atacator atent:
    un ZIP valid care se deschide normal, dar cu o imagine falsificata.
    """
    out = zip_path.with_name(zip_path.name.replace(".SAFE.zip", ".tampered.SAFE.zip"))
    done = None
    with zipfile.ZipFile(zip_path) as zin, zipfile.ZipFile(out, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info)
            if done is None and info.filename.endswith(f"_{band}.jp2") and len(data) > 1000:
                i = len(data) // 2
                data = data[:i] + bytes([data[i] ^ 0x01]) + data[i + 1:]
                done = f"{info.filename} @ {i}"
            zout.writestr(info, data)
    if not done:
        out.unlink()
        sys.exit(f"nu am gasit banda {band} in arhiva")
    print(f"copie modificata: {out}\n  octet schimbat: {done}")
    return out


# ---------------------------------------------------------------- CLI

def cmd_search(_):
    r = requests.get(CATALOG, params={
        "$filter": "Collection/Name eq 'SENTINEL-2' and contains(Name,'MSIL1C') and Online eq true "
                   "and ContentLength lt 20000000",
        "$orderby": "ContentDate/Start desc", "$top": 10}, timeout=TIMEOUT)
    r.raise_for_status()
    for p in r.json()["value"]:
        print(f"{p['ContentLength']:>10}  {p['Name']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("search")
    p = sub.add_parser("meta"); p.add_argument("name")
    p = sub.add_parser("download"); p.add_argument("name")
    p = sub.add_parser("tamper"); p.add_argument("zip"); p.add_argument("--band", default="B04")
    p = sub.add_parser("verify"); p.add_argument("zip"); p.add_argument("--name")
    p.add_argument("--no-write", action="store_true", help="nu scrie in data/events")
    a = ap.parse_args()

    if a.cmd == "search":
        cmd_search(a)
    elif a.cmd == "meta":
        safe = base_name(a.name)
        cat, tr, _ = get_meta(safe, offline_ok=False)
        print(json.dumps({"Id": cat["Id"], "Name": cat["Name"], "ContentLength": cat["ContentLength"],
                          "Checksum": cat["Checksum"], "trace_events": [t["event"] for t in tr]}, indent=1))
        create = [t for t in tr if t.get("event") == "CREATE"]
        if create:
            ok, why, info, _ = verify_trace_signature(create[0])
            print("semnatura CREATE:", (ok, why), "cheie", info.get("cert_key_sha256"),
                  "fixata" if info.get("cert_key_pinned") else "NEFIXATA (vezi TRACE_KEY_PINS)")
    elif a.cmd == "download":
        download(base_name(a.name))
    elif a.cmd == "tamper":
        tamper(Path(a.zip), a.band)
    elif a.cmd == "verify":
        zp = Path(a.zip)
        ev = verify(zp, base_name(a.name or zp.name))
        line = json.dumps(ev, ensure_ascii=False)
        print(line)
        if not a.no_write:
            EVENTS.parent.mkdir(parents=True, exist_ok=True)
            with open(EVENTS, "a") as f:
                f.write(line + "\n")
        sys.exit(0 if ev["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
