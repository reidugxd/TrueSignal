"""TrueSignal GAL: runs OSNMAlib and writes contract events to data/events/galileo.jsonl.

One event per Galileo subframe (30 s of GST). See README.md for usage and status meaning.
"""
import argparse
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor" / "OSNMA"
REPO = HERE.parent
DEFAULT_OUT = REPO / "data" / "events" / "galileo.jsonl"
DEFAULT_SBF = VENDOR / "custom_run" / "current_config.sbf"
RUN_DIR = HERE / ".runs"

if not (VENDOR / "osnma").is_dir():
    sys.exit(f"OSNMAlib missing in {VENDOR}. Run ./galileo/setup.sh first.")
sys.path.insert(0, str(VENDOR))

from osnma.receiver.receiver import OSNMAReceiver  # noqa: E402
from osnma.utils.status_logger import StatusLogger  # noqa: E402

from confirm import Confirmer  # noqa: E402  (un tag eșuat izolat dă warning; README, „Confirmarea alertei”)

GPS_EPOCH = datetime(1980, 1, 6, tzinfo=timezone.utc)
GPS_UTC_LEAP = 18  # GST is aligned with GPS time; GPS - UTC = 18 s since 2017


def gst_to_utc(wn: int, tow: int) -> datetime:
    # Galileo WN = GPS WN - 1024
    return GPS_EPOCH + timedelta(weeks=wn + 1024, seconds=tow - GPS_UTC_LEAP)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class TamperedInput:
    """Recording-only demo: flips one ephemeris bit (word types 1-4, ADKD0) of one satellite, keeping the page CRC
    flag. Models modified navigation data whose OSNMA tags were not forged. Output is marked simulated."""

    def __init__(self, inner, svid: int, after_s: int):
        self.inner, self.svid, self.after_s = inner, svid, after_s
        self.first = None

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def __iter__(self):
        return self

    def __next__(self):
        page = next(self.inner)
        t = page.gst_page.wn * 604800 + page.gst_page.tow
        if self.first is None:
            self.first = t
        if page.svid == self.svid and t - self.first >= self.after_s and page.nav_bits[2:8].uint in (1, 2, 3, 4):
            bits = page.nav_bits.copy()
            bits.invert(30)  # inside the word data, after word type and IODnav
            page.nav_bits = bits
        return page


