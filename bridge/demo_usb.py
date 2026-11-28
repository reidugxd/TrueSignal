"""Demo filmat: placa reală pe USB, decodorul, plus un atacator simulat.

  bridge/.venv/bin/python bridge/demo_usb.py /dev/cu.usbserial-XXXX

Pentru fiecare apăsare de buton (D6):
  1. mesajul real, semnat de placă, intră în decodor            -> OK
  2. „atacatorul” schimbă un octet (lumina) în același mesaj    -> ALERT: HMAC invalid
De la a doua apăsare, la fiecare:
  3. „atacatorul” retrimite mesajul anterior (corect semnat)     -> ALERT: repetat

Evenimentele merg în data/events/kineis.jsonl (dashboard-ul le arată). Atacurile sunt marcate `simulated`. Starea demo-ului e separată
(data/bridge-state-usb.json), ca să nu atingă contorul folosit pentru mesajele prin satelit.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decoder  # noqa: E402

GREEN, RED, BOLD, DIM, END = "\033[92m", "\033[91m", "\033[1m", "\033[2m", "\033[0m"


def banner(text: str, color: str = BOLD) -> None:
    print(f"\n{color}{'=' * 64}\n  {text}\n{'=' * 64}{END}", flush=True)


def show(event: dict | None, who: str) -> None:
    if event is None:
        print(f"{DIM}  [{who}] ignorat (duplicat){END}", flush=True)
        return
    ok = event["status"] in ("ok", "warning")
    color = GREEN if ok else RED
    d = event.get("details", {})
    print(f"{color}{BOLD}  [{who}] {event['status'].upper()}: {d.get('reason_en') or event['reason']}{END}", flush=True)
    print(f"{DIM}      counter={d.get('counter')} light={d.get('light')} temp={d.get('temperature')}"
          f" raw={str(d.get('raw', ''))[:46]}{END}", flush=True)


def main() -> int:
    if len(sys.argv) < 2:
        sys.exit("folosire: bridge/.venv/bin/python bridge/demo_usb.py /dev/cu.usbserial-XXXX")
    import serial
    decoder.load_env()
    site = decoder.os.environ.get("DEVICE_SITE") or "dobrogea-wind"
    events = Path(sys.argv[2]) if len(sys.argv) > 2 else decoder.DEFAULT_EVENTS
    state = Path(sys.argv[3]) if len(sys.argv) > 3 else decoder.ROOT / "data" / "bridge-state-usb.json"
    dec = decoder.Decoder(decoder.get_key(), state, events, site=site)
    prev_raw = None
    banner("TrueSignal: placa reală pe USB. Apasă butonul D6 pentru un mesaj.")
    with serial.Serial(sys.argv[1], 9600, timeout=1) as ser:
        while True:
            line = ser.readline().decode("utf-8", errors="replace").strip()
            if not line:
                continue
            if line.startswith(("Light", "Temperature", "Counter")):
                print(f"{DIM}  placa: {line}{END}", flush=True)
            m = decoder.SERIAL_LINE.search(line)
            if not m:
                continue
            raw = m.group(1).upper()
            banner("1. Mesaj real de la placă, semnat HMAC")
            show(dec.handle(raw), "placa")
            time.sleep(1.5)
            tampered = bytearray(bytes.fromhex(raw))
            tampered[6] = (tampered[6] + 200) % 256  # atacatorul schimbă lumina
            banner("2. Atacator: același mesaj, un octet schimbat (lumina)", RED)
            show(dec.handle(tampered.hex().upper(), simulated=True), "atacator")
            if prev_raw and prev_raw != raw:
                time.sleep(1.5)
                banner("3. Atacator: retrimite mesajul anterior, corect semnat", RED)
                show(dec.handle(prev_raw, simulated=True), "atacator")
            prev_raw = raw


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print()
