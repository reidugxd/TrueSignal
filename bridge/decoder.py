"""Decodorul TrueSignal: verifică mesajele Kineis și scrie evenimente `kineis`.

Respinge mesajele modificate (HMAC greșit) și pe cele repetate (contor vechi).
Evenimentele merg în data/events/kineis.jsonl, după contracts/README.md.

Intrări:
  python bridge/decoder.py hex 0A0B...            un singur mesaj
  python bridge/decoder.py stdin                   câte un mesaj pe linie: hex sau JSON {"raw": "...", "time": "...", "simulated": true}
  python bridge/decoder.py serial /dev/cu.usbserial-XXXX   citește ce tipărește placa pe USB (test fără satelit)

Opțiuni: --events FIȘIER, --state FIȘIER, --reset-state (uită contorul văzut, de exemplu după o placă nouă).
Cheia: KINEIS_HMAC_KEY (hex) din mediu sau din .env din rădăcina repo-ului.
Locul: DEVICE_LAT și DEVICE_LON, la fel.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ts_payload  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EVENTS = ROOT / "data" / "events" / "kineis.jsonl"
DEFAULT_STATE = ROOT / "data" / "bridge-state.json"
SERIAL_LINE = re.compile(r"payload:\s*([0-9A-Fa-f]{46})\b")


def load_env(path: Path = ROOT / ".env") -> None:
    """Citește .env fără dependențe. Valorile din mediu au prioritate."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def get_key() -> bytes:
    raw = os.environ.get("KINEIS_HMAC_KEY", "")
    if not raw:
        sys.exit("EROARE: lipsește KINEIS_HMAC_KEY în .env (rulează bridge/make_key.py)")
    try:
        key = bytes.fromhex(raw)
    except ValueError:
        sys.exit("EROARE: KINEIS_HMAC_KEY nu e hex valid")
    if len(key) < 16:
        sys.exit("EROARE: KINEIS_HMAC_KEY e prea scurtă (minim 16 octeți)")
    return key


def get_location() -> tuple[float | None, float | None]:
    try:
        return float(os.environ["DEVICE_LAT"]), float(os.environ["DEVICE_LON"])
    except (KeyError, ValueError):
        return None, None


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Decoder:
    def __init__(self, key: bytes, state_path: Path, events_path: Path):
        self.key = key
        self.state_path = state_path
        self.events_path = events_path
        self.lat, self.lon = get_location()
        self.last_counter = -1
        if state_path.exists():
            try:
                self.last_counter = int(json.loads(state_path.read_text())["last_counter"])
            except (ValueError, KeyError, TypeError):
                print("ATENȚIE: starea decodorului e coruptă, pornesc de la zero", file=sys.stderr)

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"last_counter": self.last_counter}))
        tmp.replace(self.state_path)

    def check(self, raw_hex: str, time: str | None = None, simulated: bool = False) -> dict:
        """Verifică un mesaj și întoarce evenimentul (fără să-l scrie)."""
        details: dict = {"raw": raw_hex.strip().upper()}
        if simulated:
            details["simulated"] = True
        event = {"time": time or now_utc(), "source": "kineis"}
        if self.lat is not None:
            event["lat"], event["lon"] = self.lat, self.lon

        try:
            data = ts_payload.from_hex(raw_hex)
            reading = ts_payload.parse(data)
        except ValueError as exc:
            return {**event, "status": "alert", "reason": f"Mesaj respins: format invalid ({exc})",
                    "details": {**details, "verified": False}}

        details.update({
            "light": reading.light,
            "counter": reading.counter,
            "temperature": reading.temperature_c,
            "humidity": reading.humidity,
            "pressure": reading.pressure_mbar,
            "sound": reading.sound,
            "potentiometer": reading.potentiometer,
            "osnma": ts_payload.OSNMA_NAMES.get(reading.osnma, "invalid"),
            "version": reading.version,
        })

        if reading.version != ts_payload.VERSION:
            return {**event, "status": "alert",
                    "reason": f"Mesaj respins: versiune necunoscută {reading.version}",
                    "details": {**details, "verified": False}}
        if not ts_payload.mac_ok(self.key, data):
            return {**event, "status": "alert", "reason": "Mesaj respins: HMAC invalid (modificat sau cheie greșită)",
                    "details": {**details, "verified": False}}
        if reading.counter <= self.last_counter:
            return {**event, "status": "alert",
                    "reason": f"Mesaj respins: repetat (contor {reading.counter}, ultimul acceptat {self.last_counter})",
                    "details": {**details, "verified": False}}

        self.last_counter = reading.counter
        self._save_state()
        reason = "HMAC valid, contor nou"
        if reading.osnma == 2:
            return {**event, "status": "warning", "reason": reason + "; dispozitivul raportează eșec OSNMA",
                    "details": {**details, "verified": True}}
        return {**event, "status": "ok", "reason": reason, "details": {**details, "verified": True}}

    def handle(self, raw_hex: str, time: str | None = None, simulated: bool = False) -> dict:
        event = self.check(raw_hex, time, simulated)
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        with self.events_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
        print(f"{event['status'].upper():7} {event['reason']}", flush=True)
        return event


def parse_input_line(line: str) -> tuple[str, str | None, bool] | None:
    line = line.strip()
    if not line:
        return None
    if line.startswith("{"):
        obj = json.loads(line)
        return str(obj["raw"]), obj.get("time"), bool(obj.get("simulated", False))
    return line, None, False


def run_serial(decoder: Decoder, port: str) -> None:
    try:
        import serial  # pyserial
    except ImportError:
        sys.exit("EROARE: lipsește pyserial (uv pip install -r bridge/requirements.txt)")
    with serial.Serial(port, 9600, timeout=1) as ser:
        print(f"Ascult pe {port}. Ctrl+C ca să ieși.", flush=True)
        while True:
            text = ser.readline().decode("utf-8", errors="replace").strip()
            if not text:
                continue
            print(f"  placa: {text}", flush=True)
            match = SERIAL_LINE.search(text)
            if match:
                decoder.handle(match.group(1))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["hex", "stdin", "serial"])
    parser.add_argument("value", nargs="?", help="mesajul hex (hex) sau portul (serial)")
    parser.add_argument("--events", type=Path, default=DEFAULT_EVENTS)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--reset-state", action="store_true")
    args = parser.parse_args(argv)

    load_env()
    if args.reset_state and args.state.exists():
        args.state.unlink()
    decoder = Decoder(get_key(), args.state, args.events)

    if args.mode == "hex":
        if not args.value:
            parser.error("dă mesajul hex")
        event = decoder.handle(args.value)
        return 0 if event["status"] in ("ok", "warning") else 1
    if args.mode == "serial":
        if not args.value:
            parser.error("dă portul serial, de exemplu /dev/cu.usbserial-XXXX")
        try:
            run_serial(decoder, args.value)
        except KeyboardInterrupt:
            pass
        return 0
    for line in sys.stdin:
        try:
            item = parse_input_line(line)
        except (ValueError, KeyError) as exc:
            print(f"ATENȚIE: linie ignorată ({exc})", file=sys.stderr)
            continue
        if item:
            decoder.handle(*item)
    return 0


if __name__ == "__main__":
    sys.exit(main())
