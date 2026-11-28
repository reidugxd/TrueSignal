"""Teste pentru ciorna de raport NIS2: dashboard/.venv/bin/python -m unittest report/test_nis2.py (din radacina repo).

Pe datele `mock` (dashboard/mock/) si pe iesirea exercitiului (data/events-drill/; daca e gol, ruleaza intai
drill/run_drill.sh --fast). Plus cazuri mici, construite aici.
"""

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import nis2  # noqa: E402

DRILL = REPO / "data" / "events-drill"
HAS_DRILL = DRILL.is_dir() and any(DRILL.glob("*.jsonl"))
SITES = ["constanta-terminal", "dobrogea-wind"]


def all_values(report):
    for sec in report["sections"]:
        for f in sec["fields"]:
            yield sec["id"], f


def first_alert_line(name: str, site: str, source_status=("alert",)):
    """Prima linie alert a unui loc, citita direct din JSONL (independent de cod)."""
    for i, raw in enumerate((DRILL / name).read_text(encoding="utf-8").splitlines(), start=1):
        ev = json.loads(raw)
        if ev.get("site") == site and ev["status"] in source_status:
            return i, ev
    return None, None


def mini_sheet(verdict="ok", site="constanta-terminal", evaluated="2026-11-28T12:00:00Z"):
    return {"site": site, "site_name": "Test site", "site_lat": 44.1, "site_lon": 28.6, "verdict": verdict,
            "sources_live": "1 of 1", "evaluated_at": evaluated, "clock": "test", "events_dir": "t",
            "simulated_sources": [], "sources": [{"source": "maritime", "status": verdict, "known_limits": "x"}],
            "response_plan": {}}


def ev(time, source, status, site="constanta-terminal", **details):
    return {"time": time, "source": source, "site": site, "status": status, "reason": f"{source} {status}",
            "details": details, "file": f"{source}.jsonl", "line": 1}


class TestMock(unittest.TestCase):
    def test_all_stages_langs_sites(self):
        for site in SITES:
            for stage in nis2.STAGES:
                for lang in nis2.LANGS:
                    with self.subTest(site=site, stage=stage, lang=lang):
                        r = nis2.from_dashboard("mock", site, stage, lang)
                        json.dumps(r)  # serializabil
                        md = nis2.to_markdown(r)
                        self.assertTrue(md.startswith(f"> **{nis2.T[lang]['banner']}**"))
                        self.assertIn(nis2.T[lang]["banner"], md.rstrip().splitlines()[-1])  # si la sfarsit
                        self.assertTrue(r["draft"])
                        # datele mock sunt toate simulate: marcajul trebuie sa apara
                        self.assertTrue(r["simulated"])
                        self.assertIn(r["simulated_banner"], md)
                        # fiecare camp de completat apare marcat in Markdown
                        self.assertEqual(md.count(f"[{nis2.T[lang]['to_fill']}]"), len(r["to_fill"]))
                        for fid in ("legal_name", "aware_at", "significant", "cross_border", "applied"):
                            self.assertIn(fid, r["to_fill"])
                        self.assertEqual([s["id"] for s in r["sections"] if s["id"] != "limits"],
                                         [s for s in nis2.SECTIONS[stage] if s != "limits"])

    def test_stage_content(self):
        ew = {s["id"] for s in nis2.from_dashboard("mock", "dobrogea-wind", "early_warning", "en")["sections"]}
        fin = {s["id"] for s in nis2.from_dashboard("mock", "dobrogea-wind", "final", "en")["sections"]}
        self.assertNotIn("indicators", ew)
        self.assertTrue({"indicators", "description", "cause", "cer"} <= fin)

    def test_mock_evidence_and_suspicion(self):
        r = nis2.from_dashboard("mock", "dobrogea-wind", "notification", "en")
        self.assertEqual(r["malicious_suspected"], "yes")  # Kineis HMAC/replay, OSNMA tag, checksum in mock
        srcs = {e["source"] for e in r["evidence"]}
        self.assertTrue({"galileo", "kineis", "copernicus"} <= srcs)
        for e in r["evidence"]:
            for it in e["items"]:
                self.assertRegex(it["provenance"], r"^dashboard/mock/\w+\.jsonl:\d+$")


