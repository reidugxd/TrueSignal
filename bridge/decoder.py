"""Decodorul TrueSignal: verifică mesajele Kineis și scrie evenimente `kineis`.

Respinge mesajele modificate (HMAC greșit) și pe cele repetate (contor vechi).
Evenimentele merg în data/events/kineis.jsonl, după contracts/README.md.

Intrări:
  python bridge/decoder.py hex 0A0B...            un singur mesaj
  python bridge/decoder.py stdin                   câte un mesaj pe linie: hex sau JSON {"raw": "...", "time": "...", "simulated": true}
  python bridge/decoder.py serial /dev/cu.usbserial-XXXX   citește ce tipărește placa pe USB (test fără satelit)
  python bridge/decoder.py att                     citește singur valoarea `raw` de pe platforma Verhaert (vezi att_source.py)

Opțiuni: --events FIȘIER, --state FIȘIER, --site LOC (implicit DEVICE_SITE din .env), de exemplu dobrogea-wind.
Mesajele simulate folosesc o stare separată: --state data/bridge-state-sim.json.

Starea (ultimul contor acceptat) e legată de cheie. Cu o cheie nouă (make_key.py --rotate),
decodorul pornește singur de la zero, iar mesajele vechi sunt respinse oricum, pentru că au HMAC-ul cheii vechi.
Nu există resetare manuală: ar redeschide repetarea mesajelor capturate.

Cheia: KINEIS_HMAC_KEY (hex) din mediu sau din .env din rădăcina repo-ului.
Locul: DEVICE_LAT și DEVICE_LON, la fel.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time as _time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ts_payload  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EVENTS = ROOT / "data" / "events" / "kineis.jsonl"
DEFAULT_STATE = ROOT / "data" / "bridge-state.json"
SERIAL_LINE = re.compile(r"payload:\s*([0-9A-Fa-f]{46})\b")
SITE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

DUPLICATE_WINDOW_S = 600      # același mesaj, primit din nou în 10 minute: duplicat de rețea, nu atac
FAILURE_WINDOW_S = 3600       # fereastra pentru numărarea eșecurilor HMAC
FAILURE_THRESHOLD = 5         # de la atâtea eșecuri pe oră, motivul spune „posibilă sondare”


class DecoderError(Exception):
    """Problemă de configurare sau stare: decodorul nu poate decide în siguranță."""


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


def check_key(key: bytes) -> bytes:
    if len(key) < 16:
        raise DecoderError("KINEIS_HMAC_KEY e prea scurtă (minim 16 octeți)")
    if len(set(key)) == 1:
        raise DecoderError("KINEIS_HMAC_KEY are toți octeții la fel (de exemplu zerouri din model); rulează bridge/make_key.py")
    return key


def get_key() -> bytes:
    raw = os.environ.get("KINEIS_HMAC_KEY", "")
    if not raw:
        sys.exit("EROARE: lipsește KINEIS_HMAC_KEY în .env (rulează bridge/make_key.py)")
    try:
        return check_key(bytes.fromhex(raw))
    except ValueError:
        sys.exit("EROARE: KINEIS_HMAC_KEY nu e hex valid")
    except DecoderError as exc:
        sys.exit(f"EROARE: {exc}")


def key_id(key: bytes) -> str:
    """Amprenta publică a cheii: leagă starea de cheie fără să dezvăluie cheia."""
    return hashlib.sha256(b"truesignal-key-id" + key).hexdigest()[:16]


def get_location() -> tuple[float | None, float | None]:
    try:
        return float(os.environ["DEVICE_LAT"]), float(os.environ["DEVICE_LON"])
    except (KeyError, ValueError):
        return None, None


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Decoder:
    def __init__(self, key: bytes, state_path: Path, events_path: Path, clock=_time.time,
                 site: str | None = None):
        if site is not None and not SITE_RE.match(site):
            raise DecoderError(f"site invalid: {site!r} (litere mici, cifre și cratimă, de exemplu dobrogea-wind)")
        self.site = site
        self.key = check_key(key)
        self.key_id = key_id(key)
        self.state_path = state_path
        self.events_path = events_path
        self.clock = clock
        self.lat, self.lon = get_location()
        self.last_counter = -1
        self.last_raw = ""
        self.last_accepted_at = 0.0
        self.failures: list[float] = []
        self.notice = ""
        self._load_state()

    def _load_state(self) -> None:
        if not self.state_path.exists():
            return
        try:
            state = json.loads(self.state_path.read_text())
            if not isinstance(state, dict):
                raise TypeError("nu e obiect JSON")
            stored_key = state.get("key_id")
            if stored_key != self.key_id:
                # Cheie nouă: mesajele semnate cu cheia veche nu mai trec HMAC, deci contorul poate reporni.
                self.notice = "Cheie nouă față de starea salvată: contorul pornește de la zero."
                return
            self.last_counter = int(state["last_counter"])
            self.last_raw = str(state.get("last_raw", ""))
            self.last_accepted_at = float(state.get("last_accepted_at", 0))
        except (ValueError, KeyError, TypeError) as exc:
            raise DecoderError(
                f"starea decodorului ({self.state_path}) e coruptă: {exc}. "
                "Nu pornesc, ca să nu accept iar mesaje vechi. Rotește cheia (make_key.py --rotate) "
                "și reprogramează placa, apoi șterge fișierul de stare."
            ) from None

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "key_id": self.key_id,
            "last_counter": self.last_counter,
            "last_raw": self.last_raw,
            "last_accepted_at": self.last_accepted_at,
        }))
        tmp.replace(self.state_path)

    def _reject(self, event: dict, details: dict, reason: str, reason_en: str,
                hmac_failure: bool = False) -> dict:
        if hmac_failure:
            now = self.clock()
            self.failures = [t for t in self.failures if now - t < FAILURE_WINDOW_S] + [now]
            if len(self.failures) >= FAILURE_THRESHOLD:
                n = len(self.failures)
                reason += f"; {n} eșecuri HMAC în ultima oră (posibilă sondare sau cheie greșită)"
                reason_en += f"; {n} HMAC failures in the last hour (possible probing or wrong key)"
        return {**event, "status": "alert", "reason": reason,
                "details": {**details, "verified": False, "reason_en": reason_en}}

    def check(self, raw_hex: str, time: str | None = None, simulated: bool = False) -> dict | None:
        """Verifică un mesaj și întoarce evenimentul. None pentru un duplicat de rețea, care se ignoră."""
        raw_norm = raw_hex.strip().upper()
        details: dict = {"raw": raw_norm}
        if simulated:
            details["simulated"] = True
        if time:
            # Ora din intrare nu e semnată: placa nu are ceas. O marcăm.
            details["time_unsigned"] = True
        event = {"time": time or now_utc(), "source": "kineis"}
        if self.site:
            event["site"] = self.site
        if self.lat is not None:
            event["lat"], event["lon"] = self.lat, self.lon

        try:
            data = ts_payload.from_hex(raw_hex)
            reading = ts_payload.parse(data)
        except ValueError as exc:
            try:
                n = len(bytes.fromhex(raw_hex.strip().replace(" ", "")))
                en = f"Message rejected: invalid format ({n} bytes, expected {ts_payload.PAYLOAD_LEN})"
            except ValueError:
                en = "Message rejected: invalid format (not hex)"
            return self._reject(event, details, f"Mesaj respins: format invalid ({exc})", en)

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
            return self._reject(event, details, f"Mesaj respins: versiune necunoscută {reading.version}",
                                f"Message rejected: unknown format version {reading.version}")
        if not ts_payload.mac_ok(self.key, data):
            return self._reject(event, details, "Mesaj respins: HMAC invalid (modificat sau cheie greșită)",
                                "Message rejected: invalid HMAC (tampered or wrong key)",
                                hmac_failure=True)
        if reading.counter <= self.last_counter:
            if raw_norm == self.last_raw and self.clock() - self.last_accepted_at < DUPLICATE_WINDOW_S:
                return None
            return self._reject(
                event, details,
                f"Mesaj respins: repetat (contor {reading.counter}, ultimul acceptat {self.last_counter})",
                f"Message rejected: replay (counter {reading.counter}, last accepted {self.last_counter})")

        self.last_counter = reading.counter
        self.last_raw = raw_norm
        self.last_accepted_at = self.clock()
        self._save_state()

        problems = []  # (română, engleză)
        if reading.temperature_c is None:
            problems.append(("senzorul de temperatură nu a răspuns", "temperature sensor did not respond"))
        if reading.humidity is None:
            problems.append(("senzorul de umiditate nu a răspuns", "humidity sensor did not respond"))
        if reading.osnma == 2:
            problems.append(("dispozitivul raportează eșec OSNMA", "device reports OSNMA failure"))
        reason, reason_en = "HMAC valid, contor nou", "Valid HMAC, new counter"
        status = "ok"
        if problems:
            status = "warning"
            reason += "; " + "; ".join(ro for ro, _ in problems)
            reason_en += "; " + "; ".join(en for _, en in problems)
        return {**event, "status": status, "reason": reason,
                "details": {**details, "verified": True, "reason_en": reason_en}}

    def handle(self, raw_hex: str, time: str | None = None, simulated: bool = False) -> dict | None:
        event = self.check(raw_hex, time, simulated)
        if event is None:
            print("IGNORAT duplicat identic al ultimului mesaj acceptat", flush=True)
            return None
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
    parser.add_argument("mode", choices=["hex", "stdin", "serial", "att"])
    parser.add_argument("value", nargs="?", help="mesajul hex (hex) sau portul (serial)")
    parser.add_argument("--events", type=Path, default=DEFAULT_EVENTS)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--site", default=None, help="locul monitorizat (implicit DEVICE_SITE din .env)")
    parser.add_argument("--interval", type=float, default=20, help="att: secunde între citiri")
    parser.add_argument("--once", action="store_true", help="att: o singură citire, apoi ieșire")
    args = parser.parse_args(argv)

    load_env()
    site = args.site or os.environ.get("DEVICE_SITE") or None
    try:
        decoder = Decoder(get_key(), args.state, args.events, site=site)
    except DecoderError as exc:
        sys.exit(f"EROARE: {exc}")
    if decoder.notice:
        print(decoder.notice, file=sys.stderr)

    if args.mode == "hex":
        if not args.value:
            parser.error("dă mesajul hex")
        event = decoder.handle(args.value)
        return 0 if event is None or event["status"] in ("ok", "warning") else 1
    if args.mode == "att":
        import att_source
        seen = att_source.SeenAt(args.state.with_name("bridge-att-seen.json"))
        try:
            att_source.config()
        except att_source.AttError as exc:
            sys.exit(f"EROARE: {exc}")
        print("Citesc de pe platformă. Ctrl+C ca să ieși.", flush=True)
        try:
            # Ora vine de la platformă (momentul primirii), nu de la placă: decodorul o marchează nesemnată.
            att_source.poll(lambda raw, at: decoder.handle(raw, time=att_source.normalize_time(at)),
                            seen, args.interval, args.once)
        except KeyboardInterrupt:
            pass
        return 0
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
