"""Jurnalul de custodie al unui loc mobil (containerul): fiecare mesaj al cutiei, cu verificarea lui, intr-un lant
de hash-uri SHA-256. O modificare ulterioara a unei intrari schimba toate hash-urile de dupa ea.

NU e inca semnat cu o cheie a noastra: lantul arata ca jurnalul n-a fost schimbat dupa export, nu cine l-a scris.
Intrarile vin din evenimentele `kineis` (toate, si cele respinse) si `cargo` ale locului.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone

import pandas as pd

from i18n import TZ_NAME, both_times, event_reason, local_time, norm_lang

GENESIS = "0" * 64

TXT = {
    "en": {
        "title": "TrueSignal chain-of-custody log", "site": "Container", "period": "Period", "generated": "Generated",
        "entries": "Entries", "accepted": "accepted", "rejected": "rejected", "head": "Chain head (SHA-256 of the last entry)",
        "simulated": "SIMULATED DATA: example scenario for the pitch (drill/run_stories.sh), not a real shipment.",
        "unsigned": "Not yet signed with a TrueSignal key: the hash chain shows the log was not changed after export, "
                    "not who wrote it. Signing the timeline is on the roadmap.",
        "how": "How to check: for each entry, SHA-256 over the previous hash and the entry's JSON (sorted keys, without "
               "`hash`) must equal its `hash`. The first entry starts from 64 zeros.",
        "unknown": "What we do not know",
        "limits": ["Message time is the reception time at the satellite pass (the box has no clock): an event can be up to ~15 minutes older.",
                   "In the 23-byte v1 message the position is not signed; only the OSNMA flag is. Under jamming there is no position: the last authenticated one stands.",
                   "The hatch (or door) is inferred from the light sensor under the cover.",
                   "Jamming is the receiver's own indicator and C/N0, not a measurement of the jammer.",
                   "AIS is unauthenticated public data. Sentinel-1 detections (Global Fishing Watch) arrive 3–5 days after the pass.",
                   "Rejected messages are listed, but their values are not trusted or used."],
        "events": "Key events", "th": "| # | Bucharest time (UTC) | Message | Counter | Hatch | GNSS | Position | AIS | Custodian | Check |",
        "ok_msg": "accepted", "rej_msg": "REJECTED", "trusted": "authenticated", "untrusted": "NOT trusted", "none": "–",
        "open": "OPEN", "closed": "closed", "jammed": "JAMMED", "gnss_ok": "ok", "nofix": "no fix",
    },
    "ro": {
        "title": "Jurnalul de custodie TrueSignal", "site": "Container", "period": "Perioada", "generated": "Generat",
        "entries": "Intrări", "accepted": "acceptate", "rejected": "respinse", "head": "Capătul lanțului (SHA-256 al ultimei intrări)",
        "simulated": "DATE SIMULATE: scenariu de exemplu pentru pitch (drill/run_stories.sh), nu un transport real.",
        "unsigned": "Încă nesemnat cu o cheie TrueSignal: lanțul de hash-uri arată că jurnalul nu a fost schimbat după "
                    "export, nu cine l-a scris. Semnarea cronologiei e pe foaia de parcurs.",
        "how": "Cum se verifică: pentru fiecare intrare, SHA-256 peste hash-ul anterior și JSON-ul intrării (chei sortate, "
               "fără `hash`) trebuie să dea `hash`. Prima intrare pornește de la 64 de zerouri.",
        "unknown": "Ce nu știm",
        "limits": ["Ora mesajului e cea a recepției la trecerea satelitului (cutia nu are ceas): un eveniment poate fi cu până la ~15 minute mai vechi.",
                   "În mesajul v1 de 23 de octeți, poziția nu e semnată; doar indicatorul OSNMA e. Sub bruiaj nu există poziție: rămâne ultima autentificată.",
                   "Trapa (sau ușa) se deduce din senzorul de lumină de sub capac.",
                   "Bruiajul e indicatorul receptorului și C/N0, nu o măsurare a bruiajului.",
                   "AIS e o dată publică neautentificată. Detecțiile Sentinel-1 (Global Fishing Watch) vin la 3–5 zile după trecere.",
                   "Mesajele respinse sunt listate, dar valorile lor nu sunt de încredere și nu se folosesc."],
        "events": "Momente cheie", "th": "| # | Ora României (UTC) | Mesaj | Contor | Trapa | GNSS | Poziția | AIS | Custodie | Verificare |",
        "ok_msg": "acceptat", "rej_msg": "RESPINS", "trusted": "autentificată", "untrusted": "NU e de încredere", "none": "–",
        "open": "DESCHISĂ", "closed": "închisă", "jammed": "BRUIAT", "gnss_ok": "ok", "nofix": "fără fix",
    },
}


def _iso(t) -> str:
    return pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _hm2(iso: str | None) -> str:
    """Pentru tabel: „23:55 (21:55)”, ora Romaniei si, in paranteza, UTC (capul de coloana o spune)."""
    return f"{local_time(iso, '%H:%M')} ({(iso or '')[11:16]})" if iso else "–"


def entry_hash(prev: str, entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256((prev + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()


def verify_chain(entries: list[dict]) -> bool:
    prev = GENESIS
    for e in entries:
        if e.get("prev") != prev or entry_hash(prev, e) != e.get("hash"):
            return False
        prev = e["hash"]
    return True


def build_log(df: pd.DataFrame, site: str, now: datetime, lang: str = "en") -> dict:
    lang = norm_lang(lang)
    sub = df[(df["site"] == site) & df["source"].isin(["kineis", "cargo"]) & (df["time"] <= now)] if not df.empty else df
    cargo = {}
    for ev in sub[sub["source"] == "cargo"].to_dict("records") if not sub.empty else []:
        cargo[_iso(ev["time"])] = ev
    entries, prev = [], GENESIS
    for ev in sub[sub["source"] == "kineis"].to_dict("records") if not sub.empty else []:
        d = ev["details"] or {}
        tm = _iso(ev["time"])
        c = cargo.get(tm) if d.get("verified") is True else None
        cd = (c or {}).get("details") or {}
        e = {
            "seq": len(entries) + 1, "time": tm, "message": "accepted" if d.get("verified") is True else "rejected",
            "counter": d.get("counter"), "kineis_status": ev["status"],
            "kineis_reason": event_reason(ev["reason"], d, lang),
            "temperature_c": d.get("temperature") if d.get("verified") is True else None,
            "claimed_temperature_c": d.get("temperature") if d.get("verified") is not True else None,
            "door": cd.get("door"), "open": cd.get("open"), "jamming": cd.get("jamming"), "cn0_dbhz": cd.get("cn0_dbhz"),
            "ais": cd.get("ais"), "ais_distance_nm": cd.get("ais_distance_nm"), "theft_probable": cd.get("theft_probable"),
            "osnma": d.get("osnma"),
            "reported_position": cd.get("reported_position"), "position_check": cd.get("position_check"),
            "trusted_position": cd.get("trusted_position"), "custodian": cd.get("custody"),
            "cargo_status": (c or {}).get("status"), "cargo_reason": event_reason((c or {}).get("reason"), cd, lang) if c else None,
            "simulated": bool(d.get("simulated")), "time_unsigned": bool(d.get("time_unsigned")),
            "provenance": f"{ev.get('file')}:{ev.get('line')}", "prev": prev,
        }
        e["hash"] = entry_hash(prev, e)
        prev = e["hash"]
        entries.append(e)
    acc = sum(1 for e in entries if e["message"] == "accepted")
    return {"log": "TrueSignal chain-of-custody log", "lang": lang, "site": site,
            "from": entries[0]["time"] if entries else None, "to": entries[-1]["time"] if entries else None,
            "evaluated_at": _iso(now), "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            # orele din jurnal sunt UTC (si in lantul de hash-uri); pentru oameni, aceleasi in ora Romaniei
            "display_timezone": TZ_NAME, "from_local": local_time(entries[0]["time"]) if entries else None,
            "to_local": local_time(entries[-1]["time"]) if entries else None,
            "simulated": any(e["simulated"] for e in entries), "accepted": acc, "rejected": len(entries) - acc,
            "chain": {"algorithm": "sha256(prev + json(entry, sort_keys, without hash))", "genesis": GENESIS,
                      "head": prev, "valid": verify_chain(entries), "signed": False},
            "notes": [TXT[lang]["unsigned"], TXT[lang]["how"]], "unknown": TXT[lang]["limits"], "entries": entries}


def to_markdown(log: dict) -> str:
    t = TXT[log["lang"]]
    L = [f"# {t['title']}: `{log['site']}`", ""]
    if log["simulated"]:
        L += [f"> **{t['simulated']}**", ""]
    lang = log["lang"]
    L += [f"- {t['period']}: {both_times(log['from'], lang) or '–'} → {both_times(log['to'], lang) or '–'} · "
          f"{t['generated']} {both_times(log['generated_at'], lang)}",
          f"- {t['entries']}: {log['accepted'] + log['rejected']} ({log['accepted']} {t['accepted']}, {log['rejected']} {t['rejected']})",
          f"- {t['head']}: `{log['chain']['head']}`", f"- {log['notes'][0]}", f"- {log['notes'][1]}", ""]
    key = [e for e in log["entries"] if e["message"] == "rejected" or (e["cargo_status"] or "ok") != "ok"]
    first_of = {}
    for e in key:  # doar prima intrare din fiecare sir de acelasi motiv, ca sa ramana scurt
        first = (e["kineis_reason"] if e["message"] == "rejected" else e["cargo_reason"] or "").split(";")[0]
        k = (e["message"], re.sub(r"[\d.,]+", "#", first))
        first_of.setdefault(k, e)
    if first_of:
        L += [f"## {t['events']}", ""]
        for e in first_of.values():
            why = (e["kineis_reason"] if e["message"] == "rejected" else e["cargo_reason"] or "").split(";")[0]
            L.append(f"- **{both_times(e['time'], lang, '%H:%M')}** (#{e['seq']}): {why}")
        L.append("")
    L += [t["th"], "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in log["entries"]:
        pos = t["none"]
        if e["reported_position"]:
            p = e["reported_position"]
            pos = f"{p['lat']:.3f}, {p['lon']:.3f} ({t['trusted'] if e['position_check'] == 'ok' else t['untrusted']})"
        elif e["message"] == "accepted":
            last = next((x["trusted_position"] for x in reversed(log["entries"][:e["seq"] - 1]) if x.get("trusted_position")), None)
            pos = f"{t['nofix']}" + (f" (→ {last['lat']:.3f}, {last['lon']:.3f} · {_hm2(last['time'])})" if last else "")
        msg = t["ok_msg"] if e["message"] == "accepted" else t["rej_msg"]
        hatch = t["none"] if e["open"] is None else (t["open"] if e["open"] else t["closed"])
        gnss = t["none"] if e["jamming"] is None else (f"{t['jammed']} ({e['cn0_dbhz']} dB-Hz)" if e["jamming"] else t["gnss_ok"])
        ais = e["ais"] or t["none"]
        if e["ais_distance_nm"] is not None and e["ais"] == "contradicts":
            ais += f" ({e['ais_distance_nm']} NM)"
        check = (e["cargo_reason"] if e["message"] == "accepted" else e["kineis_reason"]) or t["none"]
        L.append(f"| {e['seq']} | {_hm2(e['time'])} | {msg} | {e['counter']} | {hatch} | {gnss} | {pos} | {ais} | "
                 f"{e['custodian'] or t['none']} | {str(check).replace('|', '/')} |")
    L += ["", f"## {t['unknown']}", ""] + [f"- {x}" for x in log["unknown"]] + [""]
    return "\n".join(L)
