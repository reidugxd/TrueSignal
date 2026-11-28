"""Teste: .venv/bin/python -m unittest -v test_egnos"""

import datetime as dt
import unittest

import monitor
import sbas
import simulate

T0 = dt.datetime(2026, 11, 28, 10, 0, 0, tzinfo=dt.timezone.utc)


class SbasTest(unittest.TestCase):
    def test_crc24q_matches_table(self):
        # Intrarea 1 din tabelul CRC-24Q (ICAO Annex 10; tabelul din Wireshark packet-sbas_l1.c) e 0x864CFB.
        self.assertEqual(sbas.crc24q([0, 0, 0, 0, 0, 0, 0, 1]), 0x864CFB)

    def test_roundtrip_and_crc(self):
        bits = simulate.mt6([1, 1, 1, 1], {p: 5 for p in simulate.GPS})
        line = sbas.format_ems_line(136, T0, bits)
        m = sbas.parse_ems_line(line)
        d = sbas.decode(m["bits"])
        self.assertTrue(d["crc_ok"])
        self.assertEqual(d["mt"], 6)
        self.assertEqual(d["udrei"][:32], [5] * 32)
        self.assertEqual(d["udrei"][32], 14)
        bad = m["bits"][:]
        bad[100] ^= 1
        self.assertFalse(sbas.decode(bad)["crc_ok"])

    def test_mt1_and_fc(self):
        d = sbas.decode(simulate.mt1(2))
        self.assertEqual(d["mask_slots"], list(range(1, 33)))
        self.assertEqual(d["iodp"], 2)
        import random
        d = sbas.decode(simulate.mt_fc(3, 1, 2, {p: 15 if p == 14 else 7 for p in simulate.GPS}, random.Random(1)))
        self.assertEqual((d["mt"], d["iodf"], d["iodp"], d["first_index"]), (3, 1, 2, 13))
        self.assertEqual(d["udrei"][0], 15)
        self.assertTrue(all(abs(x) <= 5 for x in d["fc_m"]))


class MonitorTest(unittest.TestCase):
    def _run(self, scenario, tmp, geos=(121, 136), alarm_geo=136, **kw):
        lines = simulate.generate(scenario, T0, 8, list(geos), alarm_geo, 7)
        p = f"{tmp}/{scenario}.ems"
        with open(p, "w") as f:
            f.write(f"{monitor.SIM_MARK} scenario={scenario}\n" + "\n".join(lines) + "\n")
        args = monitor.argparse.Namespace(ems=[p], interval=60, geo="", site="constanta-terminal", lat=None,
                                          lon=None, tle="none", elev_mask=10.0, udrei_timeout=12.0, min_usable=4,
                                          max_crc_fail=0.1, simulated=False, data_source="test", **kw)
        return monitor.run(args)

    def test_test_geo_123_excluded_from_verdict(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            ev = self._run("lost", tmp, geos=(123, 136), alarm_geo=123)       # doar GEO-ul de test emite MT0
            inc = self._run("lost", tmp, geos=(123, 136), alarm_geo=123, include_test_geo=True)
        # minutul 3: doar PRN 123 emite MT0 (din minutul 4 scenariul strică toți sateliții, la toate GEO-urile)
        self.assertEqual([e["status"] for e in ev[:4]], ["ok"] * 4)
        self.assertEqual(ev[3]["details"]["test_geos_excluded"]["123"], "alert")
        self.assertNotIn("123", ev[3]["details"]["geo_status"])
        self.assertEqual(inc[3]["status"], "alert")

    def test_normal_ok_lost_alert(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            normal = self._run("normal", tmp)
            lost = self._run("lost", tmp)
        self.assertEqual({e["status"] for e in normal}, {"ok"})
        self.assertTrue(all(e["details"]["simulated"] for e in normal + lost))
        st = [e["status"] for e in lost]
        self.assertEqual(st[:3], ["ok"] * 3)
        self.assertEqual(st[3], "alert")
        self.assertIn("MT0", lost[3]["reason"])
        self.assertTrue(all(s == "alert" for s in st[4:]))
        self.assertIn("UDREI 15", lost[-1]["reason"])
        for e in normal + lost:
            self.assertTrue(e["details"].get("reason_en"))
        self.assertIn("MT0", lost[3]["details"]["reason_en"])
        self.assertIn("UDREI 15", lost[-1]["details"]["reason_en"])

    def test_no_data_is_unknown(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p = f"{tmp}/empty.ems"
            open(p, "w").close()
            args = monitor.argparse.Namespace(ems=[p], interval=60, geo="", site=None, lat=None, lon=None,
                                              tle="none", elev_mask=10.0, udrei_timeout=12.0, min_usable=4,
                                              max_crc_fail=0.1, simulated=False, data_source="test")
            ev = monitor.run(args)
        self.assertEqual([e["status"] for e in ev], ["unknown"])
        self.assertTrue(ev[0]["details"].get("reason_en"))


if __name__ == "__main__":
    unittest.main()
