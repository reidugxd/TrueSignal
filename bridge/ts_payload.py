"""Payload-ul Kineis semnat (23 de octeți), identic cu firmware/TrueSignal/ts_payload.c.

Format (little endian):
  0-1   temperatură int16, °C * 100
  2-3   umiditate int16, %
  4-5   presiune int16, mbar
  6     lumină 0-255
  7     sunet 0-255
  8     potențiometru 0-255
  9-12  contor uint32
  13-20 HMAC-SHA256 trunchiat la 8 octeți, peste octeții 0-12 și 21-22
  21    stare OSNMA: 0 necunoscută, 1 ok, 2 eșec
  22    versiunea formatului
"""

from __future__ import annotations

import hashlib
import hmac
import struct
from dataclasses import dataclass

PAYLOAD_LEN = 23
MAC_LEN = 8
VERSION = 1
OSNMA_NAMES = {0: "unknown", 1: "ok", 2: "fail"}
MISSING_I16 = -32768  # santinelă: senzorul nu a răspuns (TS_MISSING_I16 în firmware)


@dataclass
class Reading:
    temperature_c: float | None
    humidity: int | None
    pressure_mbar: int
    light: int
    sound: int
    potentiometer: int
    counter: int
    osnma: int
    version: int


def _signed_part(data: bytes) -> bytes:
    return data[0:13] + data[21:23]


def compute_mac(key: bytes, data: bytes) -> bytes:
    return hmac.new(key, _signed_part(data), hashlib.sha256).digest()[:MAC_LEN]


def build(key: bytes, *, temperature_c: float | None, humidity: int | None, pressure_mbar: int,
          light: int, sound: int, potentiometer: int, counter: int,
          osnma: int = 0, version: int = VERSION) -> bytes:
    """Construiește un payload semnat, la fel ca firmware-ul."""
    head = struct.pack(
        "<hhhBBBI",
        MISSING_I16 if temperature_c is None else round(temperature_c * 100),
        MISSING_I16 if humidity is None else humidity,
        pressure_mbar,
        light, sound, potentiometer, counter,
    )
    tail = bytes([osnma, version])
    unsigned = head + bytes(MAC_LEN) + tail
    return head + compute_mac(key, unsigned) + tail


def parse(data: bytes) -> Reading:
    """Citește câmpurile fără să verifice semnătura."""
    if len(data) != PAYLOAD_LEN:
        raise ValueError(f"payload de {len(data)} octeți, trebuie {PAYLOAD_LEN}")
    t, hum, pres, light, sound, pot, counter = struct.unpack("<hhhBBBI", data[0:13])
    return Reading(None if t == MISSING_I16 else t / 100,
                   None if hum == MISSING_I16 else hum,
                   pres, light, sound, pot, counter, data[21], data[22])


def mac_ok(key: bytes, data: bytes) -> bool:
    return hmac.compare_digest(compute_mac(key, data), data[13:21])


def from_hex(text: str) -> bytes:
    text = text.strip().replace(" ", "")
    try:
        return bytes.fromhex(text)
    except ValueError as exc:
        raise ValueError(f"hex invalid: {exc}") from None
