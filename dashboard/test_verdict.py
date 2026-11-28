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
        for k in ("galileo", "copernicus", "kineis", "cams", "egnos", "maritime-warning", "warning", "unknown",
                  "gnss-interference"):
            self.assertIn(k, plans)


class Translations(unittest.TestCase):
    """i18n.py: fiecare cheie in ambele limbi, aceleasi campuri, si toate cheile folosite exista."""

    def test_same_keys_in_en_and_ro(self):
        from i18n import T
        self.assertEqual(set(T["en"]) - set(T["ro"]), set(), "chei lipsa in RO")
        self.assertEqual(set(T["ro"]) - set(T["en"]), set(), "chei lipsa in EN")
        for k in T["en"]:
            self.assertTrue(T["en"][k].strip() and T["ro"][k].strip(), k)

    def test_same_placeholders(self):
        import string
        from i18n import T

        def fields(text):
            return sorted(f for _, f, _, _ in string.Formatter().parse(text) if f)
        for k in T["en"]:
            self.assertEqual(fields(T["en"][k]), fields(T["ro"][k]), k)

    def test_every_used_key_exists(self):
        import re
        from events import SITES as SITE_KEYS, SOURCES, STATUSES
        from i18n import T
        used = set()
        for name in ("verdict.py", "web/app.js", "web/watch.js", "watch.py", "server.py"):
            text = (Path(__file__).resolve().parent / name).read_text(encoding="utf-8")
            used |= set(re.findall(r"""\bt\(["']([a-z_]+)["']""", text))
            used |= set(re.findall(r"""\btr\(lang, ["']([a-z_]+)["']""", text))
        # cheile compuse (f"src_{s}", f"st_{status}" ...)
        used |= {f"src_{s}" for s in SOURCES} | {f"lane_{s}" for s in SOURCES} | {f"st_{s}" for s in STATUSES}
        used |= {f"site_{s}" for s in SITE_KEYS} | {f"note_{s}" for s in SITE_KEYS}
        used |= {f"mode_{m}" for m in ("live", "drill", "mock")} | {f"scope_{k}" for k in ("site", "global")}
        used |= {f"clock_{c}" for c in ("wall", "drill", "demo")} | {f"clock_{c}_sheet" for c in ("wall", "drill", "demo")}
        used = {k for k in used if not k.endswith("_")}  # prefixe de chei compuse, ca t("corr_conf_" + nivel)
        used |= {f"corr_conf_{c}" for c in ("high", "medium")}
        from verdict import CORRELATION_RULES
        used |= {f"corr_explain_{k}" for k in CORRELATION_RULES} | {f"corr_{k}" for k in CORRELATION_RULES}
        self.assertGreater(len(used), 50)
        for lang in ("en", "ro"):
            self.assertEqual(used - set(T[lang]), set(), f"chei folosite, dar lipsa in {lang}")

    def test_reason_en_with_fallback(self):
        from i18n import event_reason
        self.assertEqual(event_reason("motiv", {"reason_en": "reason"}, "en"), "reason")
        self.assertEqual(event_reason("motiv", {"reason_en": "reason"}, "ro"), "motiv")
        self.assertEqual(event_reason("motiv", {}, "en"), "motiv")  # fara reason_en: motivul original
        self.assertEqual(event_reason("motiv", {"reason_en": ""}, "en"), "motiv")
        self.assertEqual(event_reason(None, None, "en"), "")

    def test_sheet_follows_language(self):
        from verdict import LIMITS as KNOWN_LIMITS, LIMITS_RO
        self.assertEqual(set(KNOWN_LIMITS), set(LIMITS_RO))
        df = frame(*ALL_OK, ev("cams", "alert", "2026-11-28T10:28:00Z", site="dobrogea-wind", simulated=True,
                               reason_en="Sensor dark in daytime"))
        v = site_verdict(df, "dobrogea-wind", NOW, LIMITS)
        en = verdict_sheet(v, NOW, "test", "t", load_plans())
        ro = verdict_sheet(v, NOW, "test", "t", load_plans(), lang="ro")
        self.assertEqual(en["verdict"], ro["verdict"])  # logica nu depinde de limba
        cams_en = next(x for x in en["sources"] if x["source"] == "cams")
        cams_ro = next(x for x in ro["sources"] if x["source"] == "cams")
        self.assertEqual(cams_en["reason"], "Sensor dark in daytime")
        self.assertEqual(cams_ro["reason"], "cams alert")
        self.assertIn("Verdict sheet", sheet_markdown(en))
        self.assertIn("Fișa verdictului", sheet_markdown(ro))

    def test_stale_reason_localized(self):
        from verdict import source_reason
        df = frame(ev("galileo", "ok", "2026-11-28T10:20:00Z"), ev("copernicus", "ok", "2026-11-28T10:00:00Z"))
        g = site_verdict(df, "constanta-terminal", NOW, LIMITS)["sources"]["galileo"]
        self.assertEqual(source_reason(g, "en"), g["reason"])  # in engleza, textul de pana acum
        self.assertTrue(source_reason(g, "ro").startswith("veche (> 2 min)"))


