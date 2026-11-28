"""Descarcarea (reincercari, marime, redirect), fara retea: .venv/bin/python -m unittest -v test_cop_verify (din copernicus/)."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import requests

import cop_verify

DATA = bytes(range(256)) * 40
SAFE = "S2X_TEST.SAFE"


class Resp:
    def __init__(self, status, body=b"", headers=None, drop=False):
        self.status_code, self.body, self.headers, self.drop = status, body, headers or {}, drop

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def iter_content(self, _):
        yield self.body
        if self.drop:
            raise requests.exceptions.ChunkedEncodingError("conexiune rupta")

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class Download(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.part = self.dir / f"{SAFE}.part"
        self.calls = []  # (url, Authorization, Range)
        self.tokens = iter(f"t{i}" for i in range(100))
        for target, name, value in (
                (cop_verify, "DOWNLOADS", self.dir), (cop_verify, "token", lambda: next(self.tokens)),
                (cop_verify, "fetch_catalog", lambda safe: {"Id": "x", "ContentLength": len(DATA)}),
                (cop_verify.time, "sleep", lambda _: None)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def run_download(self, *responses):
        queue = list(responses)

        def get(session, url, **kw):
            self.calls.append((url, session.headers.get("Authorization"), session.headers.get("Range")))
            return queue.pop(0)

        with mock.patch.object(requests.Session, "get", get), contextlib.redirect_stdout(io.StringIO()):
            out = cop_verify.download(SAFE)
        self.assertEqual(queue, [])
        self.assertEqual(out.read_bytes(), DATA)
        self.assertFalse(self.part.exists())

    def test_single_request(self):
        self.run_download(Resp(200, DATA))
        self.assertEqual([c[1:] for c in self.calls], [("Bearer t0", None)])

    def test_dropped_connection_restarts_with_new_token_and_no_range(self):
        self.run_download(Resp(200, DATA[:1000], drop=True), Resp(200, DATA))
        self.assertEqual(self.calls[1][1:], ("Bearer t1", None))

    def test_short_response_is_not_accepted(self):
        self.run_download(Resp(200, DATA[:10]), Resp(200, DATA))

    def test_server_error_is_retried(self):
        self.run_download(Resp(503), Resp(200, DATA))

    def test_leftover_part_is_overwritten(self):
        self.part.write_bytes(b"x" * (len(DATA) + 5))
        self.run_download(Resp(200, DATA))

    def test_gives_up_and_leaves_no_file(self):
        with self.assertRaises(SystemExit):
            self.run_download(*[Resp(200, DATA[:10]) for _ in range(cop_verify.ATTEMPTS)])
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_not_found_is_not_retried(self):
        with self.assertRaises(requests.HTTPError):
            self.run_download(Resp(404))
        self.assertEqual(len(self.calls), 1)

    def test_redirect_keeps_token_only_inside_cdse(self):
        ok = Resp(302, headers={"Location": "https://zipper.dataspace.copernicus.eu/a"})
        self.run_download(ok, Resp(200, DATA))
        self.assertEqual(self.calls[1][:2], ("https://zipper.dataspace.copernicus.eu/a", "Bearer t0"))
        for bad in ("https://evildataspace.copernicus.eu/a", "http://zipper.dataspace.copernicus.eu/a"):
            self.calls.clear()
            with self.assertRaises(SystemExit):
                self.run_download(Resp(302, headers={"Location": bad}))
            self.assertEqual(len(self.calls), 1)


if __name__ == "__main__":
    unittest.main()