def classify(sd: dict) -> tuple[str, str, dict]:
    meta = sd["metadata"]
    nma = sd["OSNMA_status"]["nma_status"]
    ver = sd["verified_OSNMA_material"]
    tags = ver["tags"]
    tags_ok = [t for t in tags if t["verification"] is True]
    tags_bad = [t for t in tags if t["verification"] is False]
    keys_ok = [k for k in ver["tesla_key"] if k["verification"] is True]
    keys_bad = [k for k in ver["tesla_key"] if k["verification"] is False]
    macseq_bad = [m for m in ver["macseq"] if m["verification"] is False]
    kroot = ver.get("last_kroot")
    kroot_bad = kroot is not None and kroot.get("verification") is False
    pkr = ver.get("last_pkr")
    pkr_bad = pkr is not None and pkr.get("verification") is False
    chain = sd["OSNMA_status"].get("tesla_chain_in_force") or {}

    details = {
        "input": meta["input_module"],
        "gst": meta["GST_subframe"],
        "osnmalib_state": meta["OSNMAlib_status"],
        "nmas": nma["nmas"],
        "cpks": nma["cpks"],
        "pkid": chain.get("pkid"),
        "sats_with_osnma": sorted(int(s) for s in sd["OSNMA_material_received"].keys()),
        "sats_authenticated": sorted({t["prn_d"] for t in tags_ok}),
        "tags_ok": len(tags_ok),
        "tags_failed": len(tags_bad),
        "tesla_keys_ok": len(keys_ok),
        "tesla_keys_failed": len(keys_bad),
        "macseq_failed": len(macseq_bad),
        "kroot_failed": kroot_bad,
        "pkr_failed": pkr_bad,
    }
    failed_sv = sorted({t["prn_d"] for t in tags_bad} | {k["svid"] for k in keys_bad} | {m["prn_a"] for m in macseq_bad})
    if failed_sv:
        details["sats_failed"] = failed_sv

    def done(status: str, reason: str, reason_en: str) -> tuple[str, str, dict]:
        details["reason_en"] = reason_en
        return status, reason, details

    if tags_bad or keys_bad or macseq_bad or kroot_bad or pkr_bad:
        what, what_en = [], []
        if tags_bad:
            adkd = ', '.join(map(str, sorted({t["adkd"] for t in tags_bad})))
            what.append(f"tag-uri {len(tags_bad)} (ADKD {adkd})")
            what_en.append(f"{len(tags_bad)} {'tag' if len(tags_bad) == 1 else 'tags'} (ADKD {adkd})")
        if keys_bad:
            what.append(f"chei TESLA {len(keys_bad)}")
            what_en.append(f"{len(keys_bad)} TESLA {'key' if len(keys_bad) == 1 else 'keys'}")
        if macseq_bad:
            what.append(f"MACSEQ {len(macseq_bad)}")
            what_en.append(f"{len(macseq_bad)} MACSEQ")
        if kroot_bad:
            what.append("KROOT")
            what_en.append("KROOT")
        if pkr_bad:
            what.append("cheia publică")
            what_en.append("public key")
        sv = f" (E{', E'.join(f'{s:02d}' for s in failed_sv)})" if failed_sv else ""
        return done("alert", f"OSNMA: autentificare eșuată{sv}: {'; '.join(what)}",
                    f"OSNMA: authentication failed{sv}: {'; '.join(what_en)}")
    if nma["nmas"] == "DONT_USE":
        return done("warning", f"OSNMA anunță DON'T USE (cpks {nma['cpks']}); autentificarea nu e garantată",
                    f"OSNMA reports DON'T USE (cpks {nma['cpks']}); authentication not guaranteed")
    if meta["OSNMAlib_status"] == "STARTED" and tags_ok:
        n = len(details["sats_authenticated"])
        return done("ok", f"OSNMA: {len(tags_ok)} tag-uri verificate, {n} sateliți autentificați",
                    f"OSNMA: {len(tags_ok)} tags verified, {n} satellites authenticated")
    if not sd["OSNMA_material_received"]:
        return done("unknown", "Nu s-au primit date OSNMA în acest subcadru",
                    "No OSNMA data received in this subframe")
    if meta["OSNMAlib_status"] == "STARTED":
        return done("unknown", "OSNMA pornit, dar niciun tag verificat în acest subcadru",
                    "OSNMA started, but no tag verified in this subframe")
    return done("unknown", f"OSNMA încă nu poate verifica (stare {meta['OSNMAlib_status']})",
                f"OSNMA cannot verify yet (state {meta['OSNMAlib_status']})")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("sbf", help="înregistrare Septentrio SBF (GALRawINAV)")
    s.add_argument("file", nargs="?", default=str(DEFAULT_SBF))
    s.add_argument("--tamper-svid", type=int, help="DEMO: modifică efemeridele satelitului dat (simulat)")
    s.add_argument("--tamper-after", type=int, default=900, help="secunde GST după care începe modificarea")
    g = sub.add_parser("galmon", help="flux live galmon (rețea globală, nu receptor local)")
    g.add_argument("--host", default="86.82.68.237")
    g.add_argument("--port", type=int, default=10000)
    for p in (s, g):
        p.add_argument("--out", default=str(DEFAULT_OUT))
        p.add_argument("--max-subframes", type=int, default=0, help="oprește după N subcadre (0 = fără limită)")
        p.add_argument("--pubkey", default="OSNMA_PublicKey_2.xml", help="PKID 2 e în vigoare din 2025-12-10")
        p.add_argument("--verbose", action="store_true", help="afișează logurile OSNMAlib")
    args = ap.parse_args()

    RUN_DIR.mkdir(exist_ok=True)
    key_src = VENDOR / "custom_run"
    for f in ("OSNMA_MerkleTree.xml", args.pubkey):
        shutil.copy(key_src / f, RUN_DIR / f)

    extra = {}
    if args.mode == "sbf":
        from osnma.input_formats.input_sbf import SBF
        inp = SBF(args.file)
        extra = {"recording": Path(args.file).name}
        if args.tamper_svid:
            inp = TamperedInput(inp, args.tamper_svid, args.tamper_after)
            extra.update({"simulated": True, "tampered_svid": args.tamper_svid})
    else:
        from osnma.input_formats.input_galmon import GALMON
        inp = GALMON(args.host, args.port)
        extra = {"feed": f"galmon {args.host}:{args.port}"}

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fh = out.open("a", buffering=1)
    counts = {"ok": 0, "warning": 0, "alert": 0, "unknown": 0}
    n = 0

    class Done(Exception):
        pass

    orig = StatusLogger._json_file_logging
    confirmer = Confirmer()

    def hook(status_dict):
        nonlocal n
        orig(status_dict)
        status, reason, details = classify(status_dict)
        details.update(extra)
        details["input"] = args.mode
        details["processed_at"] = iso(datetime.now(timezone.utc))
        wn, tow = status_dict["metadata"]["GST_subframe"]
        status, reason = confirmer.apply(gst_to_utc(wn, tow), status, reason, details)
        ev = {"time": iso(gst_to_utc(wn, tow)), "source": "galileo", "status": status, "reason": reason,
              "details": details}
        fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        counts[status] += 1
        n += 1
        print(f"{ev['time']} {status:7s} {reason}", flush=True)
        if args.max_subframes and n >= args.max_subframes:
            raise Done

    StatusLogger._json_file_logging = hook

    config = {
        "exec_path": str(RUN_DIR),
        "merkle_name": "OSNMA_MerkleTree.xml",
        "pubk_name": args.pubkey,
        "kroot_name": "",
        "TS": 30,
        "log_console": args.verbose,
        "log_file": True,
    }
    rx = OSNMAReceiver(inp, config)

    # Receiver._do_status_log swallows every exception; let Done through so --max-subframes can stop the run.
    def _do_status_log():
        try:
            StatusLogger.do_status_log(rx)
        except Done:
            raise
        except Exception as e:  # same behaviour as OSNMAlib: log and continue
            print(f"Eroare la status log: {e!r}", file=sys.stderr)
    rx._do_status_log = _do_status_log

    try:
        rx.start()
    except (Done, KeyboardInterrupt):
        pass
    finally:
        fh.close()
        print(f"Scrise {n} evenimente în {out}: {counts}", file=sys.stderr)


if __name__ == "__main__":
    main()
