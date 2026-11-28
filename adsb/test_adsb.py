"""Teste (fără rețea): .venv/bin/python -m unittest -v test_adsb   (merge și cu python3 din sistem)"""

import datetime as dt
import gzip
import io
import json
import sys
import tempfile
import types
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import adsb
import monitor

NOW = dt.datetime(2026, 11, 28, 10, 45, 0, tzinfo=dt.timezone.utc)


class FakeResp:
    def __init__(self, body: bytes, headers=None):
        self._b = body
        self.headers = headers or {}

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def raw(nic=8, nacp=9, **kw):
    a = {"hex": "abc123", "type": "adsb_icao", "flight": "TST1  ", "lat": 44.0, "lon": 29.0, "alt_baro": 34000,
         "seen_pos": 0.5, "nic": nic, "nac_p": nacp}
    a.update(kw)
    return {k: v for k, v in a.items() if v is not None}


def fleet(n_good, n_bad, n_none=0):
    acs = [adsb.parse_aircraft(raw()) for _ in range(n_good)]
    acs += [adsb.parse_aircraft(raw(nic=0, nacp=0)) for _ in range(n_bad)]
    acs += [adsb.parse_aircraft(raw(nic=None, nacp=None)) for _ in range(n_none)]
    return acs


class TestClassify(unittest.TestCase):
    def test_thresholds(self):
        self.assertFalse(adsb.classify(8, 9)[0])
        self.assertFalse(adsb.classify(7, 8)[0])        # exact pe prag: încă bun
        self.assertTrue(adsb.classify(6, 9)[0])
        self.assertTrue(adsb.classify(8, 7)[0])
        self.assertTrue(adsb.classify(0, 8)[0])
        d, why = adsb.classify(6, 6)
        self.assertTrue(d)
        self.assertIn("NIC 6", why)
        self.assertIn("NACp 6", why)

    def test_missing_fields_none(self):
        self.assertIsNone(adsb.classify(None, None)[0])
        a = adsb.parse_aircraft(raw(nic=None, nacp=None))
        self.assertIsNone(a["degraded"])
        self.assertTrue(a["why"])

    def test_interface_keys(self):
        a = adsb.parse_aircraft(raw())
        self.assertEqual(set(a), {"hex", "flight", "lat", "lon", "alt_baro", "nic", "nac_p", "seen_pos",
                                  "degraded", "why"})
        self.assertEqual(a["flight"], "TST1")
        self.assertIs(a["degraded"], False)

    def test_mlat_and_stale_excluded(self):
        self.assertIsNone(adsb.parse_aircraft(raw(type="mlat"))["degraded"])
        self.assertIsNone(adsb.parse_aircraft(raw(seen_pos=120))["degraded"])
        self.assertIsNone(adsb.parse_aircraft(raw(lat=None))["degraded"])


class TestSummarize(unittest.TestCase):
    def test_ok(self):
        s = adsb.summarize(fleet(15, 0), {"kp": 2, "storm": False})
        self.assertEqual(s["status"], "ok")
        self.assertEqual(s["n_degraded"], 0)
        self.assertTrue(s["reason_en"])

    def test_single_degraded_is_ok(self):
        s = adsb.summarize(fleet(19, 1), None)
        self.assertEqual(s["status"], "ok")
        self.assertEqual(len(s["degraded_positions"]), 1)

    def test_warning(self):
        s = adsb.summarize(fleet(18, 2), None)    # (2-1)/20 = 5 %
        self.assertEqual(s["status"], "warning")

    def test_alert(self):
        s = adsb.summarize(fleet(12, 6), None)
        self.assertEqual(s["status"], "alert")
        self.assertEqual(s["n_degraded"], 6)
        self.assertAlmostEqual(s["share_degraded"], 6 / 18, places=3)

    def test_high_share_few_aircraft_not_alert(self):
        s = adsb.summarize(fleet(3, 3), None)     # 6 avioane < MIN_ALERT_AIRCRAFT
        self.assertEqual(s["status"], "warning")

    def test_unknown_never_ok(self):
        for acs in ([], fleet(4, 0), fleet(2, 0, n_none=20)):
            s = adsb.summarize(acs, None)
            self.assertEqual(s["status"], "unknown")

    def test_storm_marks_but_keeps_alert(self):
        s = adsb.summarize(fleet(12, 6), {"kp": 6.33, "storm": True, "time": "x"})
        self.assertEqual(s["status"], "alert")
        self.assertTrue(s["possible_natural_cause"])
        self.assertIn("natural", s["reason"])
        s2 = adsb.summarize(fleet(15, 0), {"kp": 6.33, "storm": True})
        self.assertEqual(s2["status"], "ok")
        self.assertFalse(s2["possible_natural_cause"])

    def test_summary_keys(self):
        s = adsb.summarize(fleet(10, 0), None)
        for k in ("n_aircraft", "n_with_integrity", "n_degraded", "share_degraded", "status", "reason", "reason_en"):
            self.assertIn(k, s)


