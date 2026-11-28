"""Teste: .venv/bin/python -m unittest -v test_maritime"""

import argparse
import datetime as dt
import io
import json
import os
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import gfw

NOW = dt.datetime(2026, 11, 27, 18, 0, 0, tzinfo=dt.timezone.utc)
FAKE_TOKEN = "tok-SECRET-123"  # gitleaks:allow (token fals de test)


def args(**kw):
    base = {"days": 14, "sample": None, "out": None, "replace": True}
    base.update(kw)
    return argparse.Namespace(**base)


def resp(rows):
    return {"entries": [{"public-global-sar-presence:v3.0": rows}], "limit": None, "metadata": {},
            "nextOffset": None, "offset": None, "total": len(rows)}


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self.content = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.text = self.content.decode(errors="replace")

    def json(self):
        return json.loads(self.content)


class FakeSession:
    """Înregistrează cererile și întoarce răspunsurile date, în ordine."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, url, params=None, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": params, "json": json, "headers": headers})
        return self.responses.pop(0)

    def get(self, url, headers=None, timeout=None):
        self.calls.append({"url": url, "headers": headers})
        return self.responses.pop(0)


class SampleTest(unittest.TestCase):
    def test_normal_is_ok(self):
        ev = gfw.run(args(sample="normal"), now=NOW)
        self.assertEqual([e["status"] for e in ev], ["ok", "ok"])
        for e in ev:
            self.assertEqual(e["source"], "maritime")
            self.assertEqual(e["site"], "constanta-terminal")
            d = e["details"]
            self.assertEqual(d["method"], "gfw")
            self.assertTrue(d["simulated"])
            self.assertEqual(d["without_ais"], 0)
            self.assertEqual(d["detections"], d["with_ais"])
            self.assertEqual(d["pass_time"], e["time"])
            self.assertEqual(d["without_ais_positions"], [])
            self.assertTrue(d.get("reason_en"))

    def test_dark_is_warning_with_positions(self):
        ev = gfw.run(args(sample="dark"), now=NOW)
        self.assertEqual([e["status"] for e in ev], ["ok", "warning"])
        d = ev[1]["details"]
        self.assertEqual((d["detections"], d["with_ais"], d["without_ais"]), (5, 3, 2))
        self.assertEqual(d["without_ais_positions"][0], {"lat": 44.10, "lon": 28.88, "detections": 1})
        self.assertIn("nu e automat un atac", ev[1]["reason"])
        self.assertEqual(d["reason_en"], "Sentinel-1 pass 2026-11-19 15 UTC: 2 of 5 vessels detected without AIS "
                         "in port/anchorage (to check: AIS off, small or state vessel, or missed match; "
                         "not automatically an attack)")
        self.assertEqual(ev[1]["time"], "2026-11-19T15:00:00Z")

    def test_samples_are_marked_simulated(self):
        for name in ("normal", "dark"):
            s = gfw.load_sample(name)
            self.assertTrue(s["_truesignal"]["simulated"])


class NoDataTest(unittest.TestCase):
    def test_no_token_is_unknown(self):
        with mock.patch.dict(os.environ, {"GFW_API_TOKEN": ""}), mock.patch.object(gfw, "load_token", return_value=None):
            ev = gfw.run(args(), now=NOW)
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["status"], "unknown")
        self.assertIn("GFW_API_TOKEN", ev[0]["reason"])
        self.assertIn("GFW_API_TOKEN", ev[0]["details"]["reason_en"])
        self.assertNotIn("simulated", ev[0]["details"])

    def test_empty_response_is_unknown_not_ok(self):
        ev = gfw.build_events([], [], dt.date(2026, 11, 1), dt.date(2026, 11, 14), "x", False, NOW)
        self.assertEqual([e["status"] for e in ev], ["unknown"])
        self.assertTrue(ev[0]["details"].get("reason_en"))

    def test_rows_without_detections_are_ignored(self):
        rows = [{"date": "2026-11-16T04", "detections": 0, "lat": 44.1, "lon": 28.8}, {"date": "bad", "detections": 1}]
        ev = gfw.build_events(rows, [], dt.date(2026, 11, 1), dt.date(2026, 11, 14), "x", False, NOW)
        self.assertEqual(ev[0]["status"], "unknown")
        self.assertEqual(ev[0]["details"]["rows_skipped"], 2)

    def test_api_error_is_unknown_and_hides_token(self):
        s = FakeSession([FakeResponse(403, {"message": f"Insufficient permissions {FAKE_TOKEN}"})])
        with mock.patch.object(gfw, "load_token", return_value=FAKE_TOKEN):
            ev = gfw.run(args(), now=NOW, session=s)
        self.assertEqual(ev[0]["status"], "unknown")
        self.assertIn("HTTP 403", ev[0]["reason"])
        self.assertIn("HTTP 403", ev[0]["details"]["reason_en"])
        self.assertNotIn(FAKE_TOKEN, json.dumps(ev))

    def test_malformed_response_is_unknown(self):
        s = FakeSession([FakeResponse(200, {"oops": 1})])
        with mock.patch.object(gfw, "load_token", return_value=FAKE_TOKEN):
            ev = gfw.run(args(), now=NOW, session=s)
        self.assertEqual(ev[0]["status"], "unknown")


class ApiTest(unittest.TestCase):
    def test_request_shape(self):
        s = FakeSession([FakeResponse(200, resp([{"date": "2026-11-16T04", "detections": 2, "lat": 44.1, "lon": 28.8,
                                                  "vesselId": "a"}])),
                         FakeResponse(200, resp([]))])
        with mock.patch.object(gfw, "load_token", return_value=FAKE_TOKEN):
            ev = gfw.run(args(days=10), now=NOW, session=s)
        self.assertEqual([e["status"] for e in ev], ["ok"])
        self.assertEqual(ev[0]["details"]["with_ais"], 2)
        c0, c1 = s.calls
        self.assertEqual(c0["url"], gfw.API)
        self.assertEqual(c0["headers"]["Authorization"], f"Bearer {FAKE_TOKEN}")
        self.assertEqual(c0["params"]["datasets[0]"], "public-global-sar-presence:latest")
        self.assertEqual(c0["params"]["filters[0]"], "matched='true'")
        self.assertEqual(c1["params"]["filters[0]"], "matched='false'")
        self.assertEqual(c0["params"]["date-range"], "2026-11-17,2026-11-27")
        self.assertEqual(c0["json"]["geojson"]["features"][0]["geometry"]["type"], "Polygon")

    def test_422_retries_with_geojson_as_string(self):
        s = FakeSession([FakeResponse(422, {"message": "geojson must be a string"}), FakeResponse(200, resp([]))])
        out = gfw.fetch(FAKE_TOKEN, dt.date(2026, 11, 1), dt.date(2026, 11, 2), True, session=s)
        self.assertEqual(out["entries"], [{"public-global-sar-presence:v3.0": []}])
        self.assertIsInstance(s.calls[1]["json"]["geojson"], str)

    def test_zip_response(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("caveats.txt", "x")
            z.writestr("layer-activity-data-0/public-global-sar-presence.json", json.dumps(resp([])))
        s = FakeSession([FakeResponse(200, buf.getvalue())])
        out = gfw.fetch(FAKE_TOKEN, dt.date(2026, 11, 1), dt.date(2026, 11, 2), True, session=s)
        self.assertIn("entries", out)


class ParseTest(unittest.TestCase):
    def test_rows_nested_and_flat(self):
        self.assertEqual(len(gfw.rows(resp([{"date": "2026-11-16T04", "detections": 1}]))), 1)
        self.assertEqual(len(gfw.rows({"entries": [{"date": "2026-11-16", "detections": 1}]})), 1)
        with self.assertRaises(ValueError):
            gfw.rows({"total": 0})

    def test_real_shape_27nov(self):
        # Forma văzută pe API-ul real pe 27.11.2026: cheia v5.0, `date` cu spațiu, `flag` gol la nepotrivite,
        # și `null` în loc de listă când nu sunt date.
        r = {"total": 1, "limit": None, "offset": None, "nextOffset": None, "metadata": {},
             "entries": [{"public-global-sar-presence:v5.0": [
                 {"date": "2026-11-17 04:00", "detections": 2, "flag": "PAN", "lat": 44.1, "lon": 28.87, "vesselIDs": 2}]}]}
        u = {"entries": [{"public-global-sar-presence:v5.0": [
            {"date": "2026-11-17 04:00", "detections": 1, "flag": "", "lat": 44.09, "lon": 28.72, "vesselIDs": 1}]}]}
        self.assertEqual(gfw.rows({"entries": [{"public-global-sar-presence:v5.0": None}]}), [])
        ev = gfw.build_events(gfw.rows(r), gfw.rows(u), dt.date(2026, 11, 13), dt.date(2026, 11, 27), "x", False, NOW)
        self.assertEqual(len(ev), 1)
        e = ev[0]
        # 1 navă fără AIS din 3: sub pragul de avertizare (minim 2 nave), deci `ok` cu nota
        self.assertEqual((e["time"], e["status"]), ("2026-11-17T04:00:00Z", "ok"))
        self.assertTrue(e["details"]["below_warning_threshold"])
        self.assertEqual((e["details"]["with_ais"], e["details"]["without_ais"]), (2, 1))
        self.assertEqual(e["details"]["with_ais_cells"][0], {"lat": 44.1, "lon": 28.87, "detections": 2, "flag": "PAN",
                                                             "vessels": 2})

    def test_request_uses_flag_grouping(self):
        s = FakeSession([FakeResponse(200, resp([]))])
        gfw.fetch(FAKE_TOKEN, dt.date(2026, 11, 1), dt.date(2026, 11, 2), True, session=s)
        self.assertEqual(s.calls[0]["params"]["group-by"], "FLAG")

    def test_adjacent_hours_are_one_pass(self):
        m = [{"date": "2026-11-19T15", "detections": 1, "lat": 44.1, "lon": 28.8}]
        u = [{"date": "2026-11-19T16", "detections": 1, "lat": 44.0, "lon": 28.9},
             {"date": "2026-11-25T04", "detections": 1, "lat": 44.0, "lon": 28.9, "matched": True}]
        passes, _ = gfw.group_passes(m, u)
        self.assertEqual(len(passes), 2)
        self.assertEqual((len(passes[0]["matched"]), len(passes[0]["unmatched"])), (1, 1))
        self.assertEqual(len(passes[1]["matched"]), 1)  # câmpul `matched` din rând are prioritate

    def test_daily_resolution(self):
        t, res = gfw.row_time({"date": "2026-11-19"})
        self.assertEqual((t.hour, res), (0, "day"))


class WriteTest(unittest.TestCase):
    def test_append_skips_known_passes(self):
        ev = gfw.run(args(sample="dark"), now=NOW)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "events" / "maritime.jsonl"
            self.assertEqual(gfw.write(ev, out, replace=False), 2)
            self.assertEqual(gfw.write(ev, out, replace=False), 0)
            lines = [json.loads(x) for x in out.read_text().splitlines()]
            self.assertEqual(len(lines), 2)
            self.assertEqual(gfw.write(ev, out, replace=True), 2)

    def test_transient_unknown_does_not_mask_recent_pass(self):
        ev = gfw.run(args(sample="dark"), now=NOW)                         # trecere la 2026-11-19T15
        unk = gfw.unknown_event("cererea GFW a eșuat: HTTP 503", "GFW request failed: HTTP 503",
                                dt.date(2026, 11, 10), dt.date(2026, 11, 24), "GFW API", NOW)
        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stderr", new=io.StringIO()):
            out = Path(d) / "maritime.jsonl"
            gfw.write(ev, out, replace=False)
            self.assertEqual(gfw.write([unk], out, replace=False, now=dt.datetime(2026, 11, 24, tzinfo=dt.timezone.utc)), 0)
            self.assertEqual(gfw.write([unk], out, replace=False, now=dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)), 1)

    def test_changed_counts_are_rewritten(self):
        ev = gfw.run(args(sample="dark"), now=NOW)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "maritime.jsonl"
            gfw.write(ev, out, replace=False)
            ev[1]["details"]["without_ais"] = 3                              # GFW a completat trecerea
            self.assertEqual(gfw.write(ev, out, replace=False), 1)


class ThresholdTest(unittest.TestCase):
    def test_single_dark_vessel_is_ok_with_note(self):
        m = [{"date": "2026-11-25 04:00", "detections": 23, "lat": 44.1, "lon": 28.8}]
        u = [{"date": "2026-11-25 04:00", "detections": 1, "lat": 44.1, "lon": 28.9}]
        e = gfw.build_events(m, u, dt.date(2026, 11, 20), dt.date(2026, 11, 26), "t", False, NOW)[0]
        self.assertEqual(e["status"], "ok")
        self.assertTrue(e["details"]["below_warning_threshold"])
        self.assertIn("sub pragul", e["reason"])

    def test_two_dark_but_small_share_is_ok(self):
        m = [{"date": "2026-11-25 04:00", "detections": 30, "lat": 44.1, "lon": 28.8}]
        u = [{"date": "2026-11-25 04:00", "detections": 2, "lat": 44.1, "lon": 28.9}]
        e = gfw.build_events(m, u, dt.date(2026, 11, 20), dt.date(2026, 11, 26), "t", False, NOW)[0]
        self.assertEqual(e["status"], "ok")                                # 2/32 = 6 % < 10 %

    def test_524_fallback_network_error_is_api_error(self):
        class S:
            def post(self, *a, **k):
                return types.SimpleNamespace(status_code=524, text="timeout", headers={})

            def get(self, *a, **k):
                import requests
                raise requests.ConnectionError("x")
        with self.assertRaises(gfw.ApiError):
            gfw.fetch("t", dt.date(2026, 11, 1), dt.date(2026, 11, 2), True, session=S())


if __name__ == "__main__":
    unittest.main()
