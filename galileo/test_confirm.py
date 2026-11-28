"""Teste pentru confirmarea alertelor OSNMA (fără rețea, fără OSNMAlib): .venv/bin/python -m unittest test_confirm"""
import unittest
from datetime import datetime, timedelta, timezone

from confirm import Confirmer

T0 = datetime(2026, 11, 28, 10, 41, 30, tzinfo=timezone.utc)


def sub(i, status="ok", tags_failed=0, sats=(), **kw):
    d = {"tags_failed": tags_failed, "reason_en": "x", **kw}
    if sats:
        d["sats_failed"] = list(sats)
    return T0 + timedelta(seconds=30 * i), status, "OSNMA", d


class TestConfirm(unittest.TestCase):
    def run_all(self, subs):
        c = Confirmer()
        return [c.apply(t, s, r, d)[0] for t, s, r, d in subs]

    def test_isolated_single_tag_is_warning(self):
        # cazul live din 28.11, 10:41:42Z: E09, 1 tag ADKD 12, restul ok
        out = self.run_all([sub(0), sub(1, "alert", 1, [9]), sub(2), sub(3)])
        self.assertEqual(out, ["ok", "warning", "ok", "ok"])

    def test_same_sv_two_subframes_is_alert(self):
        out = self.run_all([sub(0, "alert", 1, [19]), sub(1, "alert", 1, [19]), sub(2, "alert", 1, [19])])
        self.assertEqual(out, ["warning", "alert", "alert"])

    def test_two_sats_same_subframe_is_alert(self):
        self.assertEqual(self.run_all([sub(0, "alert", 2, [5, 9])]), ["alert"])

    def test_many_tags_in_window_is_alert(self):
        out = self.run_all([sub(0, "alert", 1, [9]), sub(3, "alert", 1, [11]), sub(6, "alert", 1, [12])])
        self.assertEqual(out, ["warning", "warning", "alert"])
        late = self.run_all([sub(0, "alert", 1, [9]), sub(20, "alert", 1, [11]), sub(40, "alert", 1, [12])])
        self.assertEqual(late, ["warning", "warning", "warning"])     # rare, la 10 min: izolate

    def test_crypto_material_failure_is_alert_at_once(self):
        for kw in ({"tesla_keys_failed": 1}, {"macseq_failed": 1}, {"kroot_failed": True}, {"pkr_failed": True}):
            self.assertEqual(self.run_all([sub(0, "alert", 0, [3], **kw)]), ["alert"])

    def test_reason_says_to_be_confirmed(self):
        c = Confirmer()
        t, s, r, d = sub(0, "alert", 1, [9])
        status, reason = c.apply(t, s, r, d)
        self.assertIn("de confirmat", reason)
        self.assertIn("to be confirmed", d["reason_en"])
        self.assertEqual(d["confirmation"], "isolated")


if __name__ == "__main__":
    unittest.main()
