"""Decodor pentru mesajele SBAS L1 (EGNOS) de 250 de biți și pentru liniile din fișierele EMS.

Structura mesajului (ICAO Annex 10, Vol I, App. B, 3.5.3; RTCA DO-229), biți numerotați de la 0 = primul transmis:
  0-7     preambul (0x53, 0x9A, 0xC6, în trei mesaje succesive)
  8-13    tipul mesajului (MT)
  14-225  date (212 biți)
  226-249 CRC-24Q peste biții 0-225

Ce decodăm:
  MT0      „Don't use”: receptorul aruncă tot ce vine pe acel PRN GEO (folosit și în test).
  MT1      masca PRN: 210 sloturi (biții 14-223) și IODP (224-225).
  MT2-5    corecții rapide: IODF (14-15), IODP (16-17), 13 corecții de 12 biți (18-173), 13 UDREI de 4 biți (174-225).
  MT6      integritate: IODF2..IODF5 (14-21), 51 UDREI de 4 biți (22-225), pe masca primită ultima dată.

Format EMS, mesaje L1 (EMS User Interface Document; cititorul `wiretap/ems.c` din Wireshark):
  "PRN YY MM DD HH MM SS MT HEX"   cu HEX = 64 de cifre hexa (256 biți: cei 250 ai mesajului + 6 biți de umplutură).
"""

from __future__ import annotations

import datetime as dt
import re

PREAMBLES = (0x53, 0x9A, 0xC6)
CRC24Q_POLY = 0x1864CFB

# UDREI: 0-13 utilizabil, 14 „Not Monitored”, 15 „Do Not Use” (ICAO Annex 10, Tabelul B-67).
UDREI_NOT_MONITORED = 14
UDREI_DONT_USE = 15
# sigma^2 UDRE în m^2 pentru UDREI 0-13 (același tabel).
UDRE_VARIANCE_M2 = [0.0520, 0.0924, 0.1444, 0.2830, 0.4678, 0.8315, 1.2992, 1.8709, 2.5465,
                    3.3260, 5.1968, 20.7870, 230.9661, 2078.695]

MSG_BITS = 250
EMS_HEX_CHARS = 64

_EMS_L1 = re.compile(r"^\s*(\d{3}) (\d{2}) (\d{2}) (\d{2}) (\d{2}) (\d{2}) (\d{2}) +(\d{1,2}) ([0-9A-Fa-f]{64})\s*$")


class DecodeError(ValueError):
    pass


def crc24q(bits: list[int]) -> int:
    """CRC-24Q (polinom 0x1864CFB, inițial 0), bit cu bit, cel mai semnificativ întâi."""
    crc = 0
    for b in bits:
        top = ((crc >> 23) & 1) ^ b
        crc = (crc << 1) & 0xFFFFFF
        if top:
            crc ^= CRC24Q_POLY & 0xFFFFFF
    return crc


def hex_to_bits(hexstr: str, nbits: int = MSG_BITS) -> list[int]:
    v = int(hexstr, 16)
    total = len(hexstr) * 4
    if total < nbits:
        raise DecodeError(f"prea puțini biți: {total} < {nbits}")
    return [(v >> (total - 1 - i)) & 1 for i in range(nbits)]


def bits_to_hex(bits: list[int], nchars: int = EMS_HEX_CHARS) -> str:
    padded = bits + [0] * (nchars * 4 - len(bits))
    v = 0
    for b in padded:
        v = (v << 1) | b
    return f"{v:0{nchars}X}"


def _u(bits: list[int], start: int, n: int) -> int:
    v = 0
    for b in bits[start:start + n]:
        v = (v << 1) | b
    return v


def _s(bits: list[int], start: int, n: int) -> int:
    v = _u(bits, start, n)
    return v - (1 << n) if v & (1 << (n - 1)) else v


def slot_to_prn(slot: int) -> tuple[str, int] | None:
    """Slot din masca PRN (1-210) -> (sistem, PRN). ICAO Annex 10, Tabelul B-25."""
    if 1 <= slot <= 37:
        return ("GPS", slot)
    if 38 <= slot <= 61:
        return ("GLONASS", slot - 37)
    if 120 <= slot <= 158:
        return ("SBAS", slot)
    return None  # rezervat (62-119, 159-210)


def decode(bits: list[int]) -> dict:
    """Decodează un mesaj de 250 de biți. Întoarce un dict cu `mt`, `crc_ok` și câmpurile tipului."""
    if len(bits) < MSG_BITS:
        raise DecodeError("mesaj mai scurt de 250 de biți")
    preamble = _u(bits, 0, 8)
    mt = _u(bits, 8, 6)
    crc_ok = crc24q(bits[:226]) == _u(bits, 226, 24)
    out: dict = {"preamble": preamble, "preamble_ok": preamble in PREAMBLES, "mt": mt, "crc_ok": crc_ok}
    if mt == 1:
        out["mask_slots"] = [i + 1 for i in range(210) if bits[14 + i]]
        out["iodp"] = _u(bits, 224, 2)
    elif 2 <= mt <= 5:
        out["iodf"] = _u(bits, 14, 2)
        out["iodp"] = _u(bits, 16, 2)
        out["fc_m"] = [_s(bits, 18 + 12 * i, 12) * 0.125 for i in range(13)]
        out["udrei"] = [_u(bits, 174 + 4 * i, 4) for i in range(13)]
        out["first_index"] = 13 * (mt - 2)  # indicele (de la 0) în mască al primului satelit din mesaj
    elif mt == 6:
        out["iodf_2_5"] = [_u(bits, 14 + 2 * i, 2) for i in range(4)]
        out["udrei"] = [_u(bits, 22 + 4 * i, 4) for i in range(51)]
    return out


def encode(mt: int, data_bits: list[int], preamble: int = PREAMBLES[0]) -> list[int]:
    """Construiește un mesaj de 250 de biți cu CRC corect (folosit de simulator și de teste)."""
    if len(data_bits) != 212:
        raise ValueError("câmpul de date are 212 biți")
    head = [(preamble >> (7 - i)) & 1 for i in range(8)] + [(mt >> (5 - i)) & 1 for i in range(6)]
    body = head + data_bits
    crc = crc24q(body)
    return body + [(crc >> (23 - i)) & 1 for i in range(24)]


def parse_ems_line(line: str) -> dict | None:
    """O linie EMS L1 -> {prn, time, mt_field, bits}. Liniile care nu sunt mesaje L1 dau None."""
    m = _EMS_L1.match(line)
    if not m:
        return None
    prn, yy, mo, dd, hh, mi, ss, mt, hx = m.groups()
    try:
        t = dt.datetime(2000 + int(yy), int(mo), int(dd), int(hh), int(mi), int(ss), tzinfo=dt.timezone.utc)
    except ValueError:
        return None
    prn_i = int(prn)
    if not 120 <= prn_i <= 158:
        return None
    return {"prn": prn_i, "time": t, "mt_field": int(mt), "bits": hex_to_bits(hx)}


def format_ems_line(prn: int, t: dt.datetime, bits: list[int]) -> str:
    mt = _u(bits, 8, 6)
    return f"{prn:03d} {t:%y %m %d %H %M %S} {mt:d} {bits_to_hex(bits)}"