class TestKp(unittest.TestCase):
    def test_new_format(self):
        k = adsb.parse_kp([{"time_tag": "2026-11-28T00:00:00", "Kp": 4.0},
                           {"time_tag": "2026-11-28T03:00:00", "Kp": 5.33}])
        self.assertEqual(k, {"time": "2026-11-28T03:00:00Z", "kp": 5.33, "storm": True})

    def test_old_format(self):
        k = adsb.parse_kp([["time_tag", "Kp", "a_running", "station_count"],
                           ["2026-11-28 03:00:00.000", "2.67", "12", "8"]])
        self.assertEqual(k["time"], "2026-11-28T03:00:00Z")
        self.assertFalse(k["storm"])

    def test_empty(self):
        with self.assertRaises(adsb.FetchError):
            adsb.parse_kp([])


class TestFetch(unittest.TestCase):
    def test_fetch_point_request(self):
        body = json.dumps({"ac": [raw(), raw(nic=0, nacp=0)]}).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResp(body)) as m:
            acs = adsb.fetch_point(44.155, 28.64, 999)
        req = m.call_args[0][0]
        self.assertIn("/v2/point/44.1550/28.6400/250", req.full_url)   # raza limitată la 250 NM
        self.assertTrue(req.get_header("User-agent").startswith("TrueSignal"))
        self.assertEqual([a["degraded"] for a in acs], [False, True])

    def test_gzip_body(self):
        body = gzip.compress(json.dumps({"ac": [raw()]}).encode())
        with mock.patch("urllib.request.urlopen", return_value=FakeResp(body, {"Content-Encoding": "gzip"})):
            self.assertEqual(len(adsb.fetch_point(44, 28, 100)), 1)

    def test_http_429(self):
        err = urllib.error.HTTPError("u", 429, "Too Many", {"Retry-After": "3600"}, io.BytesIO(b""))
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(adsb.FetchError) as cm:
                adsb.fetch_point(44, 28, 100)
        self.assertEqual(cm.exception.status, 429)
        self.assertEqual(cm.exception.retry_after, 3600)

    def test_fetch_kp(self):
        body = json.dumps([{"time_tag": "2026-11-28T06:00:00", "Kp": 1.0}]).encode()
        with mock.patch("urllib.request.urlopen", return_value=FakeResp(body)):
            self.assertEqual(adsb.fetch_kp()["kp"], 1.0)