class ResponsePlanFiles(unittest.TestCase):
    """docs/response-plan.md (RO, referinta) si docs/response-plan.en.md au aceleasi ID-uri de plan."""

    def test_same_plan_ids_in_both_languages(self):
        from plan import PLAN_FILES
        ro, en = load_plans(PLAN_FILES["ro"]), load_plans(PLAN_FILES["en"])
        self.assertTrue(ro)
        self.assertEqual(set(ro), set(en))
        for k in ro:
            self.assertTrue(en[k].strip(), k)

    def test_plan_follows_language_with_fallback(self):
        from plan import load_plans_for
        ro, en = load_plans_for("ro"), load_plans_for("en")
        self.assertIn("Primele 15 minute", ro["galileo"])
        self.assertIn("First 15 minutes", en["galileo"])
        self.assertEqual(load_plans_for("xx"), ro)  # limba fara fisier: planul in romana


class Correlation(unittest.TestCase):
    """correlate(): surse care se degradeaza impreuna la acelasi loc, in aceeasi fereastra."""

    def kinds(self, df, site):
        from verdict import correlate
        return {c["type"]: c for c in correlate(df, site, NOW)}

    def test_gnss_two_sources_medium(self):
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("adsb", "alert", "2026-11-28T10:28:00Z", site="constanta-terminal"))
        c = self.kinds(df, "constanta-terminal")["gnss_interference"]
        self.assertEqual(c["confidence"], "medium")
        self.assertEqual([x["source"] for x in c["sources"]], ["galileo", "adsb"])
        self.assertEqual(c["alt_cause"], [])
        self.assertEqual(pd.Timestamp(c["first"]), pd.Timestamp("2026-11-28T10:21:00Z"))
        self.assertIn("Constanța", c["title"]["en"])
        self.assertTrue(c["title"]["ro"].startswith("Interferență GNSS probabilă"))

    def test_gnss_three_sources_high_with_delayed_maritime(self):
        # trecerea GFW e de acum 3 zile (intarzierea datelor), dar inca in limita de vechime de 7 zile
        df = frame(*[e for e in ALL_OK if e["source"] != "maritime"],
                   ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("adsb", "warning", "2026-11-28T10:28:00Z", site="constanta-terminal"),
                   ev("maritime", "warning", "2026-11-25T10:30:00Z", site="constanta-terminal", without_ais=2))
        c = self.kinds(df, "constanta-terminal")["gnss_interference"]
        self.assertEqual(c["confidence"], "high")
        self.assertEqual(len(c["sources"]), 3)

    def test_egnos_is_an_alternative_cause_not_a_vote(self):
        # EGNOS degradat explica un GNSS degradat (integritatea GPS anuntata), nu voteaza pentru interferenta locala
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("egnos", "alert", "2026-11-28T10:28:00Z", site="constanta-terminal"))
        self.assertNotIn("gnss_interference", self.kinds(df, "constanta-terminal"))
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("adsb", "alert", "2026-11-28T10:25:00Z", site="constanta-terminal"),
                   ev("egnos", "alert", "2026-11-28T10:28:00Z", site="constanta-terminal"))
        c = self.kinds(df, "constanta-terminal")["gnss_interference"]
        self.assertEqual([x["source"] for x in c["sources"]], ["galileo", "adsb"])
        self.assertEqual(c["alt_cause"], ["egnos_integrity"])

    def test_gnss_needs_a_local_timely_source(self):
        # galileo global (galmon) + maritime (vechi de zile): nicio sursa a locului, fara intarziere
        df = frame(*[e for e in ALL_OK if e["source"] not in ("maritime", "galileo")],
                   ev("galileo", "alert", "2026-11-28T10:21:00Z"),
                   ev("maritime", "warning", "2026-11-25T10:30:00Z", site="constanta-terminal", without_ais=2))
        self.assertNotIn("gnss_interference", self.kinds(df, "constanta-terminal"))

    def test_adsb_unknown_for_data_reasons_does_not_count(self):
        for cause, counts in (("few_aircraft", False), ("fetch_error", False), (None, True)):
            extra = {"unknown_cause": cause} if cause else {}
            df = frame(ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                       ev("adsb", "ok", "2026-11-28T10:05:00Z", site="constanta-terminal"),
                       ev("adsb", "unknown", "2026-11-28T10:12:00Z", site="constanta-terminal", **extra))
            self.assertEqual("gnss_interference" in self.kinds(df, "constanta-terminal"), counts, cause)

    def test_later_evidence_is_not_in_verdict_or_correlation(self):
        # o trecere Sentinel-1 publicata peste 4 zile (details.available_at) nu se stia „acum”
        later = ev("maritime", "warning", "2026-11-28T10:20:00Z", site="constanta-terminal", without_ais=2,
                   available_at="2026-12-02T10:20:00Z")
        df = frame(*[e for e in ALL_OK if e["source"] != "maritime"], later,
                   ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"))
        v = site_verdict(df, "constanta-terminal", NOW, LIMITS)
        self.assertEqual(v["sources"]["maritime"]["status"], "unknown")
        self.assertNotIn("gnss_interference", self.kinds(df, "constanta-terminal"))
        from datetime import datetime, timezone
        after = datetime(2026, 12, 2, 11, 0, tzinfo=timezone.utc)
        self.assertEqual(site_verdict(df, "constanta-terminal", after, {})["sources"]["maritime"]["status"], "warning")

    def test_site_bound_sources_ignore_global_events(self):
        df = frame(*[e for e in ALL_OK if e["source"] != "kineis"], ev("kineis", "alert", "2026-11-28T10:25:00Z"))
        v = site_verdict(df, "dobrogea-wind", NOW, LIMITS)
        self.assertEqual(v["sources"]["kineis"]["status"], "unknown")  # fara `site`: nu spune nimic despre loc
        # produsul T35TPJ e al terminalului: la parc copernicus nu e cerut, deci lipsa lui nu face locul `unknown`
        v = site_verdict(frame(*[e for e in ALL_OK if e["source"] != "copernicus"]), "dobrogea-wind", NOW, LIMITS)
        self.assertNotIn("copernicus", v["sources"])
        self.assertEqual(v["status"], "ok")

    def test_single_source_is_not_a_correlation(self):
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"))
        self.assertEqual(self.kinds(df, "constanta-terminal"), {})

    def test_unknown_from_start_does_not_count(self):
        df = frame(ev("galileo", "unknown", "2026-11-28T10:10:00Z", site="constanta-terminal"),
                   ev("egnos", "unknown", "2026-11-28T10:12:00Z", site="constanta-terminal"))
        self.assertEqual(self.kinds(df, "constanta-terminal"), {})

    def test_unknown_after_ok_counts(self):
        df = frame(ev("galileo", "ok", "2026-11-28T10:05:00Z", site="constanta-terminal"),
                   ev("galileo", "unknown", "2026-11-28T10:10:00Z", site="constanta-terminal"),
                   ev("adsb", "ok", "2026-11-28T10:06:00Z", site="constanta-terminal"),
                   ev("adsb", "unknown", "2026-11-28T10:12:00Z", site="constanta-terminal"))
        self.assertIn("gnss_interference", self.kinds(df, "constanta-terminal"))

    def test_sources_at_different_sites_do_not_correlate(self):
        df = frame(ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("egnos", "alert", "2026-11-28T10:28:00Z", site="dobrogea-wind"))
        self.assertEqual(self.kinds(df, "constanta-terminal"), {})
        self.assertEqual(self.kinds(df, "dobrogea-wind"), {})

    def test_outside_window_does_not_correlate(self):
        df = frame(ev("galileo", "alert", "2026-11-28T09:30:00Z", site="constanta-terminal"),
                   ev("egnos", "alert", "2026-11-28T10:28:00Z", site="constanta-terminal"))
        self.assertEqual(self.kinds(df, "constanta-terminal"), {})

    def test_field_compromise(self):
        df = frame(*ALL_OK, ev("kineis", "alert", "2026-11-28T10:26:00Z", site="dobrogea-wind"),
                   ev("cams", "alert", "2026-11-28T10:28:00Z", site="dobrogea-wind"))
        c = self.kinds(df, "dobrogea-wind")
        self.assertEqual(set(c), {"field_compromise"})
        self.assertEqual(c["field_compromise"]["plan_key"], "kineis")

    def test_correlation_does_not_change_verdict(self):
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("egnos", "alert", "2026-11-28T10:28:00Z", site="constanta-terminal"))
        before = site_verdict(df, "constanta-terminal", NOW, LIMITS)
        self.kinds(df, "constanta-terminal")
        self.assertEqual(site_verdict(df, "constanta-terminal", NOW, LIMITS), before)


