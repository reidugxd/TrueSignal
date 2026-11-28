"""Teste pentru regulile marfii (drill/cargo_check.py).  python3 -m unittest drill/test_cargo_check.py"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cargo_check as cc  # noqa: E402

T0 = datetime(2026, 11, 27, 6, 0, tzinfo=timezone.utc)
SEA = (43.90, 29.10)


def msg(minute, temp=-18.0, light=1, osnma="ok", pos=SEA, verified=True):
    e = {"time": (T0 + timedelta(minutes=minute)).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": "kineis", "site": "reefer-1",
         "status": "ok", "details": {"verified": verified, "temperature": temp, "light": light, "osnma": osnma,
                                     "counter": minute, "simulated": True}}
    if pos:
        e["lat"], e["lon"] = pos
    return e


def run(msgs):
    return cc.check(msgs, "reefer-1", [("06:00", "carrier")])


class CargoCheckTest(unittest.TestCase):
    def test_normal_is_ok(self):
        out = run([msg(m) for m in range(0, 60, 15)])
        self.assertEqual({e["status"] for e in out}, {"ok"})

    def test_rejected_messages_are_not_used(self):
        out = run([msg(0), msg(10, temp=-5.0, verified=False)])
        self.assertEqual(len(out), 1)

    def test_temperature_limit_two_in_a_row(self):
        out = run([msg(0, -18), msg(15, -14.5), msg(30, -14.0)])
        self.assertEqual([e["status"] for e in out], ["ok", "warning", "alert"])

    def test_short_defrost_is_not_a_trend(self):
        temps = [-18.0, -18.2, -16.9, -16.2, -17.3, -18.0]
        self.assertEqual({e["status"] for e in run([msg(15 * i, t) for i, t in enumerate(temps)])}, {"ok"})

    def test_steady_rise_for_an_hour_is_a_warning(self):
        out = run([msg(15 * i, -18.0 + 0.25 * i) for i in range(5)])
        self.assertEqual(out[-1]["status"], "warning")
        self.assertTrue(out[-1]["details"]["trend_c_per_h"])

    def test_door_open_then_seal_warning(self):
        out = run([msg(0), msg(5, light=150), msg(15), msg(30)])
        self.assertEqual([e["status"] for e in out], ["ok", "alert", "warning", "warning"])
        self.assertIn("check the seal", out[-1]["details"]["reason_en"])

    def test_jump_onto_land_with_osnma_fail_is_untrusted(self):
        out = run([msg(0), msg(15, osnma="fail", pos=(44.06, 28.30))])
        self.assertEqual(out[-1]["status"], "alert")
        d = out[-1]["details"]
        self.assertEqual(d["position_check"], "untrusted")
        self.assertTrue(d["on_land"])
        self.assertEqual((out[-1]["lat"], out[-1]["lon"]), SEA)  # ramane ultima pozitie de incredere

    def test_start_in_a_terminal_on_shore_is_fine(self):
        out = run([msg(0, pos=(44.155, 28.640)), msg(15, pos=(44.155, 28.640))])
        self.assertEqual({e["status"] for e in out}, {"ok"})


if __name__ == "__main__":
    unittest.main()
