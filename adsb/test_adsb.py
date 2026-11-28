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
        self.assertEqual(set(a), {"hex", "flight", "lat", "lon", "alt_baro", "alt_geom", "track", "nic", "nac_p", "seen_pos",
                                  "degraded", "why", "sil", "version", "gps_ok_before", "gps_ok_lat", "gps_ok_lon",
                                  "jam"})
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
        s = adsb.summarize(fleet(16, 4), None)    # (4-1)/20 = 15 %, 4 >= MIN_WARN_DEGRADED
        self.assertEqual(s["status"], "warning")
        self.assertFalse(s["alert_candidate"])

    def test_two_degraded_is_not_warning(self):
        # 2 din 33 dădea `warning` toată ziua la Constanța (review F1): acum cere minim 3 degradate și pondere > 10 %
        self.assertEqual(adsb.summarize(fleet(31, 2), None)["status"], "ok")
        self.assertEqual(adsb.summarize(fleet(8, 2), None)["status"], "ok")
        self.assertEqual(adsb.summarize(fleet(27, 3), None)["status"], "ok")  # (3-1)/30 = 6,7 %: sub prag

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


SITE = (44.155, 28.64)


def ac(hexid, lat, lon, nic=8, nacp=9, alt=34000, geom=None):
    return adsb.parse_aircraft(raw(hex=hexid, flight=hexid.upper(), lat=lat, lon=lon, nic=nic, nacp=nacp,
                                   alt_baro=alt, alt_geom=geom))


