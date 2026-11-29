"""Teste pentru regulile marfii (drill/cargo_check.py).  python3 -m unittest drill/test_cargo_check.py"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cargo_check as cc  # noqa: E402

T0 = datetime(2026, 11, 26, 22, 0, tzinfo=timezone.utc)
SEA = (44.05, 29.55)
ROUTE = [(44.155, 28.640), (44.09, 28.72), (43.90, 29.05), (43.30, 29.15)]


def iso(m):
    return (T0 + timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%SZ")


def msg(m, light=1, jam=15, cn0=44, fix=True, pos=SEA, temp=9.0, verified=True):
    e = {"time": iso(m), "source": "kineis", "site": "cargo-1", "status": "ok",
         "details": {"verified": verified, "light": light, "sound": jam, "potentiometer": cn0, "temperature": temp,
                     "osnma": "ok" if fix else "unknown", "counter": m, "simulated": True}}
    if fix and pos:
        e["lat"], e["lon"] = pos
    return e


def ais_at(*ms, pos=SEA):
    return [{"time": iso(m), "lat": pos[0], "lon": pos[1]} for m in ms]


def run(msgs, **kw):
    return cc.check(msgs, "cargo-1", [("22:00", "carrier")], **kw)


class CargoCheckTest(unittest.TestCase):
    def test_normal_is_ok(self):
        out = run([msg(m) for m in range(0, 60, 15)], ais=ais_at(*range(0, 60, 5)))
        self.assertEqual({e["status"] for e in out}, {"ok"})

    def test_rejected_messages_are_not_used(self):
        self.assertEqual(len(run([msg(0), msg(10, light=200, verified=False)])), 1)

    def test_jamming_alone_is_a_warning(self):
        out = run([msg(0), msg(15, jam=220, cn0=9, fix=False)])
        self.assertEqual(out[-1]["status"], "warning")
        self.assertTrue(out[-1]["details"]["jamming"])
        self.assertEqual((out[-1]["lat"], out[-1]["lon"]), SEA)  # ramane ultima pozitie autentificata

    def test_ais_far_from_authenticated_position_is_spoofed(self):
        out = run([msg(0)], ais=[{"time": iso(0), "lat": 43.3, "lon": 29.15}])
        self.assertEqual(out[0]["status"], "alert")
        self.assertEqual(out[0]["details"]["ais"], "contradicts")

    def test_ais_off_is_a_warning(self):
        out = run([msg(30)], ais=ais_at(0))
        self.assertEqual(out[0]["details"]["ais"], "off")
        self.assertEqual(out[0]["status"], "warning")

    def test_hatch_jamming_and_ais_off_at_sea_is_probable_theft(self):
        msgs = [msg(0), msg(15, jam=220, cn0=9, fix=False), msg(30, light=120, jam=220, cn0=9, fix=False)]
        out = run(msgs, ais=ais_at(0, 5))                    # AIS oprit de la 22:05
        self.assertEqual(out[-1]["status"], "alert")
        self.assertTrue(out[-1]["details"]["theft_probable"])

    def test_hatch_and_jamming_without_ais_anomaly_is_not_theft(self):
        # contractul (`contracts/README.md`) cere toate trei: trapă + bruiaj + AIS oprit sau fals
        msgs = [msg(0), msg(15, jam=220, cn0=9, fix=False), msg(30, light=120, jam=220, cn0=9, fix=False)]
        for ais in (None, ais_at(*range(0, 35, 5))):
            out = run(msgs, ais=ais)
            self.assertEqual(out[-1]["status"], "alert")       # trapa deschisă pe mare, neplanificat
            self.assertFalse(out[-1]["details"]["theft_probable"])

    def test_hatch_open_in_port_without_jamming_is_not_theft(self):
        out = run([msg(0, pos=(44.155, 28.640)), msg(15, light=120, pos=(44.155, 28.640))])
        self.assertEqual(out[-1]["status"], "alert")  # deschisa neplanificat, dar nu furt probabil
        self.assertFalse(out[-1]["details"]["theft_probable"])

    def test_after_the_hatch_closes_it_stays_to_check(self):
        out = run([msg(0), msg(15, light=120), msg(30)])
        self.assertEqual(out[-1]["status"], "warning")
        self.assertIn("check the seal", out[-1]["details"]["reason_en"])

    def test_off_route_is_a_warning(self):
        out = run([msg(0, pos=SEA)], route=ROUTE)
        self.assertGreater(out[0]["details"]["off_route_nm"], 5)
        self.assertEqual(out[0]["status"], "warning")

    def test_cold_chain_rules_only_with_setpoint(self):
        out = run([msg(0, temp=-14.5), msg(15, temp=-14.0)], setpoint=-18.0)
        self.assertEqual([e["status"] for e in out], ["warning", "alert"])
        self.assertEqual({e["status"] for e in run([msg(0, temp=-14.5)])}, {"ok"})


if __name__ == "__main__":
    unittest.main()
