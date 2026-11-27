"""Teste pentru verdictul pe loc: python -m unittest dashboard/test_verdict.py (din dashboard/.venv)."""

import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from events import parse_line  # noqa: E402
from plan import load_plans  # noqa: E402
from verdict import sheet_markdown, site_verdict, verdict_sheet  # noqa: E402

NOW = datetime(2026, 11, 28, 10, 30, tzinfo=timezone.utc)
LIMITS = {"galileo": 2, "copernicus": 1440, "kineis": 15, "cams": 15, "egnos": 5}


def frame(*events):
    rows = []
    for i, e in enumerate(events):
        ev, why = parse_line(json.dumps(e))
        assert ev is not None, why
        ev["file"], ev["line"] = "t.jsonl", i + 1
        rows.append(ev)
    df = pd.DataFrame(rows)
    df["time"] = pd.to_datetime(df["time"], utc=True)
    return df.sort_values("time", kind="stable").reset_index(drop=True)


def ev(src, status, t, site=None, **details):
    e = {"time": t, "source": src, "status": status, "reason": f"{src} {status}", "details": details}
    if site:
        e["site"] = site
    return e


ALL_OK = [ev("galileo", "ok", "2026-11-28T10:29:30Z"), ev("copernicus", "ok", "2026-11-28T10:00:00Z"),
          ev("maritime", "ok", "2026-11-28T10:00:00Z", site="constanta-terminal"),
          ev("kineis", "ok", "2026-11-28T10:25:00Z", site="dobrogea-wind"),
          ev("cams", "ok", "2026-11-28T10:25:00Z", site="dobrogea-wind")]