class Adsb(unittest.TestCase):
    """Sursa `adsb` (adsb/monitor.py): integritatea GNSS raportata de avioane, plus Kp.
    Campurile folosite (contractul adsb asteapta confirmarea lui reidu): details.degraded_positions,
    details.possible_natural_cause, details.storm, details.kp."""

    JAM = dict(n_aircraft=27, n_with_integrity=26, n_degraded=8, share_degraded=0.308, kp=2.67, storm=False,
               possible_natural_cause=False, simulated=True,
               degraded_positions=[{"lat": 44.86, "lon": 29.49, "nic": 0, "nac_p": 0, "flight": "SIM040"}])

    def test_adsb_is_a_contract_source_with_stale_limit(self):
        from events import SOURCES
        from verdict import STALE_DEFAULT_MIN
        self.assertIn("adsb", SOURCES)
        self.assertEqual(STALE_DEFAULT_MIN["adsb"], 15)
        e, why = parse_line(json.dumps(ev("adsb", "alert", "2026-11-28T10:25:00Z", site="constanta-terminal", **self.JAM)))
        self.assertIsNotNone(e, why)
        df = frame(*ALL_OK, ev("adsb", "ok", "2026-11-28T10:00:00Z", site="constanta-terminal"))
        v = site_verdict(df, "constanta-terminal", NOW, {**LIMITS, "adsb": 15})
        self.assertEqual(v["sources"]["adsb"]["status"], "unknown")  # 30 min fara citire > 15 min
        self.assertNotIn("adsb", site_verdict(df, "dobrogea-wind", NOW, LIMITS)["sources"])  # alt loc

    def test_adsb_alert_uses_gnss_plan_and_sheet_evidence(self):
        from plan import plan_key
        plans = load_plans()
        self.assertEqual(plan_key(plans, "adsb", "alert"), "gnss-interference")
        self.assertEqual(plan_key(plans, "adsb", "warning"), "warning")
        df = frame(*ALL_OK, ev("adsb", "alert", "2026-11-28T10:25:00Z", site="constanta-terminal", **self.JAM))
        v = site_verdict(df, "constanta-terminal", NOW, {**LIMITS, "adsb": 15})
        sheet = verdict_sheet(v, NOW, "test", "t", plans)
        a = next(x for x in sheet["sources"] if x["source"] == "adsb")
        self.assertEqual(a["response_plan_key"], "gnss-interference")
        self.assertEqual(a["streams"][0]["evidence"]["n_degraded"], 8)
        self.assertIn("ADS-B", a["known_limits"])

    def test_adsb_joins_gnss_correlation(self):
        from verdict import correlate
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("adsb", "alert", "2026-11-28T10:25:00Z", site="constanta-terminal", **self.JAM))
        c = {x["type"]: x for x in correlate(df, "constanta-terminal", NOW)}["gnss_interference"]
        self.assertEqual([x["source"] for x in c["sources"]], ["galileo", "adsb"])
        self.assertFalse(c["possible_natural_cause"])
        self.assertFalse(any(x["delayed"] for x in c["sources"]))

    def test_storm_is_noted_not_lowered(self):
        from verdict import correlate, natural_cause
        storm = {**self.JAM, "kp": 5.67, "storm": True, "possible_natural_cause": True}
        df = frame(*ALL_OK, ev("galileo", "alert", "2026-11-28T10:21:00Z", site="constanta-terminal"),
                   ev("adsb", "alert", "2026-11-28T10:25:00Z", site="constanta-terminal", **storm))
        c = correlate(df, "constanta-terminal", NOW)[0]
        self.assertTrue(c["possible_natural_cause"])
        self.assertEqual(c["confidence"], "medium")  # nu scade
        v = site_verdict(df, "constanta-terminal", NOW, {**LIMITS, "adsb": 15})
        self.assertEqual(v["sources"]["adsb"]["status"], "alert")
        self.assertTrue(natural_cause({"storm": True}))
        self.assertFalse(natural_cause({"kp": 7}))  # doar campurile scrise de monitor decid
        self.assertFalse(natural_cause(None))


