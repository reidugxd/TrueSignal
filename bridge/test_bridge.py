"""Teste pentru decodor și pentru potrivirea cu firmware-ul.

  python3 -m unittest bridge/test_bridge.py -v

Nu folosesc cheia reală și nu scriu în data/: totul se face în foldere temporare.
Testul de firmware compilează codul C de pe placă cu clang, pe Mac; fără clang e sărit.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import decoder  # noqa: E402
import ts_payload  # noqa: E402

FIRMWARE = HERE.parent / "firmware"
KEY = bytes(range(32))


def sample(counter: int, light: int = 200, key: bytes = KEY) -> bytes:
    return ts_payload.build(key, temperature_c=21.5, humidity=45, pressure_mbar=1013,
                            light=light, sound=30, potentiometer=128, counter=counter)


class DecoderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        os.environ["DEVICE_LAT"], os.environ["DEVICE_LON"] = "44.43", "26.10"
        self.dec = decoder.Decoder(KEY, self.tmp / "state.json", self.tmp / "kineis.jsonl")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_length_is_23(self):
        self.assertEqual(len(sample(1)), 23)

    def test_good_message_accepted(self):
        ev = self.dec.handle(sample(1).hex())
        self.assertEqual(ev["status"], "ok")
        self.assertEqual(ev["details"]["light"], 200)
        self.assertEqual(ev["details"]["counter"], 1)
        self.assertTrue(ev["details"]["verified"])
        self.assertEqual((ev["lat"], ev["lon"]), (44.43, 26.10))

    def test_every_modified_byte_rejected(self):
        good = sample(5)
        for i in range(23):
            if i == 22:
                continue  # versiunea are propriul test
            bad = bytearray(good)
            bad[i] ^= 0x01
            dec = decoder.Decoder(KEY, self.tmp / f"s{i}.json", self.tmp / "k.jsonl")
            ev = dec.check(bytes(bad).hex())
            self.assertEqual(ev["status"], "alert", f"octetul {i} modificat a trecut")
            self.assertFalse(ev["details"]["verified"])

    def test_wrong_version_rejected(self):
        bad = bytearray(sample(5))
        bad[22] = 9
        self.assertIn("versiune", self.dec.check(bytes(bad).hex())["reason"])

    def test_replay_rejected(self):
        msg = sample(7).hex()
        self.assertEqual(self.dec.handle(msg)["status"], "ok")
        self.assertEqual(self.dec.handle(sample(8).hex())["status"], "ok")
        ev = self.dec.handle(msg)
        self.assertEqual(ev["status"], "alert")
        self.assertIn("repetat", ev["reason"])

    def test_older_counter_rejected(self):
        self.dec.handle(sample(10).hex())
        self.assertEqual(self.dec.handle(sample(9).hex())["status"], "alert")
        self.assertEqual(self.dec.handle(sample(11).hex())["status"], "ok")

    def test_replay_rejected_after_restart(self):
        msg = sample(3).hex()
        self.dec.handle(msg)
        self.dec.handle(sample(4).hex())
        again = decoder.Decoder(KEY, self.tmp / "state.json", self.tmp / "kineis.jsonl")
        self.assertEqual(again.handle(msg)["status"], "alert")

    def test_rejected_message_does_not_advance_counter(self):
        self.dec.handle(sample(1).hex())
        forged = bytearray(sample(1000))
        forged[13] ^= 0xFF
        self.assertEqual(self.dec.handle(bytes(forged).hex())["status"], "alert")
        self.assertEqual(self.dec.handle(sample(2).hex())["status"], "ok")

    def test_wrong_key_rejected(self):
        other = sample(1, key=b"\x99" * 32)
        self.assertIn("HMAC", self.dec.check(other.hex())["reason"])

    def test_bad_format_rejected(self):
        self.assertEqual(self.dec.check("ABCD")["status"], "alert")
        self.assertEqual(self.dec.check("ZZ" * 23)["status"], "alert")

    def test_osnma_fail_is_warning(self):
        msg = ts_payload.build(KEY, temperature_c=1, humidity=1, pressure_mbar=1, light=1,
                               sound=1, potentiometer=1, counter=1, osnma=2)
        self.assertEqual(self.dec.check(msg.hex())["status"], "warning")

    def test_events_follow_contract(self):
        self.dec.handle(sample(2).hex(), time="2026-11-28T10:00:00Z", simulated=True)
        self.dec.handle(sample(1).hex())
        lines = (self.tmp / "kineis.jsonl").read_text().splitlines()
        self.assertEqual(len(lines), 2)
        for text in lines:
            ev = json.loads(text)
            self.assertEqual(ev["source"], "kineis")
            self.assertIn(ev["status"], {"ok", "warning", "alert", "unknown"})
            self.assertTrue(ev["time"].endswith("Z"))
            self.assertIn("light", ev["details"])
            self.assertIn("counter", ev["details"])
        self.assertTrue(json.loads(lines[0])["details"]["simulated"])

    # --- reparații după SEC (security/findings.md) ---

    def test_corrupt_state_stops_decoder(self):  # F2
        (self.tmp / "bad.json").write_text("{nu e json")
        with self.assertRaises(decoder.DecoderError):
            decoder.Decoder(KEY, self.tmp / "bad.json", self.tmp / "k.jsonl")

    def test_state_without_counter_stops_decoder(self):  # F2
        (self.tmp / "bad.json").write_text(json.dumps({"key_id": decoder.key_id(KEY)}))
        with self.assertRaises(decoder.DecoderError):
            decoder.Decoder(KEY, self.tmp / "bad.json", self.tmp / "k.jsonl")

    def test_new_key_restarts_counter_and_old_messages_fail(self):  # F3
        old = sample(50).hex()
        self.dec.handle(old)
        new_key = bytes(range(100, 132))
        dec2 = decoder.Decoder(new_key, self.tmp / "state.json", self.tmp / "kineis.jsonl")
        self.assertEqual(dec2.last_counter, -1)
        self.assertIn("HMAC", dec2.check(old)["reason"])
        self.assertEqual(dec2.check(sample(1, key=new_key).hex())["status"], "ok")

    def test_duplicate_within_window_ignored(self):  # F4
        clock = [1000.0]
        dec = decoder.Decoder(KEY, self.tmp / "d.json", self.tmp / "k.jsonl", clock=lambda: clock[0])
        msg = sample(3).hex()
        self.assertEqual(dec.handle(msg)["status"], "ok")
        clock[0] += 60
        self.assertIsNone(dec.handle(msg))
        clock[0] += decoder.DUPLICATE_WINDOW_S
        self.assertEqual(dec.handle(msg)["status"], "alert")

    def test_older_message_is_never_a_duplicate(self):  # F4
        self.dec.handle(sample(1).hex())
        self.dec.handle(sample(2).hex())
        self.assertEqual(self.dec.handle(sample(1).hex())["status"], "alert")

    def test_input_time_marked_unsigned(self):  # F5
        ev = self.dec.check(sample(1).hex(), time="2026-11-28T10:00:00Z")
        self.assertTrue(ev["details"]["time_unsigned"])
        self.assertNotIn("time_unsigned", self.dec.check(sample(2).hex())["details"])

    def test_constant_key_rejected(self):  # F6
        for bad in (bytes(32), b"\xff" * 32):
            with self.assertRaises(decoder.DecoderError):
                decoder.Decoder(bad, self.tmp / "z.json", self.tmp / "k.jsonl")

    def test_missing_sensor_is_warning(self):  # F8
        msg = ts_payload.build(KEY, temperature_c=None, humidity=None, pressure_mbar=1000,
                               light=100, sound=1, potentiometer=1, counter=1)
        ev = self.dec.check(msg.hex())
        self.assertEqual(ev["status"], "warning")
        self.assertIsNone(ev["details"]["temperature"])
        self.assertIn("nu a răspuns", ev["reason"])

    def test_many_hmac_failures_flagged(self):  # F9
        forged = bytearray(sample(1))
        forged[13] ^= 1
        reasons = [self.dec.check(bytes(forged).hex())["reason"] for _ in range(decoder.FAILURE_THRESHOLD)]
        self.assertNotIn("sondare", reasons[0])
        self.assertIn("sondare", reasons[-1])

    def test_site_added_to_events(self):
        dec = decoder.Decoder(KEY, self.tmp / "s.json", self.tmp / "k.jsonl", site="dobrogea-wind")
        self.assertEqual(dec.check(sample(1).hex())["site"], "dobrogea-wind")
        self.assertNotIn("site", self.dec.check(sample(1).hex()))

    def test_invalid_site_rejected(self):
        with self.assertRaises(decoder.DecoderError):
            decoder.Decoder(KEY, self.tmp / "s.json", self.tmp / "k.jsonl", site="Dobrogea Wind!")

    def test_every_event_has_reason_en(self):
        forged = bytearray(sample(9)); forged[13] ^= 1
        missing = ts_payload.build(KEY, temperature_c=None, humidity=1, pressure_mbar=1, light=1,
                                   sound=1, potentiometer=1, counter=20)
        cases = {
            "ok": sample(10).hex(), "hmac": bytes(forged).hex(), "replay": sample(10).hex(),
            "format": "ABCD", "warning": missing.hex(),
        }
        seen = {}
        clock = [0.0]
        dec = decoder.Decoder(KEY, self.tmp / "en.json", self.tmp / "en.jsonl", clock=lambda: clock[0])
        for name, raw in cases.items():
            clock[0] += decoder.DUPLICATE_WINDOW_S + 1
            ev = dec.check(raw)
            en = ev["details"]["reason_en"]
            self.assertTrue(en.isascii() and en, f"{name}: {en!r}")
            seen[name] = (ev["status"], en)
        self.assertEqual(seen["ok"], ("ok", "Valid HMAC, new counter"))
        self.assertIn("invalid HMAC", seen["hmac"][1])
        self.assertIn("replay", seen["replay"][1])
        self.assertIn("did not respond", seen["warning"][1])

    def test_serial_line_pattern(self):
        hexpay = sample(1).hex().upper()
        text = f"Kineis - Powering on KIM1 and attempting to send payload: {hexpay}"
        self.assertEqual(decoder.SERIAL_LINE.search(text).group(1), hexpay)


class AttSourceTest(unittest.TestCase):
    """Citirea de pe platformă: un server HTTP fals, local, în locul API-ului AllThingsTalk."""

    def setUp(self):
        import http.server, threading
        import att_source
        self.att = att_source
        self.tmp = Path(tempfile.mkdtemp())
        self.state = {"value": None, "at": None, "status": 200, "auth": None}
        test = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                test.state["auth"] = self.headers.get("Authorization")
                if test.state["status"] != 200:
                    self.send_response(test.state["status"]); self.end_headers(); return
                body = json.dumps([
                    {"name": "light", "state": {"value": 10, "at": "2026-11-28T10:00:00Z"}},
                    {"name": "raw", "state": {"value": test.state["value"], "at": test.state["at"]}},
                ]).encode()
                self.send_response(200); self.send_header("Content-Type", "application/json")
                self.end_headers(); self.wfile.write(body)

            def log_message(self, *a):
                pass

        self.server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.api = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        shutil.rmtree(self.tmp)

    def fetch(self):
        return self.att.fetch_raw(self.api, "dev1", "tok-test")

    def test_reads_raw_with_bearer_token(self):
        self.state.update(value="AB" * 23, at="2026-11-28T10:01:02.345Z")
        self.assertEqual(self.fetch(), ("AB" * 23, "2026-11-28T10:01:02.345Z"))
        self.assertEqual(self.state["auth"], "Bearer tok-test")

    def test_no_value_yet(self):
        self.assertIsNone(self.fetch())

    def test_http_error_is_reported(self):
        self.state["status"] = 401
        with self.assertRaises(self.att.AttError):
            self.fetch()

    def test_same_message_sent_to_decoder_once_even_after_restart(self):
        dec = decoder.Decoder(KEY, self.tmp / "s.json", self.tmp / "k.jsonl")
        msg = sample(5).hex().upper()
        self.state.update(value=msg, at="2026-11-28T10:00:00Z")
        handled = []
        seen = self.att.SeenAt(self.tmp / "seen.json")
        h = lambda raw, at: handled.append(dec.handle(raw, time=self.att.normalize_time(at)))
        for _ in range(3):
            self.att.poll(h, seen, once=True, fetch=self.fetch)
        seen2 = self.att.SeenAt(self.tmp / "seen.json")
        self.att.poll(h, seen2, once=True, fetch=self.fetch)
        self.assertEqual(len(handled), 1)
        self.assertEqual(handled[0]["status"], "ok")
        self.assertTrue(handled[0]["details"]["time_unsigned"])
        self.state.update(value=sample(6).hex(), at="2026-11-28T10:05:00Z")
        self.att.poll(h, seen2, once=True, fetch=self.fetch)
        self.assertEqual([e["status"] for e in handled], ["ok", "ok"])

    def test_normalize_time(self):
        self.assertEqual(self.att.normalize_time("2026-11-28T10:01:02.345Z"), "2026-11-28T10:01:02Z")
        self.assertEqual(self.att.normalize_time("2026-11-28T12:01:02+02:00"), "2026-11-28T10:01:02Z")
        self.assertEqual(self.att.normalize_time("nu e o dată"), "nu e o dată")


@unittest.skipUnless(shutil.which("clang") or shutil.which("cc"), "fără compilator C")
class FirmwareMatchTest(unittest.TestCase):
    """Codul C de pe placă și Python-ul trebuie să dea exact aceiași octeți."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        exe = cls.tmp / "native_vectors"
        cc = shutil.which("clang") or shutil.which("cc")
        subprocess.run([cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-O2", "-o", str(exe),
                        str(FIRMWARE / "test" / "native_vectors.c"),
                        str(FIRMWARE / "TrueSignal" / "ts_payload.c")], check=True)
        out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout
        cls.vectors = dict(line.split(" ", 1) for line in out.strip().splitlines())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_rfc4231_case2(self):
        self.assertEqual(self.vectors["rfc4231_2"],
                         "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843")

    def test_rfc4231_case6(self):
        self.assertEqual(self.vectors["rfc4231_6"],
                         "60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54")

    def test_payload_a_matches_python(self):
        py = ts_payload.build(KEY, temperature_c=21.5, humidity=45, pressure_mbar=1013,
                              light=200, sound=30, potentiometer=128, counter=42, osnma=0)
        self.assertEqual(self.vectors["payload_a"], py.hex().upper())

    def test_payload_b_matches_python(self):
        py = ts_payload.build(KEY, temperature_c=-5.75, humidity=99, pressure_mbar=980,
                              light=0, sound=255, potentiometer=1, counter=4000000000, osnma=2)
        self.assertEqual(self.vectors["payload_b"], py.hex().upper())

    def test_payload_missing_sensor_matches_python(self):
        py = ts_payload.build(KEY, temperature_c=None, humidity=None, pressure_mbar=0,
                              light=7, sound=8, potentiometer=9, counter=1, osnma=0)
        self.assertEqual(self.vectors["payload_c"], py.hex().upper())

    def test_python_hmac_is_standard(self):
        mac = hmac.new(b"Jefe", b"what do ya want for nothing?", hashlib.sha256).hexdigest()
        self.assertEqual(mac, self.vectors["rfc4231_2"])


if __name__ == "__main__":
    unittest.main()