class Verdict(unittest.TestCase):
    def test_all_ok_both_sites(self):
        df = frame(*ALL_OK)
        self.assertEqual(site_verdict(df, "constanta-terminal", NOW, LIMITS)["status"], "ok")
        v = site_verdict(df, "dobrogea-wind", NOW, LIMITS)
        self.assertEqual(v["status"], "ok")
        self.assertEqual((v["live"], v["total"]), (4, 4))

    def test_site_alert_stays_on_its_site(self):
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:29:00Z", site="constanta-terminal"))
        self.assertEqual(site_verdict(df, "constanta-terminal", NOW, LIMITS)["status"], "alert")
        self.assertEqual(site_verdict(df, "dobrogea-wind", NOW, LIMITS)["status"], "ok")

    def test_global_ok_does_not_hide_site_alert(self):
        # alerta locului e mai veche decat ultimul ok global: ramane alert
        df = frame(ev("galileo", "alert", "2026-11-28T10:29:00Z", site="constanta-terminal"),
                   ev("galileo", "ok", "2026-11-28T10:29:30Z"), ev("copernicus", "ok", "2026-11-28T10:00:00Z"))
        v = site_verdict(df, "constanta-terminal", NOW, LIMITS)
        self.assertEqual(v["sources"]["galileo"]["status"], "alert")
        self.assertEqual(v["sources"]["galileo"]["decided_by"], "site")

    def test_global_alert_reaches_every_site(self):
        df = frame(*ALL_OK, ev("copernicus", "alert", "2026-11-28T10:10:00Z"))
        for s in ("constanta-terminal", "dobrogea-wind"):
            self.assertEqual(site_verdict(df, s, NOW, LIMITS)["status"], "alert")

    def test_severity_order(self):
        df = frame(*ALL_OK[:2], ev("kineis", "warning", "2026-11-28T10:25:00Z", site="dobrogea-wind"))
        v = site_verdict(df, "dobrogea-wind", NOW, LIMITS)
        self.assertEqual(v["sources"]["cams"]["status"], "unknown")  # monitorizata, fara evenimente
        self.assertEqual(v["status"], "warning")  # warning > unknown

    def test_stale_source_is_unknown(self):
        df = frame(ev("galileo", "ok", "2026-11-28T10:20:00Z"), ev("copernicus", "ok", "2026-11-28T10:00:00Z"))
        v = site_verdict(df, "constanta-terminal", NOW, LIMITS)
        self.assertEqual(v["sources"]["galileo"]["status"], "unknown")
        self.assertEqual(v["status"], "unknown")

    def test_unmonitored_source_ignored_until_it_has_events(self):
        df = frame(*ALL_OK)
        self.assertNotIn("kineis", site_verdict(df, "constanta-terminal", NOW, LIMITS)["sources"])
        df = frame(*ALL_OK, ev("egnos", "alert", "2026-11-28T10:29:00Z"))
        self.assertEqual(site_verdict(df, "constanta-terminal", NOW, LIMITS)["status"], "alert")

    def test_since_is_start_of_current_status(self):
        df = frame(ev("galileo", "ok", "2026-11-28T10:28:00Z", site="constanta-terminal"),
                   ev("galileo", "alert", "2026-11-28T10:28:30Z", site="constanta-terminal"),
                   ev("galileo", "alert", "2026-11-28T10:29:30Z", site="constanta-terminal"))
        v = site_verdict(df, "constanta-terminal", NOW, LIMITS)
        self.assertEqual(pd.Timestamp(v["sources"]["galileo"]["since"]), pd.Timestamp("2026-11-28T10:28:30Z"))

    def test_unknown_site_rejected(self):
        ev_, why = parse_line(json.dumps(ev("kineis", "ok", "2026-11-28T10:00:00Z", site="elsewhere")))
        self.assertIsNone(ev_)
        self.assertIn("site", why)

    def test_sheet_has_plan_and_simulated(self):
        df = frame(*ALL_OK, ev("cams", "alert", "2026-11-28T10:28:00Z", site="dobrogea-wind", simulated=True))
        plans = load_plans()
        sheet = verdict_sheet(site_verdict(df, "dobrogea-wind", NOW, LIMITS), NOW, "test", "t", plans)
        self.assertEqual(sheet["verdict"], "alert")
        self.assertEqual(sheet["simulated_sources"], ["cams"])
        self.assertIn("cams", sheet["response_plan"])
        self.assertTrue(sheet["response_plan"]["cams"])
        self.assertIn("Verdict sheet", sheet_markdown(sheet))

    def test_egnos_counts_at_its_site_with_evidence(self):
        df = frame(*ALL_OK, ev("egnos", "alert", "2026-11-28T10:29:00Z", site="constanta-terminal",
                               simulated=True, geo_status={"136": "alert"}, data_source="EMS file"))
        v = site_verdict(df, "constanta-terminal", NOW, LIMITS)
        self.assertEqual(v["sources"]["egnos"]["status"], "alert")
        self.assertEqual(site_verdict(df, "dobrogea-wind", NOW, LIMITS)["status"], "ok")
        sheet = verdict_sheet(v, NOW, "test", "t", load_plans())
        eg = next(x for x in sheet["sources"] if x["source"] == "egnos")
        self.assertEqual(eg["streams"][0]["evidence"]["geo_status"], {"136": "alert"})
        self.assertIn("GPS L1 only", eg["known_limits"])
        self.assertIn("MT0", sheet["response_plan"]["egnos"])

    def test_maritime_warning_at_terminal_with_specific_plan(self):
        from verdict import STALE_DEFAULT_MIN
        # trecerea e de acum 3 zile (intarzierea GFW): cu limita implicita de 7 zile nu e veche
        base = [e for e in ALL_OK if e["source"] != "maritime"]
        df = frame(*base, ev("maritime", "warning", "2026-11-25T10:00:00Z", site="constanta-terminal",
                               detections=5, without_ais=2, without_ais_positions=[{"lat": 44.1, "lon": 28.88,
                                                                                    "detections": 1}]))
        v = site_verdict(df, "constanta-terminal", NOW, STALE_DEFAULT_MIN)
        self.assertEqual(v["sources"]["maritime"]["status"], "warning")
        self.assertEqual(v["status"], "warning")
        self.assertNotIn("maritime", site_verdict(df, "dobrogea-wind", NOW, STALE_DEFAULT_MIN)["sources"])
        sheet = verdict_sheet(v, NOW, "test", "t", load_plans())
        mar = next(x for x in sheet["sources"] if x["source"] == "maritime")
        self.assertEqual(mar["response_plan_key"], "maritime-warning")
        self.assertIn("VTS", sheet["response_plan"]["maritime-warning"])
        self.assertEqual(mar["streams"][0]["evidence"]["without_ais"], 2)
        self.assertIn("Global Fishing Watch", sheet_markdown(sheet))

    def test_maritime_monitored_at_terminal(self):
        df = frame(*[e for e in ALL_OK if e["source"] != "maritime"])
        v = site_verdict(df, "constanta-terminal", NOW, LIMITS)
        self.assertEqual(v["sources"]["maritime"]["status"], "unknown")  # monitorizata, fara treceri

    def test_plan_has_every_alert_type(self):
        plans = load_plans()
        for k in ("galileo", "copernicus", "kineis", "cams", "egnos", "maritime-warning", "warning", "unknown"):
            self.assertIn(k, plans)


if __name__ == "__main__":
    unittest.main()
