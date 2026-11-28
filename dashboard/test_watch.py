"""Teste pentru pagina Watch (watch.py + /api/watch/* din server.py). Fara retea: GFW, adsb.lol si NOAA sunt simulate.

    cd dashboard && .venv/bin/python -m unittest -v test_watch.py
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import server
import watch

HERE = Path(__file__).resolve().parent
TOKEN = "test-token-NOT-REAL-123"
VID = "08d7e494b-b62a-66fe-e3a5-94b8f4c64c55"


def ev(time, source, status, site=None, lat=None, lon=None, **details):
    e = {"time": time, "source": source, "status": status, "reason": f"{source} {status}", "details": details}
    if site:
        e["site"] = site
    if lat is not None:
        e["lat"], e["lon"] = lat, lon
    return e


def write_dir(d: Path, events: list[dict]):
    by = {}
    for e in events:
        by.setdefault(e["source"], []).append(e)
    for src, es in by.items():
        (d / f"{src}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in es))


EVENTS = [
    ev("2026-11-27T10:00:00Z", "kineis", "ok", "dobrogea-wind", 44.58, 28.55, light=180, counter=1, temperature=8.5,
       humidity=72, pressure=1012, verified=True, simulated=True, reason_en="Valid HMAC, new counter"),
    ev("2026-11-27T10:10:00Z", "kineis", "alert", "dobrogea-wind", 44.58, 28.55, light=20, counter=2, verified=False,
       simulated=True, reason_en="Message rejected: invalid HMAC (tampered or wrong key)"),
    ev("2026-11-27T10:20:00Z", "kineis", "alert", "dobrogea-wind", 44.58, 28.55, light=180, counter=1, verified=False,
       simulated=True, reason_en="Message rejected: replay (counter 1, last accepted 1)"),
    ev("2026-11-27T10:30:00Z", "kineis", "ok", "dobrogea-wind", 44.58, 28.55, light=175, counter=3, verified=True,
       simulated=True),
    ev("2026-11-27T10:00:00Z", "cams", "ok", "dobrogea-wind", 44.58, 28.55, ratio=0.71, ghi_clear_wm2=385.2,
       sun_elevation_deg=24.3, simulated=True),
    ev("2026-11-27T10:05:00Z", "galileo", "alert", "constanta-terminal", 44.155, 28.64, simulated=True),
    ev("2026-11-24T15:00:00Z", "maritime", "warning", "constanta-terminal", 44.11, 28.815, method="gfw",
       pass_time="2026-11-24T15:00:00Z", detections=5, with_ais=3, without_ais=2,
       without_ais_positions=[{"lat": 44.14, "lon": 28.77, "detections": 1}, {"lat": 43.5, "lon": 30.5, "detections": 1}]),
]

SEARCH = {"entries": [{"selfReportedInfo": [
    {"id": VID, "ssvid": "636021356", "shipname": "MSC GRETA III", "imo": "9415296", "callsign": "D5PT8", "flag": "LBR",
     "transmissionDateFrom": "2022-01-10T11:26:11Z", "transmissionDateTo": "2026-11-25T23:58:01Z"}],
    "combinedSourcesInfo": [{"shiptypes": [{"name": "CARGO"}]}], "registryInfo": []}], "total": 1}
EVENTS_GFW = {"entries": [
    {"id": "pv1", "type": "port_visit", "start": "2026-11-24T09:46:06.000Z", "end": "2026-11-24T10:46:17.000Z",
     "position": {"lat": 44.1086, "lon": 28.7447},
     "port_visit": {"confidence": "3", "startAnchorage": {"lat": 44.1086, "lon": 28.7447, "topDestination": "CONSTANTA", "atDock": False},
                    "endAnchorage": {"lat": 44.1057, "lon": 28.6595, "topDestination": "CONSTANTA", "atDock": True}}},
    {"id": "g1", "type": "gap", "start": "2026-11-20T01:00:00.000Z", "end": "2026-11-20T09:00:00.000Z",
     "position": {"lat": 41.0, "lon": 29.0},
     "gap": {"intentionalDisabling": True, "distanceKm": "80.5", "offPosition": {"lat": 41.0, "lon": 29.0},
             "onPosition": {"lat": 41.5, "lon": 29.2}}},
    {"id": "e1", "type": "encounter", "start": "2026-11-21T01:00:00.000Z", "end": "2026-11-21T03:00:00.000Z",
     "position": {"lat": 42.0, "lon": 29.5}, "encounter": {"vessel": {"name": "OTHER", "ssvid": "123456789", "flag": "PAN"}}},
    {"id": "x1", "type": "fishing", "start": "2026-11-21T01:00:00.000Z"},  # set necerut: ignorat
], "nextOffset": None, "metadata": {"datasets": ["public-global-port-visits-events:v5.0"]}}


class FakeGfw:
    """Inlocuieste watch.http_json: raspunde ca GFW si tine minte cererile."""

    def __init__(self, status_events=201, search=SEARCH, events=EVENTS_GFW):
        self.calls, self.status_events, self.search, self.events = [], status_events, search, events

    def __call__(self, method, url, body=None, headers=None, timeout=20):
        self.calls.append((method, url, body, headers))
        assert url.startswith(watch.GFW_API), url
        if "/v3/vessels/search" in url:
            return 200, self.search
        if "/v3/vessels/" in url:
            return 200, {"selfReportedInfo": self.search["entries"][0]["selfReportedInfo"][0]}
        if "/v3/events" in url:
            if self.status_events != 201:
                return self.status_events, {"messages": [{"detail": f"slow down {TOKEN}"}]}
            return 201, self.events
        raise AssertionError(url)


def no_network(*a, **k):
    raise AssertionError("network call in a test")


class Base(unittest.TestCase):
    def setUp(self):
        watch.CACHE.clear()
        watch._HIST.clear()
        watch._SNAP.clear()
        self.tmp = tempfile.TemporaryDirectory(dir=HERE, prefix=".test-watch-")  # sub repo: server.py afiseaza calea relativa
        self.dir = Path(self.tmp.name)
        write_dir(self.dir, EVENTS)
        self.patches = [mock.patch.dict(server.MODES, {"live": self.dir, "drill": self.dir, "mock": self.dir}),
                        mock.patch.dict(os.environ, {"GFW_API_TOKEN": TOKEN}),
                        mock.patch.object(watch, "http_json", no_network),
                        mock.patch.object(watch.ADSB, "fetch_point", no_network),
                        mock.patch.object(watch.ADSB, "fetch_kp", no_network)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()


class Validation(unittest.TestCase):
    def test_vessel_query(self):
        self.assertEqual(watch.parse_vessel_query("636021356"), ("mmsi", "636021356"))
        self.assertEqual(watch.parse_vessel_query("IMO 9415296"), ("imo", "9415296"))
        self.assertEqual(watch.parse_vessel_query("9415296"), ("imo", "9415296"))
        self.assertEqual(watch.parse_vessel_query(" msc  greta iii "), ("name", "MSC GRETA III"))
        for bad, code in (("", "vessel_empty"), ("12345", "vessel_digits"), ("6360213561", "vessel_digits"),
                          ("<script>", "vessel_name"), ("ab", "vessel_name"), ("x" * 41, "vessel_name"),
                          ("636021356; DROP", "vessel_name")):
            with self.assertRaises(watch.BadParam) as c:
                watch.parse_vessel_query(bad)
            self.assertEqual(c.exception.code, code, bad)

    def test_gfw_id(self):
        self.assertEqual(watch.parse_gfw_id(VID), VID)
        for bad in ("../../v3/x", VID.upper(), VID + "0", "abc"):
            with self.assertRaises(watch.BadParam):
                watch.parse_gfw_id(bad)

    def test_point_limits_and_radius_cap(self):
        self.assertEqual(watch.parse_point("44.155", "28.64", None), (44.155, 28.64, 150))
        self.assertEqual(watch.parse_point("-90", "180", "250")[2], 250)
        for lat, lon, r, code in (("91", "0", "10", "lat"), ("0", "-181", "10", "lon"), ("0", "0", "251", "radius"),
                                  ("0", "0", "0", "radius"), ("nan", "0", "10", "lat"), ("0", "inf", "10", "lon"),
                                  ("1e400", "0", "1", "lat"), ("", "0", "1", "lat"), ("44", "28", "abc", "radius")):
            with self.assertRaises(watch.BadParam) as c:
                watch.parse_point(lat, lon, r)
            self.assertEqual(c.exception.code, code, (lat, lon, r))

    def test_days(self):
        self.assertEqual(watch.parse_days(None), 30)
        self.assertEqual(watch.parse_days("90"), 90)
        for bad in ("31", "-7", "x", "365"):
            with self.assertRaises(watch.BadParam):
                watch.parse_days(bad)

    def test_every_watch_key_in_both_languages(self):
        from i18n import T
        used = set()
        for name in ("web/watch.js", "web/watch.html", "web/index.html", "web/app.js"):
            text = (HERE / name).read_text(encoding="utf-8")
            used |= set(re.findall(r"""\bt\(['"]([a-z_]+)['"]""", text)) | set(re.findall(r'data-t="([a-z_]+)"', text))
        used = {k for k in used if not k.endswith("_")}
        used |= {f"w_bad_{c}" for c in ("vessel_empty", "vessel_digits", "vessel_name", "vessel_id", "lat", "lon",
                                        "radius", "days", "site", "kind", "bad")}
        used |= {f"w_err_{c}" for c in ("no_token", "network", "bad_response", "auth", "not_found_api", "bad_request",
                                        "rate_limit", "http", "not_found", "adsb", "kp")}
        used |= {f"w_ev_{c}" for c in ("port_visit", "gap", "loitering", "encounter", "pass", "adsb_watch", "adsb_monitor")}
        used |= {f"w_{p}_{k}" for p in ("group", "group_empty", "kind", "strip_empty") for k in ("vessel", "point", "site")}
        used |= {f"w_rej_{k}" for k in ("replay", "hmac", "format")}
        for lang in ("en", "ro"):
            self.assertEqual(used - set(T[lang]), set(), lang)