class PlainLanguage(unittest.TestCase):
    """docs/plain-language.json in server.py: textele exista in ambele limbi; ce lipseste nu se inventeaza."""

    def test_texts_loaded_per_language(self):
        import server
        for lang in ("en", "ro"):
            p = server.load_plain(lang)
            self.assertEqual(set(p["sources"]["galileo"]["alert"]), {"what_happened", "why_it_matters", "first_action"})
            self.assertIn("alert", p["sources"]["adsb"])
            self.assertIn("gnss_interference", p["correlations"])
            self.assertTrue(p["natural_cause"])
        self.assertNotEqual(server.load_plain("en")["sources"]["galileo"]["alert"]["what_happened"],
                            server.load_plain("ro")["sources"]["galileo"]["alert"]["what_happened"])
        self.assertNotIn("alert", server.load_plain("en")["sources"]["maritime"])  # maritime nu da niciodata alert

    def test_missing_text_gives_nothing(self):
        import tempfile
        from unittest import mock
        import server
        doc = {"sources": {"galileo": {"alert": {"en": {"what_happened": "Seal failed.", "why_it_matters": "  "}},
                                       "ok": {"ro": {"what_happened": "Doar în română."}}},
                           "nope": {"alert": {"en": {"what_happened": "x"}}}},
               "correlations": {"gnss_interference": {"en": {}}}}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "plain.json"
            f.write_text(json.dumps(doc), encoding="utf-8")
            with mock.patch.object(server, "PLAIN_FILE", f):
                p = server.load_plain("en")
            with mock.patch.object(server, "PLAIN_FILE", Path(d) / "missing.json"):
                empty = server.load_plain("en")
        self.assertEqual(p["sources"], {"galileo": {"alert": {"what_happened": "Seal failed."}}})
        self.assertEqual(p["correlations"], {})
        self.assertNotIn("natural_cause", p)
        self.assertEqual(empty, {"sources": {}, "correlations": {}})

    def test_page_escapes_plain_texts(self):
        js = (Path(__file__).resolve().parent / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn("<p>${esc(v)}</p>", js)
        self.assertIn("esc(S.plain.natural_cause)", js)
        self.assertIn("esc(S.plain.correlations[c.type].what_happened)", js)


if __name__ == "__main__":
    unittest.main()
