"""Teste pentru reimprospatarea TLE (tle.py si firul din server.py). Fara retea: CelesTrak e simulat.

    cd dashboard && .venv/bin/python -m unittest -v test_tle.py
"""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import server
import tle

REAL = Path(__file__).resolve().parent / "web" / "tle"


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class TleRefresh(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        for f in ("kineis.txt", "sentinel1.txt"):
            (self.out / f).write_text((REAL / f).read_text())
        self.old = _iso(datetime.now(timezone.utc) - timedelta(hours=30))
        (self.out / "meta.json").write_text(json.dumps({"fetched_utc": self.old}))
        self.before = {p.name: p.read_bytes() for p in self.out.iterdir()}
        patches = [mock.patch.object(tle, "OUT", self.out), mock.patch.object(tle.time, "sleep", lambda s: None)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def files(self):
        return {p.name: p.read_bytes() for p in self.out.iterdir()}

    def test_network_down_keeps_old_copy(self):
        with mock.patch.object(tle, "fetch", side_effect=urllib.error.URLError("no network")):
            self.assertFalse(server.refresh_tle_once())
        self.assertEqual(self.files(), self.before)

    def test_bad_answer_keeps_old_copy(self):
        good = (REAL / "kineis.txt").read_text()
        broken = good.replace(good.splitlines()[1], good.splitlines()[1][:-1] + "0", 1)  # suma de control gresita
        for answer in ("<html>Service unavailable</html>", broken):
            with self.subTest(answer=answer[:20]), mock.patch.object(tle, "fetch", return_value=answer):
                self.assertFalse(server.refresh_tle_once())
            self.assertEqual(self.files(), self.before)

    def test_unexpected_error_does_not_escape(self):
        with mock.patch.object(tle, "main", side_effect=RuntimeError("boom")):
            self.assertFalse(server.refresh_tle_once())
        self.assertEqual(self.files(), self.before)

    def test_fresh_copy_is_not_fetched(self):
        (self.out / "meta.json").write_text(json.dumps({"fetched_utc": _iso(datetime.now(timezone.utc))}))
        with mock.patch.object(tle, "fetch", side_effect=AssertionError("must not fetch")):
            self.assertTrue(server.refresh_tle_once())

    def test_old_copy_is_refreshed(self):
        answers = {"KINEIS": (REAL / "kineis.txt").read_text(), "SENTINEL-1": (REAL / "sentinel1.txt").read_text()}
        with mock.patch.object(tle, "fetch", side_effect=lambda url: answers[url.split("NAME=")[1].split("&")[0]]):
            self.assertTrue(server.refresh_tle_once())
        meta = json.loads((self.out / "meta.json").read_text())
        self.assertGreater(meta["fetched_utc"], self.old)
        self.assertEqual(len(meta["files"]["kineis.txt"]["satellites"]), 25)
        self.assertFalse(list(self.out.glob("*.tmp")))

    def test_thread_runs_at_start_and_can_be_disabled(self):
        ran = threading.Event()
        with mock.patch.object(server, "refresh_tle_once", side_effect=ran.set):
            with mock.patch.dict("os.environ", {"TRUESIGNAL_TLE_REFRESH": "0"}):
                self.assertIsNone(server.start_tle_refresh())
            self.assertFalse(ran.wait(0.2))
            stop = server.start_tle_refresh()
            self.assertTrue(ran.wait(2))
            stop.set()


if __name__ == "__main__":
    unittest.main()