class TestMonitor(unittest.TestCase):
    def test_samples(self):
        ev = monitor.run_once("constanta-terminal", 150, "normal", now=NOW)
        self.assertEqual(ev["status"], "ok")
        self.assertTrue(ev["details"]["simulated"])
        ev = monitor.run_once("constanta-terminal", 150, "jammed", now=NOW)
        self.assertEqual(ev["status"], "alert")
        self.assertEqual(ev["source"], "adsb")
        self.assertEqual(ev["site"], "constanta-terminal")
        self.assertEqual((ev["lat"], ev["lon"]), (44.155, 28.64))
        self.assertEqual(ev["time"], "2026-11-28T10:45:00Z")
        d = ev["details"]
        for k in ("n_aircraft", "n_degraded", "radius_nm", "kp", "degraded_positions", "data_source", "reason_en"):
            self.assertIn(k, d)
        self.assertEqual(set(d["degraded_positions"][0]), {"lat", "lon", "nic", "nac_p", "flight"})

    def test_network_error_unknown(self):
        with mock.patch.object(adsb, "fetch_kp", side_effect=adsb.FetchError("kp jos")), \
             mock.patch.object(adsb, "fetch_point", side_effect=adsb.FetchError("HTTP 429", 429, 60)):
            ev = monitor.run_once("constanta-terminal", 150, now=NOW)
        self.assertEqual(ev["status"], "unknown")
        self.assertIn("adsb.lol", ev["reason"])
        self.assertEqual(ev["details"]["retry_after_s"], 60)
        self.assertEqual(ev["details"]["kp_error"], "kp jos")
        self.assertNotIn("simulated", ev["details"])

    def test_kp_failure_does_not_block(self):
        acs = fleet(12, 0)
        with mock.patch.object(adsb, "fetch_kp", side_effect=adsb.FetchError("x")), \
             mock.patch.object(adsb, "fetch_point", return_value=acs):
            ev = monitor.run_once("dobrogea-wind", 100, now=NOW)
        self.assertEqual(ev["status"], "ok")
        self.assertIsNone(ev["details"]["kp"])
        self.assertEqual((ev["lat"], ev["lon"]), (44.58, 28.55))

    def test_cli_writes_jsonl(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "ev" / "adsb.jsonl"
            with mock.patch("sys.stdout", new=io.StringIO()):
                monitor.main(["--site", "constanta-terminal", "--sample", "jammed", "--out", str(out)])
                monitor.main(["--site", "constanta-terminal", "--sample", "normal", "--once", "--out", str(out)])
            lines = [json.loads(x) for x in out.read_text().splitlines()]
        self.assertEqual([e["status"] for e in lines], ["alert", "ok"])

    def test_contract_samples_valid(self):
        p = Path(__file__).resolve().parent.parent / "contracts" / "samples" / "adsb.jsonl"
        for line in p.read_text(encoding="utf-8").splitlines():
            e = json.loads(line)
            self.assertEqual(e["source"], "adsb")
            self.assertIn(e["status"], ("ok", "warning", "alert", "unknown"))
            self.assertTrue(e["time"].endswith("Z"))
            self.assertIn("reason_en", e["details"])


class TestGpsjam(unittest.TestCase):
    CSV = "hex,count_good_aircraft,count_bad_aircraft\nA,10,0\nB,5,5\nC,50,2\nFAR,0,9\n"
    LL = {"A": (44.2, 28.7), "B": (43.9, 29.5), "C": (44.5, 28.0), "FAR": (55.0, 20.0)}

    def test_parse(self):
        r = adsb.parse_gpsjam(self.CSV, 44.155, 28.64, 200, lambda h: self.LL[h])
        self.assertEqual(r["n_hexes"], 3)
        self.assertEqual(r["n_red"], 1)       # B: (5-1)/10 = 40 %
        self.assertEqual(r["n_yellow"], 0)    # C: (2-1)/52 ≈ 1,9 %
        self.assertEqual(r["aircraft_bad"], 7)
        self.assertEqual(r["worst_hexes"][0]["hex"], "B")

    def test_region_with_fake_h3(self):
        fake = types.SimpleNamespace(cell_to_latlng=lambda h: self.LL[h])
        body = gzip.compress(self.CSV.encode())
        with mock.patch.dict(sys.modules, {"h3": fake}), \
             mock.patch("urllib.request.urlopen", return_value=FakeResp(body, {"Content-Encoding": "gzip"})) as m:
            r = adsb.gpsjam_region(dt.date(2026, 11, 27), 44.155, 28.64, 200)
        self.assertTrue(r["available"])
        self.assertIn("2026-11-27-h3_4.csv", m.call_args[0][0].full_url)

    def test_region_without_h3(self):
        with mock.patch.dict(sys.modules, {"h3": None}):
            r = adsb.gpsjam_region("2026-11-27", 44.155, 28.64, 200)
        self.assertFalse(r["available"])


if __name__ == "__main__":
    unittest.main()