class Builders(Base):
    def test_site_series_hmac_and_replays(self):
        d = server.build_watch("site", "drill", "en", {"site": "dobrogea-wind"})
        self.assertEqual(len(d["kineis"]), 4)
        self.assertEqual(len(d["cams"]), 1)
        h = d["hmac"]
        self.assertEqual((h["accepted"], h["rejected"], h["replays"], h["bad_hmac"]), (2, 2, 1, 1))
        self.assertEqual(h["last_counter"], 3)
        self.assertEqual([r["reject"] for r in d["rejected"]], ["replay", "hmac"])  # cele mai noi primele
        self.assertEqual(d["sources"]["kineis"]["status"], "ok")
        self.assertEqual(d["kineis"][0]["light"], 180)

    def test_site_unknown_rejected(self):
        with self.assertRaises(watch.BadParam):
            server.build_watch("site", "drill", "en", {"site": "../etc"})

    def test_point_offline_in_drill_uses_local_events_only(self):
        d = server.build_watch("point", "drill", "en", {"lat": "44.155", "lon": "28.64", "r": "20"})
        self.assertTrue(d["offline"])
        self.assertIsNone(d["summary"])
        srcs = {e["source"] for e in d["events"]}
        self.assertIn("galileo", srcs)
        self.assertNotIn("kineis", srcs)  # 26 NM de centru: in afara razei de 20 NM
        self.assertTrue(all(e["dist_nm"] <= 20 for e in d["events"]))
        pos = d["dark_passes"][0]["positions"]
        self.assertEqual(len(pos), 1)  # 43.5, 30.5 e la > 20 NM
        self.assertEqual(pos[0]["lat"], 44.14)

    def test_point_live_with_simulated_adsb(self):
        ac = [{"hex": f"a{i}", "flight": f"F{i}", "lat": 44.0, "lon": 28.0, "alt_baro": 30000, "nic": 8, "nac_p": 9,
               "seen_pos": 1, "degraded": False, "why": "ok"} for i in range(6)]
        ac.append({"hex": "bad", "flight": "B", "lat": 44.1, "lon": 28.1, "alt_baro": 1, "nic": 0, "nac_p": 0,
                   "seen_pos": 1, "degraded": True, "why": "NIC 0 < 7"})
        calls = []
        with mock.patch.object(watch.ADSB, "fetch_point", lambda *a, **k: calls.append(a) or ac), \
                mock.patch.object(watch.ADSB, "fetch_kp", lambda **k: {"time": "2026-11-28T03:00:00Z", "kp": 2.67, "storm": False}):
            d = server.build_watch("point", "live", "en", {"lat": "44.155", "lon": "28.64", "r": "150"})
            d2 = server.build_watch("point", "live", "en", {"lat": "44.155", "lon": "28.64", "r": "150"})
        self.assertEqual(len(calls), 1, "a doua cerere vine din cache")
        self.assertEqual(calls[0][:3], (44.155, 28.64, 150))
        self.assertEqual(d["summary"]["n_with_integrity"], 7)
        self.assertEqual(d["summary"]["n_degraded"], 1)
        self.assertEqual(d["kp"]["kp"], 2.67)
        self.assertEqual(len(d["aircraft"]), 7)
        self.assertEqual(len(d2["series"]), 1)  # un esantion la ADSB_TTL, nu unul pe cerere
        self.assertEqual(d["errors"], [])

    def test_point_live_characterization_zone_text_and_jump(self):
        def acs(jump=False):
            a = [{"hex": f"g{i}", "flight": f"G{i}", "lat": 44.0 + 0.04 * i, "lon": 27.8, "alt_baro": 34000, "nic": 8,
                  "nac_p": 9, "seen_pos": 1, "degraded": False, "why": "ok"} for i in range(12)]
            a += [{"hex": f"b{i}", "flight": f"B{i}", "lat": 44.1 + 0.05 * i, "lon": 30.0, "alt_baro": 34000, "nic": 0,
                   "nac_p": 0, "seen_pos": 1, "degraded": True, "why": "NIC 0"} for i in range(5)]
            if jump:
                a[0] = {**a[0], "lat": 46.5}  # ~280 km fata de citirea anterioara, cu NIC 8
            return a
        kp = lambda **k: {"time": "2026-11-28T03:00:00Z", "kp": 2.0, "storm": False}
        q = {"lat": "44.155", "lon": "28.64", "r": "150"}
        with mock.patch.object(watch.ADSB, "fetch_point", lambda *a, **k: acs()), mock.patch.object(watch.ADSB, "fetch_kp", kp):
            d = server.build_watch("point", "live", "ro", q)
        c = d["characterization"]
        self.assertEqual(d["summary"]["status"], "alert")
        self.assertEqual(c["zone"]["n_degraded"], 5)
        self.assertEqual(c["hint"], "jamming")
        self.assertEqual(c["duration"]["pattern"], "new")
        self.assertNotIn("snapshot", c)
        self.assertEqual([x["key"] for x in c["text"]["lines"]], ["zone", "intensity", "counting", "duration", "hint", "kp"])
        self.assertIn("spot/sweep/barrage", c["text"]["type_note"])
        self.assertIn("senzor la sol", c["text"]["type_note"])
        watch.CACHE.clear()  # o citire noua adsb.lol, cu un salt de pozitie
        with mock.patch.object(watch.ADSB, "fetch_point", lambda *a, **k: acs(jump=True)), \
                mock.patch.object(watch.ADSB, "fetch_kp", kp), \
                mock.patch.object(watch, "datetime", wraps=watch.datetime) as fake_dt:
            later = watch.datetime.now(watch.timezone.utc) + watch.timedelta(minutes=1)
            fake_dt.now.return_value = later
            d2 = server.build_watch("point", "live", "en", q)
        c2 = d2["characterization"]
        self.assertTrue(c2["spoofing"]["jumps_checked"])
        self.assertEqual(c2["spoofing"]["position_jumps"][0]["flight"], "G0")
        self.assertEqual(c2["hint"], "mixed")
        self.assertEqual(c2["duration"]["pattern"], "continuous")
        self.assertIn("ground sensor", c2["text"]["type_note"])

    def test_point_offline_has_no_characterization(self):
        d = server.build_watch("point", "drill", "en", {"lat": "44.155", "lon": "28.64", "r": "20"})
        self.assertNotIn("characterization", d)

    def test_point_live_marks_sil0_and_gps_lost(self):
        A = watch.ADSB
        acs = [A.parse_aircraft({"hex": f"g{i}", "type": "adsb_icao", "lat": 44.0, "lon": 27.8 + 0.05 * i, "alt_baro": 34000,
                                 "seen_pos": 1, "nic": 8, "nac_p": 9, "sil": 3, "version": 2}) for i in range(10)]
        acs += [A.parse_aircraft({"hex": "tha", "type": "adsb_icao", "lat": 45.4, "lon": 25.2, "seen_pos": 1, "nic": 0,
                                  "nac_p": 0, "sil": 0, "version": 2}),
                A.parse_aircraft({"hex": "thy", "type": "adsb_icao", "lat": 42.4, "lon": 26.9, "seen_pos": 1, "nic": 0,
                                  "nac_p": 0, "sil": 3, "version": 2, "gpsOkBefore": 1795860328.3, "gpsOkLat": 41.7,
                                  "gpsOkLon": 28.3})]
        kp = lambda **k: {"time": "2026-11-28T03:00:00Z", "kp": 2.0, "storm": False}
        with mock.patch.object(watch.ADSB, "fetch_point", lambda *a, **k: acs), mock.patch.object(watch.ADSB, "fetch_kp", kp):
            d = server.build_watch("point", "live", "ro", {"lat": "44.155", "lon": "28.64", "r": "150"})
        self.assertEqual((d["summary"]["n_degraded"], d["summary"]["n_excluded"]), (1, 1))
        jam = {a["hex"]: a["jam"] for a in d["aircraft"]}
        self.assertEqual((jam["tha"], jam["thy"]), ("avionics", "gps_lost"))
        line = next(x for x in d["characterization"]["text"]["lines"] if x["key"] == "counting")["text"]
        self.assertIn("1 cu GPS bun pierdut", line)
        self.assertIn("SIL 0", line)

    def test_point_live_adsb_down_says_what_is_missing(self):
        def down(*a, **k):
            raise watch.ADSB.FetchError("HTTP 429 de la api.adsb.lol")
        with mock.patch.object(watch.ADSB, "fetch_point", down), mock.patch.object(watch.ADSB, "fetch_kp", down):
            d = server.build_watch("point", "live", "en", {"lat": "44.155", "lon": "28.64", "r": "150"})
        self.assertEqual({e["code"] for e in d["errors"]}, {"adsb", "kp"})
        self.assertIsNone(d["summary"])
        self.assertTrue(d["events"])  # evenimentele locale raman

    def test_vessel_offline_in_drill_makes_no_call(self):
        d = server.build_watch("vessel", "drill", "en", {"q": "636021356"})
        self.assertTrue(d["offline"])
        self.assertIsNone(d["identity"])
        self.assertEqual(d["dark_passes"][0]["without_ais"], 2)

    def test_vessel_live_identity_events_path_and_dark_near(self):
        fake = FakeGfw()
        with mock.patch.object(watch, "http_json", fake):
            d = server.build_watch("vessel", "live", "en", {"q": "636021356", "days": "30"})
            server.build_watch("vessel", "live", "en", {"q": "636021356", "days": "30"})
        self.assertEqual(len(fake.calls), 2, "search + events, apoi cache")
        method, url, body, headers = fake.calls[1]
        self.assertEqual(method, "POST")
        self.assertIn("/v3/events?offset=0&limit=200", url)
        self.assertEqual(body["vessels"], [VID])
        self.assertEqual(set(body["datasets"]), set(watch.EVENT_DS.values()))
        self.assertEqual(headers["Authorization"], f"Bearer {TOKEN}")
        self.assertEqual(d["identity"]["name"], "MSC GRETA III")
        self.assertEqual(d["identity"]["type"], "cargo")
        self.assertEqual([e["type"] for e in d["events"]], ["gap", "encounter", "port_visit"])
        gap = d["events"][0]
        self.assertTrue(gap["intentional"])
        self.assertEqual(gap["hours"], 8.0)
        self.assertEqual(d["events"][2]["port"], "CONSTANTA")
        self.assertEqual(len(d["path"]), 5)  # gap off/on, encounter, port start/end
        near = d["dark_near"]
        self.assertTrue(near[0]["near"])
        self.assertLess(near[0]["dist_nm"], watch.NEAR_NM)
        self.assertFalse(near[1]["near"])
        self.assertEqual(d["latency"]["last_ais"], "2026-11-25T23:58:01Z")
        self.assertIn("track_from_events", d["notes"])
        self.assertNotIn(TOKEN, json.dumps(d))

    def test_vessel_by_name_lists_candidates(self):
        s = {"entries": SEARCH["entries"] + [{"selfReportedInfo": [
            {"id": "11111111a-b62a-66fe-e3a5-94b8f4c64c55", "ssvid": "111111111", "shipname": "MSC GRETA",
             "transmissionDateTo": "2020-01-01T00:00:00Z"}]}]}
        with mock.patch.object(watch, "http_json", FakeGfw(search=s)):
            d = server.build_watch("vessel", "live", "en", {"q": "msc greta"})
        self.assertEqual(len(d["candidates"]), 2)
        self.assertEqual(d["identity"]["id"], VID)  # cea mai recenta identitate AIS

    def test_mmsi_search_keeps_only_that_mmsi(self):
        s = {"entries": [{"selfReportedInfo": [{"id": VID, "ssvid": "999999999", "shipname": "OTHER"}]}]}
        with mock.patch.object(watch, "http_json", FakeGfw(search=s)):
            d = server.build_watch("vessel", "live", "en", {"q": "636021356"})
        self.assertIsNone(d["identity"])
        self.assertEqual(d["errors"][0]["code"], "not_found")

    def test_vessel_rate_limit_is_reported_without_token(self):
        with mock.patch.object(watch, "http_json", FakeGfw(status_events=429)):
            d = server.build_watch("vessel", "live", "en", {"q": "636021356"})
        self.assertEqual(d["errors"][0]["code"], "rate_limit")
        self.assertNotIn(TOKEN, json.dumps(d))
        self.assertIn("***", d["errors"][0]["detail"])
        self.assertEqual(d["events"], [])

    def test_vessel_without_token(self):
        with mock.patch.dict(os.environ, {"GFW_API_TOKEN": ""}), mock.patch.object(watch, "REPO", self.dir):
            d = server.build_watch("vessel", "live", "en", {"q": "636021356"})
        self.assertEqual(d["errors"][0]["code"], "no_token")

    def test_network_error(self):
        def boom(*a, **k):
            raise urllib.error.URLError("no route")
        with mock.patch.object(watch, "http_json", boom):
            d = server.build_watch("vessel", "live", "en", {"q": "636021356"})
        self.assertEqual(d["errors"][0]["code"], "network")