def jammed_east(n_bad=6, n_good=14):
    """Grup degradat la ~110 km est de loc (deasupra mării), avioane curate spre vest."""
    acs = [ac(f"g{i:02d}", 44.0 + 0.05 * i, 27.6 + 0.03 * i) for i in range(n_good)]
    acs += [ac(f"b{i:02d}", 44.1 + 0.05 * (i % 3), 30.0 + 0.1 * (i // 3), nic=0, nacp=0) for i in range(n_bad)]
    return acs


def readings(*pairs):
    """[("10:00", "ok"), ...] pe 28.11.2026."""
    return [{"time": f"2026-11-28T{t}:00Z", "status": st} for t, st in pairs]


class TestCharacterize(unittest.TestCase):
    def test_zone_center_radius_and_clean_comparison(self):
        c = adsb.characterize(jammed_east(), kp={"kp": 2.0, "storm": False}, now=NOW, center=SITE)
        z = c["zone"]
        self.assertEqual(z["n_degraded"], 6)
        self.assertAlmostEqual(z["lat"], 44.15, places=2)
        self.assertAlmostEqual(z["lon"], 30.05, places=2)
        self.assertTrue(45 <= z["from_site_bearing_deg"] <= 135)          # spre est
        self.assertTrue(100 <= z["from_site_km"] <= 140)
        self.assertGreaterEqual(z["radius_km"], 5)
        self.assertEqual(z["n_clean_inside"], 0)
        self.assertIsNotNone(z["nearest_clean_outside_km"])
        self.assertGreater(z["nearest_clean_outside_km"], z["radius_km"])
        self.assertAlmostEqual(z["area_km2"], 3.14159 * z["radius_km"] ** 2, delta=z["area_km2"] * 0.05)
        self.assertEqual(c["hint"], "jamming")
        self.assertEqual(c["intensity"]["level"], "lost")
        self.assertFalse(c["type_known"])

    def test_zone_weights_lost_over_mild(self):
        acs = [ac(f"g{i}", 44.0, 27.0) for i in range(8)]
        acs += [ac("lost", 44.0, 30.0, nic=0, nacp=0), ac("mild", 44.0, 29.0, nic=6, nacp=7)]
        z = adsb.characterize(acs, now=NOW)["zone"]
        self.assertAlmostEqual(z["lon"], (30.0 * 1 + 29.0 * 0.5) / 1.5, places=2)

    def test_scattered_aircraft_diffuse_zone(self):
        acs = [ac(f"g{i}", 44.0 + 0.1 * (i % 5), 26.5 + 0.2 * i) for i in range(20)]      # curate peste tot
        acs += [ac("b1", 43.2, 27.9, nic=0, nacp=0), ac("b2", 43.8, 26.2, nic=0, nacp=0)]  # ca pe 28.11, la 250 km
        c = adsb.characterize(acs, now=NOW, center=SITE)
        self.assertFalse(c["zone"]["compact"])
        d = adsb.describe(c, "ro")
        self.assertIn("difuză", d["lines"][0]["text"])
        self.assertIn("răzlețe", d["brief"])
        self.assertTrue(adsb.characterize(jammed_east(), now=NOW)["zone"]["compact"])

    def test_single_degraded_no_zone(self):
        c = adsb.characterize(fleet(15, 1), now=NOW)
        self.assertIsNone(c["zone"])
        self.assertIn("un singur avion", adsb.describe(c, "ro")["lines"][0]["text"])
        self.assertEqual(c["hint"], "inconclusive")

    def test_intensity_lost_mild_integrity_only(self):
        acs = [ac(f"g{i}", 44.0, 28.0) for i in range(10)]
        acs += [ac("l1", 44.0, 29.0, nic=0, nacp=0), ac("m1", 44.1, 29.0, nic=5, nacp=6),
                ac("i1", 44.2, 29.0, nic=0, nacp=9)]
        it = adsb.characterize(acs, now=NOW)["intensity"]
        self.assertEqual((it["n_lost"], it["n_mild"], it["n_integrity_only"]), (1, 1, 1))
        self.assertEqual(it["level"], "mixed")
        self.assertEqual(it["nic_min"], 0)

    def test_altitude_dependence(self):
        acs = [ac(f"h{i}", 44.0, 28.0, alt=36000) for i in range(6)]
        acs += [ac(f"l{i}", 44.0, 29.0 + 0.01 * i, alt=6000, nic=0, nacp=0) for i in range(3)] + [ac("l9", 44.0, 29.2, alt=7000)]
        alt = adsb.characterize(acs, now=NOW)["intensity"]["altitude"]
        self.assertEqual(alt["trend"], "low_more")
        self.assertEqual([b["band"] for b in alt["bands"]], ["<10k ft", "≥25k ft"])
        self.assertIn("mai afectate jos", adsb.describe(adsb.characterize(acs, now=NOW), "ro")["lines"][1]["text"])
        flat = adsb.characterize(jammed_east(), now=NOW)["intensity"]["altitude"]
        self.assertIsNone(flat["trend"])                                     # o singură bandă: nu spunem nimic

    def test_ground_altitude_string_ignored(self):
        acs = fleet(10, 3) + [adsb.parse_aircraft(raw(alt_baro="ground"))]
        self.assertIsNotNone(adsb.characterize(acs, now=NOW)["intensity"]["altitude"])

    def test_possible_spoofing_position_jump_good_nic(self):
        prev = {"time": "2026-11-28T10:40:00Z", "ac": [[f"g{i:02d}", 44.0 + 0.05 * i, 27.6 + 0.03 * i, 8] for i in range(14)]}
        acs = [ac(f"g{i:02d}", 44.0 + 0.05 * i, 27.6 + 0.03 * i) for i in range(12)]
        acs += [ac("g12", 46.0, 27.9), ac("g13", 46.2, 28.0)]                # ~150 km în 5 min, NIC 8
        c = adsb.characterize(acs, now=NOW, prev=prev)
        sp = c["spoofing"]
        self.assertTrue(sp["jumps_checked"])
        self.assertEqual({j["flight"] for j in sp["position_jumps"]}, {"G12", "G13"})
        self.assertEqual(c["hint"], "possible_spoofing")
        self.assertIn("posibilă falsificare", adsb.describe(c, "ro")["lines"][-2]["text"])

    def test_alt_mismatch_and_mixed(self):
        acs = jammed_east() + [ac("x1", 44.0, 28.0, alt=35000, geom=39500)]
        c = adsb.characterize(acs, now=NOW)
        self.assertEqual(c["spoofing"]["alt_mismatch"][0]["diff_ft"], 4500)
        self.assertEqual(c["hint"], "mixed")
        self.assertFalse(c["spoofing"]["jumps_checked"])
        ok_geom = adsb.characterize(fleet(10, 0) + [ac("x2", 44, 28, alt=35000, geom=36200)], now=NOW)
        self.assertEqual(ok_geom["hint"], "none")

    def test_old_or_missing_prev_not_checked(self):
        old = {"time": "2026-11-28T09:00:00Z", "ac": [["g12", 40.0, 20.0, 8]]}
        acs = jammed_east()
        self.assertFalse(adsb.characterize(acs, now=NOW, prev=old)["spoofing"]["jumps_checked"])
        d = adsb.describe(adsb.characterize(acs, now=NOW), "en")
        self.assertIn("not checked", next(x for x in d["lines"] if x["key"] == "hint")["text"])

    def test_prev_snapshot_from_history(self):
        first = adsb.characterize(jammed_east(), now=NOW - dt.timedelta(minutes=5))
        hist = [{"time": "2026-11-28T10:40:00Z", "status": "alert", "details": {"characterization": first}}]
        moved = jammed_east()
        moved[0] = ac("g00", 46.5, 27.6)                                    # ~280 km în 5 min
        c = adsb.characterize(moved, hist, now=NOW)
        self.assertTrue(c["spoofing"]["jumps_checked"])
        self.assertEqual(c["spoofing"]["position_jumps"][0]["flight"], "G00")
        self.assertEqual(c["duration"]["pattern"], "continuous")

    def test_storm_natural(self):
        c = adsb.characterize(jammed_east(), kp={"kp": 6.33, "storm": True, "time": "x"}, now=NOW)
        self.assertTrue(c["natural"]["possible_natural_cause"])
        kp_line = next(x for x in adsb.describe(c, "ro")["lines"] if x["key"] == "kp")
        self.assertIn("posibil naturală", kp_line["text"])

    def test_describe_type_note_both_languages(self):
        c = adsb.characterize(jammed_east(), now=NOW, center=SITE)
        for lang in ("ro", "en"):
            d = adsb.describe(c, lang)
            self.assertIn("spot/sweep/barrage", d["type_note"])
            self.assertEqual([x["key"] for x in d["lines"]], ["zone", "intensity", "counting", "duration", "hint", "kp"])
            self.assertTrue(d["brief"])
        self.assertIn("senzor la sol", adsb.describe(c, "ro")["type_note"])
        self.assertIn("ground sensor", adsb.describe(c, "en")["type_note"])
        self.assertIn("nu unde e sursa", adsb.describe(c, "ro")["lines"][0]["text"])
        self.assertEqual(adsb.describe(None, "ro")["lines"], [])

    def test_snapshot_compact(self):
        snap = adsb.characterize(fleet(3, 2, n_none=2), now=NOW)["snapshot"]
        self.assertEqual(len(snap["ac"]), 5)                                 # doar cele cu integritate
        self.assertEqual(len(snap["ac"][0]), 5)                              # hex, lat, lon, nic, nac_p


class TestCounting(unittest.TestCase):
    """Cum numărăm (README): GPS pierdut (gpsOkBefore) și bun înainte se numără; SIL 0, ADS-B v0/v1 și „mereu
    degradat” nu."""

    def test_gps_ok_before_is_gps_lost(self):
        a = adsb.parse_aircraft(raw(nic=0, nacp=0, sil=3, version=2, gpsOkBefore=1795860328.3, gpsOkLat=41.71,
                                    gpsOkLon=28.32))
        self.assertEqual(a["jam"], "gps_lost")
        self.assertEqual(a["gps_ok_before"], "2026-11-28T10:05:28Z")
        self.assertTrue(adsb.counted(a))

    def test_sil0_and_v0_excluded(self):
        for kw in ({"sil": 0, "version": 2}, {"sil": 3, "version": 0}, {"sil": None, "version": 1}):
            a = adsb.parse_aircraft(raw(nic=0, nacp=0, **kw))
            self.assertEqual(a["jam"], "avionics", kw)
            self.assertFalse(adsb.counted(a))
        self.assertIsNone(adsb.parse_aircraft(raw(sil=0))["jam"])          # SIL 0 dar NIC bun: nedegradat
        self.assertEqual(adsb.parse_aircraft(raw(nic=0, nacp=0))["jam"], "degraded")  # fără SIL: se numără

    def test_excluded_do_not_raise_status(self):
        acs = fleet(12, 0) + [adsb.parse_aircraft(raw(nic=0, nacp=0, sil=0)) for _ in range(5)]
        s = adsb.summarize(acs, None)
        self.assertEqual((s["status"], s["n_degraded"], s["n_excluded"], s["n_with_integrity"]), ("ok", 0, 5, 12))
        self.assertIn("5 excluse", s["reason"])
        self.assertEqual(len(s["excluded_positions"]), 5)

    def test_history_was_good_and_always(self):
        snaps = [{"time": f"2026-11-28T{h}:00Z", "ac": [["a1", 44.0, 25.0 + i, 8, 9], ["a2", 44.0, 24.0 + 2 * i, 0, 0]]}
                 for i, h in enumerate(("09:30", "09:50", "10:10", "10:30"))]
        now_ac = [ac("a1", 44.0, 29.0, nic=0, nacp=0), ac("a2", 44.0, 33.0, nic=0, nacp=0),
                  ac("a3", 44.0, 30.0, nic=0, nacp=0), ac("c1", 44.1, 33.1)]   # c1: curat, lângă a2
        now_ac[1]["sil"] = 0                                                  # chiar cu SIL 0: istoricul decide
        kinds = adsb.mark_history(now_ac, snaps, NOW)
        self.assertEqual([a["jam"] for a in now_ac], ["was_good", "always", "degraded", None])
        self.assertEqual(kinds, {"was_good": 1, "always": 1, "degraded": 1})
        alone = [ac("a2", 44.0, 33.0, nic=0, nacp=0)]                       # fără avioane curate lângă el
        adsb.mark_history(alone, snaps, NOW)
        self.assertEqual(alone[0]["jam"], "degraded")                       # zonă bruiată persistentă, se numără
        short = [ac("a2", 44.0, 25.0, nic=0, nacp=0)]                        # 75 min, dar doar ~80 km: nu e „mereu”
        adsb.mark_history(short, snaps, NOW)
        self.assertEqual(short[0]["jam"], "degraded")

    def test_many_always_degraded_never_ok(self):
        acs = fleet(12, 0)
        for i in range(3):
            a = adsb.parse_aircraft(raw(hex=f"al{i}", nic=0, nacp=0))
            a["jam"] = "always"
            acs.append(a)
        s = adsb.summarize(acs, None)
        self.assertEqual((s["status"], s["n_excluded"]), ("warning", 3))
        self.assertIn("persistent", s["reason_en"])

    def test_avionics_upgraded_by_good_history(self):
        a = adsb.parse_aircraft(raw(hex="z1", nic=0, nacp=0, sil=0))
        adsb.mark_history([a], [{"time": "2026-11-28T10:40:00Z", "ac": [["z1", 44.0, 28.9, 8, 9]]}], NOW)
        self.assertEqual(a["jam"], "was_good")
        self.assertTrue(adsb.counted(a))

    def test_characterize_and_describe_counting(self):
        acs = jammed_east() + [adsb.parse_aircraft(raw(hex="old", nic=0, nacp=0, version=0))]
        acs[-2] = adsb.parse_aircraft(raw(hex="gl", lat=44.2, lon=30.1, nic=0, nacp=0, gpsOkBefore=1795860000,
                                          gpsOkLat=44.2, gpsOkLon=29.6))
        c = adsb.characterize(acs, now=NOW, center=SITE)
        it = c["intensity"]
        self.assertEqual((it["n_gps_lost"], it["n_degraded_only_now"], it["n_excluded_avionics"]), (1, 5, 1))
        self.assertEqual(it["gps_lost_at"][0]["lon"], 29.6)
        self.assertEqual(c["zone"]["n_degraded"], 6)                          # exclusul nu intră în zonă
        line = next(x for x in adsb.describe(c, "ro")["lines"] if x["key"] == "counting")["text"]
        self.assertIn("1 cu GPS bun pierdut", line)
        self.assertIn("1 cu sursă GNSS necalificată", line)
        self.assertIn("29.60° E", line)


class TestPattern(unittest.TestCase):
    def test_no_history_and_none(self):
        self.assertEqual(adsb.pattern([], NOW)["pattern"], "no_history")
        self.assertEqual(adsb.pattern(readings(("10:30", "ok"), ("10:35", "ok")), NOW)["pattern"], "none")

    def test_new(self):
        p = adsb.pattern(readings(("10:30", "ok"), ("10:45", "alert")), NOW)
        self.assertEqual((p["pattern"], p["n_readings"], p["since"]), ("new", 1, "2026-11-28T10:45:00Z"))

    def test_continuous(self):
        p = adsb.pattern(readings(("10:00", "ok"), ("10:05", "warning"), ("10:10", "alert"), ("10:15", "unknown"),
                                  ("10:20", "alert"), ("10:45", "alert")), NOW, max_gap_min=30)
        self.assertEqual(p["pattern"], "continuous")
        self.assertEqual((p["n_readings"], p["minutes"], p["since"]), (4, 40, "2026-11-28T10:05:00Z"))
        self.assertFalse(p["since_is_window_start"])

    def test_since_window_start_says_at_least(self):
        p = adsb.pattern(readings(("10:35", "alert"), ("10:40", "alert"), ("10:45", "alert")), NOW)
        self.assertTrue(p["since_is_window_start"])
        d = adsb.describe({"duration": p}, "ro")["lines"][0]["text"]
        self.assertIn("cel puțin din 10:35", d)

    def test_gap_is_not_an_end(self):
        p = adsb.pattern(readings(("09:50", "ok"), ("10:00", "alert"), ("10:40", "alert"), ("10:45", "alert")), NOW)
        self.assertEqual(p["pattern"], "continuous_gaps")                   # 40 min fără citiri > 20 min, dar fără ok
        self.assertEqual((p["since"], p["n_readings"], p["gaps"]), ("2026-11-28T10:00:00Z", 3, 1))
        self.assertEqual((p["run_since"], p["run_readings"]), ("2026-11-28T10:40:00Z", 2))
        self.assertIn("continuu sigur din 10:40", adsb.describe({"duration": p}, "ro")["lines"][0]["text"])

    def test_intermittent(self):
        p = adsb.pattern(readings(("09:00", "alert"), ("09:05", "alert"), ("09:10", "ok"), ("10:40", "ok"),
                                  ("10:45", "warning")), NOW)
        self.assertEqual((p["pattern"], p["n_episodes"]), ("intermittent", 2))

    def test_ended(self):
        p = adsb.pattern(readings(("10:20", "alert"), ("10:25", "alert"), ("10:30", "ok")), NOW)
        self.assertEqual((p["pattern"], p["last_degraded"]), ("ended", "2026-11-28T10:25:00Z"))
        stale = adsb.pattern(readings(("10:00", "alert"), ("10:05", "alert")), NOW)  # ultima degradată acum 40 min
        self.assertEqual(stale["pattern"], "stale")

    def test_lookback_and_any_order(self):
        rs = readings(("10:45", "alert"), ("03:00", "alert"), ("10:40", "alert"))
        p = adsb.pattern(rs, NOW)
        self.assertEqual((p["n_readings_window"], p["n_readings"]), (2, 2))  # 03:00 e în afara celor 6 h
        self.assertEqual(adsb.pattern([{"time": "x", "status": "alert"}, "y"], NOW)["pattern"], "no_history")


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

    def test_renamed_column_is_fetch_error(self):
        with self.assertRaises(adsb.FetchError):
            adsb.parse_kp([["time_tag", "kp_index_new"], ["2026-11-28 06:00:00.000", "1.0"]])
        with self.assertRaises(adsb.FetchError):
            adsb.parse_kp([["time_tag", "Kp"], ["2026-11-28 06:00:00.000"]])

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
        self.assertEqual(set(d["degraded_positions"][0]), {"lat", "lon", "nic", "nac_p", "flight", "kind", "track"})
        self.assertEqual(d["n_excluded"], 0)
        kinds = sorted(p["kind"] for p in d["degraded_positions"])
        self.assertEqual(kinds, ["degraded"] * 4 + ["gps_lost"] * 4)     # proba: 4 cu gpsOkBefore
        n = monitor.run_once("constanta-terminal", 150, "normal", now=NOW)["details"]
        self.assertEqual((n["n_degraded"], n["n_excluded"]), (0, 1))        # SIM031: NIC 0 cu SIL 0, exclus

    def test_sample_has_characterization(self):
        ev = monitor.run_once("constanta-terminal", 150, "jammed", now=NOW)
        c = ev["details"]["characterization"]
        self.assertEqual(c["hint"], "jamming")
        self.assertEqual(c["zone"]["n_degraded"], 8)
        self.assertEqual(c["duration"]["pattern"], "new")
        self.assertIn("spot/sweep/barrage", c["type_note"])
        self.assertEqual(monitor.run_once("constanta-terminal", 150, "normal", now=NOW)
                         ["details"]["characterization"]["zone"], None)       # un singur avion degradat

    def test_history_gives_duration_and_jumps(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "adsb.jsonl"
            first = jammed_east()
            moved = jammed_east()
            moved[0] = ac("g00", 46.5, 27.6)
            for i, acs in enumerate((first, first, moved)):
                now = NOW + dt.timedelta(minutes=5 * i)
                hist = monitor.load_history(out, "constanta-terminal", now, 150)
                with mock.patch.object(adsb, "fetch_kp", return_value={"kp": 2.0, "storm": False, "time": "x"}), \
                     mock.patch.object(adsb, "fetch_point", return_value=acs):
                    ev = monitor.run_once("constanta-terminal", 150, now=now, history=hist)
                monitor.write(ev, out)
            monitor.write({**ev, "site": "dobrogea-wind"}, out)              # alt loc: nu intră în istoric
            hist = monitor.load_history(out, "constanta-terminal", NOW + dt.timedelta(minutes=15), 150)
        c = ev["details"]["characterization"]
        self.assertEqual((c["duration"]["pattern"], c["duration"]["n_readings"]), ("continuous", 3))
        self.assertEqual(c["hint"], "mixed")                                 # NIC/NACp 0 + un salt cu NIC bun
        self.assertEqual(len(hist), 3)
        self.assertEqual(monitor.load_history(Path("/nu/exista.jsonl"), "constanta-terminal", NOW), [])

    def test_alert_needs_two_readings_in_a_row(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "adsb.jsonl"
            statuses = []
            for minute in (0, 3, 30):                    # 3 min = la rând; 30 min = pauză, se ia de la capăt
                now = NOW + dt.timedelta(minutes=minute)
                hist = monitor.load_history(out, "constanta-terminal", now, 80)
                with mock.patch.object(adsb, "fetch_kp", return_value={"kp": 2.0, "storm": False, "time": "x"}), \
                     mock.patch.object(adsb, "fetch_point", return_value=fleet(12, 6)):
                    ev = monitor.run_once("constanta-terminal", 80, now=now, history=hist)
                monitor.write(ev, out)
                statuses.append(ev["status"])
                self.assertTrue(ev["details"]["alert_candidate"])
        self.assertEqual(statuses, ["warning", "alert", "warning"])
        self.assertIn("2 la rând", ev["reason"])

    def test_unknown_cause(self):
        with mock.patch.object(adsb, "fetch_kp", side_effect=adsb.FetchError("x")), \
             mock.patch.object(adsb, "fetch_point", side_effect=adsb.FetchError("rețea")):
            self.assertEqual(monitor.run_once("constanta-terminal", 80, now=NOW)["details"]["unknown_cause"],
                             "fetch_error")
        with mock.patch.object(adsb, "fetch_kp", side_effect=adsb.FetchError("x")), \
             mock.patch.object(adsb, "fetch_point", return_value=fleet(3, 0)):
            ev = monitor.run_once("constanta-terminal", 80, now=NOW)
        self.assertEqual((ev["status"], ev["details"]["unknown_cause"]), ("unknown", "few_aircraft"))

    def test_default_radius(self):
        self.assertTrue(60 <= adsb.DEFAULT_RADIUS_NM <= 80)

    def test_unknown_event_has_no_characterization(self):
        with mock.patch.object(adsb, "fetch_kp", side_effect=adsb.FetchError("x")), \
             mock.patch.object(adsb, "fetch_point", side_effect=adsb.FetchError("HTTP 429", 429, 60)):
            ev = monitor.run_once("constanta-terminal", 150, now=NOW)
        self.assertNotIn("characterization", ev["details"])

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