@unittest.skipUnless(HAS_DRILL, "data/events-drill/ e gol: ruleaza drill/run_drill.sh --fast")
class TestDrill(unittest.TestCase):
    def test_constanta_gnss_incident(self):
        r = nis2.from_dashboard("drill", "constanta-terminal", "notification", "en")
        line, first = first_alert_line("galileo.jsonl", "constanta-terminal")
        self.assertEqual(r["detected_at"], first["time"])  # prima degradare = prima alerta Galileo la terminal
        self.assertEqual(r["malicious_suspected"], "yes")
        fields = {f["id"]: f for _, f in all_values(r)}
        corr = " ".join(fields["correlation"]["value"])
        self.assertIn("confidence high", corr)
        self.assertIn("galileo, egnos, maritime", corr)
        ind = " ".join(fields["indicators_galileo"]["value"])
        self.assertIn("E19", ind)
        self.assertIn("BLAKE3", " ".join(fields["indicators_copernicus"]["value"]))
        # proveninta indica exact linia din JSONL
        gal = next(e for e in r["evidence"] if e["source"] == "galileo")
        self.assertEqual(gal["items"][0]["provenance"], f"data/events-drill/galileo.jsonl:{line}")
        self.assertEqual(gal["items"][0]["evidence"]["sats_failed"], [19])
        self.assertIn("galileo", r["simulated_sources"])

    def test_dobrogea_field_compromise(self):
        r = nis2.from_dashboard("drill", "dobrogea-wind", "final", "ro")
        fields = {f["id"]: f for _, f in all_values(r)}
        self.assertEqual(r["malicious_suspected"], "yes")
        self.assertIn(nis2.T["ro"]["cause"]["field_compromise"], fields["root_cause"]["value"])
        kin = " ".join(fields["indicators_kineis"]["value"])
        self.assertIn("raw ", kin)
        self.assertIn("HMAC", kin)
        # galileo/copernicus sunt `ok` la parc: nu apar ca afectate
        self.assertEqual({e["source"] for e in r["evidence"]}, {"kineis", "cams"})
        self.assertIn(nis2.T["ro"]["progress_yes"], fields["progress_report"]["value"])

    def test_cli_writes_file(self):
        out = REPO / "report" / ".test-out.md"
        try:
            self.assertEqual(nis2.main(["--mode", "drill", "--site", "constanta-terminal", "--stage", "final",
                                        "--lang", "ro", "--out", str(out)]), 0)
            self.assertIn("DRAFT: de verificat de operator înainte de trimitere", out.read_text(encoding="utf-8"))
        finally:
            out.unlink(missing_ok=True)


class TestRules(unittest.TestCase):
    def test_no_degradation(self):
        r = nis2.build_report(mini_sheet("ok"), [ev("2026-11-28T11:00:00Z", "galileo", "ok", site=None)],
                              "early_warning", "ro", correlations=[])
        self.assertEqual(r["malicious_suspected"], "no")
        self.assertIsNone(r["detected_at"])
        self.assertFalse(r["simulated"])
        self.assertIsNone(r["simulated_banner"])

    def test_only_plausibility_is_undetermined(self):
        r = nis2.build_report(mini_sheet("warning"), [ev("2026-11-26T10:00:00Z", "maritime", "warning",
                                                         pass_time="2026-11-26T10:00:00Z")],
                              "notification", "en", correlations=[])
        self.assertEqual(r["malicious_suspected"], "undetermined")
        self.assertIsNone(r["first_alert_at"])

    def test_other_site_and_old_events_ignored(self):
        evs = [ev("2026-11-28T11:00:00Z", "kineis", "alert", site="dobrogea-wind"),   # alt loc
               ev("2026-11-26T11:00:00Z", "galileo", "alert"),                      # inafara ferestrei de 24 h
               ev("2026-11-28T11:30:00Z", "galileo", "warning", site=None, simulated=True)]  # global, conteaza
        r = nis2.build_report(mini_sheet("warning"), evs, "early_warning", "en")
        self.assertEqual([e["source"] for e in r["evidence"]], ["galileo"])
        self.assertEqual(r["detected_at"], "2026-11-28T11:30:00Z")
        self.assertTrue(r["simulated"])
        self.assertEqual(r["malicious_suspected"], "undetermined")  # warning, nu alerta criptografica

    def test_bad_stage(self):
        with self.assertRaises(ValueError):
            nis2.build_report(mini_sheet(), [], "weekly", "en")


if __name__ == "__main__":
    unittest.main()
