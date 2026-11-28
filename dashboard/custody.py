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

from i18n import event_reason, norm_lang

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
        "limits": ["Message time is set at reception (the box has no clock): it can lag a few minutes.",
                   "In the 23-byte v1 message the position is not signed; only the OSNMA flag is.",
                   "Temperature is the air at the box, not the core of the product.",
                   "The door is inferred from the light sensor inside the container.",
                   "Rejected messages are listed, but their values are not trusted or used."],
        "events": "Key events", "th": "| # | Time (UTC) | Message | Counter | Temp. (°C) | Door | Position | Custodian | Check |",
        "ok_msg": "accepted", "rej_msg": "REJECTED", "trusted": "authenticated", "untrusted": "NOT trusted", "none": "–",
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
        "limits": ["Ora mesajului e cea a recepției (cutia nu are ceas): poate întârzia câteva minute.",
                   "În mesajul v1 de 23 de octeți, poziția nu e semnată; doar indicatorul OSNMA e.",
                   "Temperatura e a aerului de la cutie, nu din miezul mărfii.",
                   "Ușa se deduce din senzorul de lumină din container.",
                   "Mesajele respinse sunt listate, dar valorile lor nu sunt de încredere și nu se folosesc."],
        "events": "Momente cheie", "th": "| # | Ora (UTC) | Mesaj | Contor | Temp. (°C) | Ușa | Poziția | Custodie | Verificare |",
        "ok_msg": "acceptat", "rej_msg": "RESPINS", "trusted": "autentificată", "untrusted": "NU e de încredere", "none": "–",
    },
}


def _iso(t) -> str:
    return pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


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
            "door": cd.get("door"), "osnma": d.get("osnma"),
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
            "simulated": any(e["simulated"] for e in entries), "accepted": acc, "rejected": len(entries) - acc,
            "chain": {"algorithm": "sha256(prev + json(entry, sort_keys, without hash))", "genesis": GENESIS,
                      "head": prev, "valid": verify_chain(entries), "signed": False},
            "notes": [TXT[lang]["unsigned"], TXT[lang]["how"]], "unknown": TXT[lang]["limits"], "entries": entries}


def to_markdown(log: dict) -> str:
    t = TXT[log["lang"]]
    L = [f"# {t['title']}: `{log['site']}`", ""]
    if log["simulated"]:
        L += [f"> **{t['simulated']}**", ""]
    L += [f"- {t['period']}: {log['from']} → {log['to']} · {t['generated']} {log['generated_at']}",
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
            L.append(f"- **{e['time'][11:16]}** (#{e['seq']}): {why}")
        L.append("")
    L += [t["th"], "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in log["entries"]:
        pos = t["none"]
        if e["reported_position"]:
            p = e["reported_position"]
            pos = f"{p['lat']:.3f}, {p['lon']:.3f} ({t['trusted'] if e['position_check'] == 'ok' else t['untrusted']})"
        temp = e["temperature_c"] if e["temperature_c"] is not None else (
            f"~~{e['claimed_temperature_c']}~~" if e["claimed_temperature_c"] is not None else t["none"])
        msg = t["ok_msg"] if e["message"] == "accepted" else t["rej_msg"]
        check = (e["cargo_reason"] if e["message"] == "accepted" else e["kineis_reason"]) or t["none"]
        L.append(f"| {e['seq']} | {e['time'][11:16]} | {msg} | {e['counter']} | {temp} | {e['door'] or t['none']} | {pos} | "
                 f"{e['custodian'] or t['none']} | {str(check).replace('|', '/')} |")
    L += ["", f"## {t['unknown']}", ""] + [f"- {x}" for x in log["unknown"]] + [""]
    return "\n".join(L)
