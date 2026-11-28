"""Teste pentru povestile use case-urilor: sursele propuse (scada, cargo), locul mobil, corelarea „operator orb,
loc viu”, verdictul doar pe sursele prezente si jurnalul de custodie (lantul de hash-uri).

  cd dashboard && .venv/bin/python -m unittest test_story
"""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import custody
from events import load_events, parse_line
from verdict import STALE_DEFAULT_MIN, correlate, site_verdict, visible_sites

T0 = datetime(2026, 11, 27, 2, 0, tzinfo=timezone.utc)
SITE = "dobrogea-wind"


def ev(minute, source, status, site=SITE, **details):
    return {"time": (T0 + timedelta(minutes=minute)).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": source, "site": site,
            "status": status, "reason": f"{source} {status}", "details": {"simulated": True, **details}}


def frame(lines):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.jsonl"
        p.write_text("\n".join(json.dumps(x) for x in lines) + "\n")
        return load_events(Path(d)).events


class ContractTest(unittest.TestCase):
    def test_new_sources_and_mobile_site_parse(self):
        for src in ("scada", "cargo"):
            e, why = parse_line(json.dumps(ev(0, src, "ok")))
            self.assertIsNotNone(e, why)
        e, why = parse_line(json.dumps(ev(0, "cargo", "ok", site="cargo-1")))
        self.assertIsNotNone(e, why)
        e, why = parse_line(json.dumps(ev(0, "cargo", "ok", site="cargo-2")))
        self.assertIsNone(e)

    def test_mobile_site_only_when_it_has_events(self):
        df = frame([ev(0, "kineis", "ok")])
        self.assertEqual(visible_sites(df), ["constanta-terminal", "dobrogea-wind"])
        df = frame([ev(0, "kineis", "ok"), ev(0, "cargo", "ok", site="cargo-1")])
        self.assertIn("cargo-1", visible_sites(df))
        self.assertEqual(visible_sites(df, only_with_events=True), ["dobrogea-wind", "cargo-1"])

    def test_present_only_hides_sources_outside_the_story(self):
        df = frame([ev(0, "kineis", "ok"), ev(0, "scada", "ok")])
        now = T0 + timedelta(minutes=1)
        full = site_verdict(df, SITE, now, STALE_DEFAULT_MIN)
        self.assertEqual(full["status"], "unknown")  # copernicus, cams, galileo monitorizate, dar tacute
        story = site_verdict(df, SITE, now, STALE_DEFAULT_MIN, present_only=True)
        self.assertEqual(story["status"], "ok")
        self.assertEqual(set(story["sources"]), {"kineis", "scada"})


class BlindTest(unittest.TestCase):
    def lines(self, scada_until=60, box_until=90):
        return ([ev(m, "scada", "ok") for m in range(0, scada_until)]
                + [ev(m, "kineis", "ok", counter=m) for m in range(0, box_until + 1, 10)])

    def test_scada_silent_and_box_alive_is_blind(self):
        df = frame(self.lines())
        now = T0 + timedelta(minutes=75)
        v = site_verdict(df, SITE, now, STALE_DEFAULT_MIN, present_only=True)
        self.assertEqual(v["sources"]["scada"]["status"], "unknown")  # tacerea e `unknown`, niciodata `alert`
        c = [x for x in correlate(df, SITE, now) if x["type"] == "monitoring_blind"]
        self.assertEqual(len(c), 1)
        self.assertEqual({x["source"] for x in c[0]["sources"]}, {"scada", "kineis"})

    def test_not_blind_while_scada_reports(self):
        df = frame(self.lines(scada_until=76))
        self.assertFalse([x for x in correlate(df, SITE, T0 + timedelta(minutes=75)) if x["type"] == "monitoring_blind"])

    def test_not_blind_when_box_silent_too(self):
        df = frame(self.lines(box_until=40))  # cutia a tacut si ea: nu stim ca locul e viu
        self.assertFalse([x for x in correlate(df, SITE, T0 + timedelta(minutes=75)) if x["type"] == "monitoring_blind"])


class TheftTest(unittest.TestCase):
    def test_probable_theft_correlation(self):
        lines = [ev(0, "kineis", "ok", site="cargo-1", verified=True, counter=1),
                 ev(0, "cargo", "ok", site="cargo-1", open=False, jamming=False, ais="ok"),
                 ev(15, "kineis", "ok", site="cargo-1", verified=True, counter=2),
                 ev(15, "cargo", "alert", site="cargo-1", open=True, jamming=True, ais="contradicts", theft_probable=True)]
        c = [x for x in correlate(frame(lines), "cargo-1", T0 + timedelta(minutes=20)) if x["type"] == "probable_theft"]
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["confidence"], "high")
        self.assertEqual({x["source"] for x in c[0]["sources"]}, {"cargo", "kineis"})

    def test_no_theft_without_flag(self):
        lines = [ev(0, "kineis", "ok", site="cargo-1", verified=True, counter=1),
                 ev(0, "cargo", "warning", site="cargo-1", open=False, jamming=True, ais="ok")]
        self.assertFalse([x for x in correlate(frame(lines), "cargo-1", T0 + timedelta(minutes=5)) if x["type"] == "probable_theft"])


class CustodyTest(unittest.TestCase):
    def log(self):
        lines = [ev(0, "kineis", "ok", site="cargo-1", verified=True, counter=1, temperature=-18.0),
                 ev(0, "cargo", "ok", site="cargo-1", open=False, jamming=False, ais="ok", custody="carrier"),
                 ev(15, "kineis", "alert", site="cargo-1", verified=False, counter=1, temperature=-18.0),
                 ev(30, "kineis", "ok", site="cargo-1", verified=True, counter=2, temperature=-17.5),
                 ev(30, "cargo", "warning", site="cargo-1", open=False, jamming=True, ais="off", custody="carrier")]
        return custody.build_log(frame(lines), "cargo-1", T0 + timedelta(hours=1), "en")

    def test_chain_valid_and_counts(self):
        log = self.log()
        self.assertTrue(log["chain"]["valid"])
        self.assertFalse(log["chain"]["signed"])
        self.assertEqual((log["accepted"], log["rejected"]), (2, 1))
        rej = log["entries"][1]
        self.assertIsNone(rej["temperature_c"])  # valoarea unui mesaj respins nu e folosita
        self.assertEqual(rej["claimed_temperature_c"], -18.0)

    def test_tampering_breaks_the_chain(self):
        log = self.log()
        log["entries"][0]["temperature_c"] = -18.5
        self.assertFalse(custody.verify_chain(log["entries"]))

    def test_markdown_says_simulated_and_unsigned(self):
        md = custody.to_markdown(self.log())
        self.assertIn("SIMULATED", md)
        self.assertIn("Not yet signed", md)


if __name__ == "__main__":
    unittest.main()
