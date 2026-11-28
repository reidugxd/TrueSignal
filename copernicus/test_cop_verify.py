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


# ---------------------------------------------------------------- verificarea (fara retea, urma semnata local)

def _signed_product(tmp: Path, name: str = SAFE, signed_name: str | None = None, size_delta: int = 0):
    """Arhiva .SAFE.zip + catalog + urma CREATE semnata cu un certificat de test (CN-ul CDSE, cheie nefixata)."""
    import base64, datetime as dt, json, zipfile
    import blake3
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa

    zp = tmp / f"{name}.zip"
    with zipfile.ZipFile(zp, "w") as z:
        z.writestr(f"{name}/a.jp2", DATA)
    b3 = blake3.blake3(zp.read_bytes()).hexdigest()
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subj = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, cop_verify.TRACE_CERT_CN)])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(subj).issuer_name(subj).public_key(key.public_key())
            .serial_number(1).not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=1))
            .sign(key, hashes.SHA256()))
    msg = json.dumps({"name": f"{signed_name or name}.zip", "event": "CREATE", "hash": b3,
                      "size": zp.stat().st_size + size_delta,
                      "contents": [{"path": f"{name}/a.jp2", "hash": blake3.blake3(DATA).hexdigest()}]})
    sig = key.sign(msg.encode(), padding.PKCS1v15(), hashes.SHA256())
    tr = {"event": "CREATE", "timestamp": now.isoformat().replace("+00:00", "Z"),
          "signature": {"algorithm": "RSA-SHA256", "message": msg, "signature": base64.b64encode(sig).decode(),
                        "certificate": base64.b64encode(cert.public_bytes(serialization.Encoding.DER)).decode()}}
    cat = {"Checksum": [{"Algorithm": "BLAKE3", "Value": b3}],
           "GeoFootprint": {"type": "Polygon", "coordinates": [[[28.25, 44.25], [28.23, 43.26], [29.58, 43.24],
                                                                [29.63, 44.22], [28.25, 44.25]]]}}
    return zp, cat, [tr]


class Verify(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)

    def run_verify(self, zp, cat, traces, safe=SAFE):
        with mock.patch.object(cop_verify, "get_meta", return_value=(cat, traces, "online")):
            return cop_verify.verify(zp, safe)

    def test_match_with_site_from_footprint(self):
        zp, cat, tr = _signed_product(self.dir)
        ev = self.run_verify(zp, cat, tr)
        self.assertEqual(ev["status"], "warning")            # cheia de test nu e in TRACE_KEY_PINS
        self.assertEqual(ev["site"], "constanta-terminal")
        self.assertTrue(all(ev["details"]["checks"].values()))
        cat["GeoFootprint"]["coordinates"] = [[[-90, -69], [-89, -69], [-89, -70], [-90, -70], [-90, -69]]]
        self.assertNotIn("site", self.run_verify(zp, cat, tr))  # Antarctica: global

    def test_signed_name_and_size_must_match(self):
        zp, cat, tr = _signed_product(self.dir, signed_name="S2X_OTHER.SAFE", size_delta=5)
        ev = self.run_verify(zp, cat, tr)
        self.assertEqual(ev["status"], "alert")
        self.assertIn("alt produs", ev["reason"])
        self.assertIn("marimea", ev["reason"])

    def test_malformed_trace_is_alert_not_traceback(self):
        zp, cat, tr = _signed_product(self.dir)
        tr[0]["signature"]["certificate"] = "nu-e-base64!"
        ev = self.run_verify(zp, cat, tr)
        self.assertEqual(ev["status"], "alert")
        self.assertIn("malformata", ev["reason"])
        del tr[0]["signature"]["certificate"]
        self.assertEqual(self.run_verify(zp, cat, tr)["status"], "alert")

    def test_malformed_archive_is_alert(self):
        zp, cat, tr = _signed_product(self.dir)
        zp.write_bytes(b"nu e zip")
        ev = self.run_verify(zp, cat, tr)
        self.assertEqual(ev["status"], "alert")
        missing = self.run_verify(self.dir / "lipsa.SAFE.zip", cat, tr)
        self.assertEqual(missing["status"], "unknown")

    def test_tampered_copy_is_simulated(self):
        zp, cat, tr = _signed_product(self.dir)
        t = zp.with_name(zp.name.replace(".SAFE.zip", ".tampered.SAFE.zip"))
        t.write_bytes(zp.read_bytes())
        self.assertTrue(self.run_verify(t, cat, tr)["details"]["simulated"])