class Http(Base):
    """Endpoint-urile prin serverul real, pe 127.0.0.1 si un port liber."""

    def setUp(self):
        super().setUp()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(server.Handler, directory=str(server.WEB)))
        self.patches.append(mock.patch.object(server.Handler, "log_message", lambda *a: None))
        self.patches[-1].start()
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        super().tearDown()

    def get(self, path, host=None):
        req = urllib.request.Request(self.base + path, headers={"Host": host} if host else {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_watch_page_served_with_csp(self):
        for path in ("/watch", "/watch.html?kind=site&site=dobrogea-wind"):
            st, h, body = self.get(path)
            self.assertEqual(st, 200, path)
            self.assertIn(b'src="watch.js"', body)
            self.assertIn("connect-src 'self'", h["Content-Security-Policy"])
            self.assertIn("script-src 'self'", h["Content-Security-Policy"])

    def test_meta_and_site(self):
        st, _, body = self.get("/api/watch/meta?mode=drill&lang=ro")
        self.assertEqual(st, 200)
        m = json.loads(body)
        self.assertEqual(m["t"]["w_nav_watch"], "Urmărire")
        self.assertEqual(m["radius_max"], 250)
        st, _, body = self.get("/api/watch/site?mode=drill&site=dobrogea-wind")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body)["hmac"]["replays"], 1)

    def test_bad_params_are_400_json(self):
        for path, code in (("/api/watch/point?lat=95&lon=28&r=10", "lat"), ("/api/watch/point?lat=44&lon=28&r=9999", "radius"),
                           ("/api/watch/vessel?q=12ab%3Cx%3E", "vessel_name"), ("/api/watch/vessel?q=1234", "vessel_digits"),
                           ("/api/watch/vessel?id=..%2F..%2Fx", "vessel_id"), ("/api/watch/vessel?q=636021356&days=1000", "days"),
                           ("/api/watch/site?site=x", "site"), ("/api/watch/nope", "kind")):
            st, h, body = self.get(path)
            self.assertEqual(st, 400, path)
            self.assertEqual(json.loads(body), {"error": "bad_param", "code": code}, path)

    def test_vessel_endpoint_never_leaks_token(self):
        with mock.patch.object(watch, "http_json", FakeGfw()):
            st, _, body = self.get("/api/watch/vessel?mode=live&q=636021356")
        self.assertEqual(st, 200)
        self.assertNotIn(TOKEN.encode(), body)
        self.assertEqual(json.loads(body)["identity"]["mmsi"], "636021356")

    def test_report_endpoint_is_a_draft(self):
        st, h, body = self.get("/api/report?mode=mock&lang=en&site=constanta-terminal&stage=final")
        self.assertEqual(st, 200)
        text = body.decode("utf-8")
        self.assertTrue(text.startswith("> **DRAFT: to be verified by the operator before submission**"), text[:120])
        self.assertIn("text/markdown", h["Content-Type"])
        self.assertRegex(h["Content-Disposition"], r'attachment; filename="nis2-final-constanta-terminal-\d{8}T\d{6}Z-en\.md"')
        st, h, body = self.get("/api/report?mode=drill&lang=ro&site=dobrogea-wind&stage=early_warning&fmt=json")
        self.assertEqual(st, 200)
        rep = json.loads(body)
        self.assertEqual(rep["lang"], "ro")
        self.assertIn("DRAFT", rep["banner"])
        for path in ("/api/report?site=constanta-terminal&stage=nope", "/api/report?site=../x&stage=final",
                     "/api/report?site=constanta-terminal"):
            self.assertEqual(self.get(path)[0], 404, path)

    def test_state_has_adsb_aircraft_plain_and_report_stages(self):
        adsb = ev("2026-11-27T10:28:00Z", "adsb", "alert", "constanta-terminal", 44.155, 28.64, n_aircraft=27,
                  n_with_integrity=26, n_degraded=8, kp=5.67, storm=True, possible_natural_cause=True, simulated=True,
                  degraded_positions=[{"lat": 44.86, "lon": 29.49, "nic": 0, "nac_p": 0, "flight": "SIM<b>40"}],
                  reason_en="GNSS degraded on 8 of 26 aircraft")
        write_dir(self.dir, EVENTS + [adsb])
        st, _, body = self.get("/api/state?mode=drill&lang=ro")
        self.assertEqual(st, 200)
        s = json.loads(body)
        self.assertEqual(s["report_stages"], ["early_warning", "notification", "final"])
        self.assertEqual(s["aircraft"], [{"lat": 44.86, "lon": 29.49, "site": "constanta-terminal", "flight": "SIM<b>40",
                                          "nic": 0, "nac_p": 0, "time": "2026-11-27T10:28:00Z", "simulated": True,
                                          "kind": "degraded", "excluded": False, "radius_nm": None, "track": None, "dist_km": 103}])
        row = next(r for site in s["sites"] if site["id"] == "constanta-terminal" for r in site["sources"]
                   if r["source"] == "adsb")
        self.assertEqual((row["status"], row["natural"], row["plan_key"]), ("alert", True, "gnss-interference"))
        self.assertEqual(s["t"]["src_adsb"], "Integritate GNSS (avioane, ADS-B)")
        self.assertIn("cuvinte", s["t"]["plain_title"])
        self.assertTrue(s["plain"]["sources"]["adsb"]["alert"]["first_action"])
        corr = next(c for c in s["correlations"] if c["type"] == "gnss_interference")  # galileo + adsb
        self.assertTrue(corr["natural"])
        self.assertTrue(next(x for x in corr["sources"] if x["source"] == "adsb")["natural"])
        self.assertFalse([r for r in s["rejected"] if r["file"] == "adsb.jsonl"])

    def test_state_adsb_characterization_duration_zone_and_banner_text(self):
        A = watch.ADSB  # adsb/adsb.py, importat de watch.py
        acs = [A.parse_aircraft({"hex": f"g{i}", "type": "adsb_icao", "lat": 44.0 + 0.04 * i, "lon": 27.8, "alt_baro": 34000,
                                 "seen_pos": 1, "nic": 8, "nac_p": 9}) for i in range(14)]
        acs += [A.parse_aircraft({"hex": f"b{i}", "type": "adsb_icao", "lat": 44.1 + 0.05 * i, "lon": 30.0, "alt_baro": 34000,
                                  "seen_pos": 1, "nic": 0, "nac_p": 0}) for i in range(6)]
        ch = A.characterize(acs, kp={"kp": 2.0, "storm": False}, now="2026-11-27T10:28:00Z", center=(44.155, 28.64))
        rows = [ev(f"2026-11-27T10:{m:02d}:00Z", "adsb", "ok", "constanta-terminal", 44.155, 28.64, simulated=True)
                for m in (0, 5)]
        rows += [ev(f"2026-11-27T10:{m:02d}:00Z", "adsb", "alert", "constanta-terminal", 44.155, 28.64, simulated=True,
                    characterization=ch, degraded_positions=[]) for m in (18, 23, 28)]  # aceeasi citire, repetata pe ceas
        write_dir(self.dir, EVENTS + rows)
        st, _, body = self.get("/api/state?mode=drill&lang=ro")
        s = json.loads(body)
        row = next(r for site in s["sites"] if site["id"] == "constanta-terminal" for r in site["sources"]
                   if r["source"] == "adsb")
        c = row["characterization"]
        self.assertEqual((c["duration"]["pattern"], c["duration"]["n_readings"]), ("continuous", 3))  # refacut din date
        self.assertEqual(c["duration"]["since"], "2026-11-27T10:18:00Z")
        self.assertNotIn("snapshot", c)
        self.assertIn("continuu din 10:18", c["text"]["brief"])
        self.assertIn("spot/sweep/barrage", c["text"]["type_note"])
        self.assertEqual(len(s["zones"]), 1)
        z = s["zones"][0]
        self.assertEqual((z["site"], z["status"], z["n"]), ("constanta-terminal", "alert", 6))
        self.assertGreater(z["radius_km"], 0)
        for e in s["events"]:  # lista mare nu mai poarta detaliile (panoul le cere din /api/event)
            self.assertIsNone(e["details"])
        self.assertNotIn("snapshot", row["event"]["details"].get("characterization") or {})
        last = s["events"][0]
        st, _, body = self.get(f"/api/event?mode=drill&lang=ro&file={last['file']}&line={last['line']}")
        self.assertEqual(st, 200)
        one = json.loads(body)
        self.assertEqual((one["file"], one["line"]), (last["file"], last["line"]))
        self.assertIsInstance(one["details"], dict)
        self.assertNotIn("snapshot", one["details"].get("characterization") or {})  # instantaneul nu ajunge in pagina
        self.assertEqual(self.get("/api/event?mode=drill&file=nope.jsonl&line=1")[0], 404)
        self.assertEqual(self.get("/api/state?mode=drill&window=nan")[0], 200)  # window=nan nu mai da 500
        self.assertIn("spot/sweep/barrage", s["t"]["ch_type_short"])
        dob = next(r for site in s["sites"] if site["id"] == "dobrogea-wind" for r in site["sources"] if r["source"] == "kineis")
        self.assertIsNone(dob["characterization"])

    def test_state_aircraft_in_radius_with_distance_and_excluded(self):
        adsb = ev("2026-11-27T10:28:00Z", "adsb", "warning", "constanta-terminal", 44.155, 28.64, radius_nm=150,
                  simulated=True, n_excluded=1,
                  degraded_positions=[{"lat": 42.7, "lon": 25.5, "nic": 0, "nac_p": 0, "flight": "THY5MT", "kind": "gps_lost"}],
                  excluded_positions=[{"lat": 45.41, "lon": 25.22, "nic": 0, "nac_p": 0, "flight": "THA936", "kind": "avionics"}])
        write_dir(self.dir, EVENTS + [adsb])
        s = json.loads(self.get("/api/state?mode=drill&lang=en")[2])
        a = {x["flight"]: x for x in s["aircraft"]}
        self.assertEqual((a["THY5MT"]["kind"], a["THY5MT"]["excluded"], a["THY5MT"]["radius_nm"]), ("gps_lost", False, 150))
        self.assertTrue(290 < a["THY5MT"]["dist_km"] < 310)                 # ~300 km de terminal, nu „la terminal”
        self.assertEqual((a["THA936"]["kind"], a["THA936"]["excluded"]), ("avionics", True))
        self.assertIn("{r}", s["t"]["tt_aircraft_where"])
        self.assertIn("{km}", s["t"]["tt_aircraft_where"])

    def test_port_in_use_short_message_exit_1(self):
        import contextlib
        import io
        port = self.httpd.server_address[1]  # ocupat de serverul testului
        err = io.StringIO()
        with mock.patch.dict(os.environ, {"TRUESIGNAL_PORT": str(port)}), contextlib.redirect_stderr(err):
            self.assertEqual(server.main(), 1)
        msg = err.getvalue()
        self.assertIn(f"port {port} is already in use", msg)
        self.assertIn(f"portul {port} e deja ocupat", msg)
        self.assertIn(f"http://127.0.0.1:{port}/", msg)
        self.assertNotIn("Traceback", msg)

    def test_foreign_host_refused(self):
        st, _, _ = self.get("/api/watch/meta", host="evil.example")
        self.assertEqual(st, 403)


if __name__ == "__main__":
    unittest.main()
