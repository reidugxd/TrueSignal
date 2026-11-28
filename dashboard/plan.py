"""Pasii de raspuns din docs/response-plan.md, intre marcajele <!-- plan:KEY --> si <!-- /plan -->."""

from __future__ import annotations

import re
from pathlib import Path

PLAN_FILE = Path(__file__).resolve().parent.parent / "docs" / "response-plan.md"  # textul de referinta (RO)
# planul pe limba; o limba fara fisier, sau o sectiune lipsa din el, cade pe planul in romana
PLAN_FILES = {"ro": PLAN_FILE, "en": PLAN_FILE.with_name("response-plan.en.md")}
# Surse fara sectiune proprie la `alert`: ADS-B (avioane degradate in zona) are aceiasi pasi ca interferenta GNSS.
ALERT_PLAN = {"adsb": "gnss-interference"}
_RE = re.compile(r"<!--\s*plan:([a-z-]+)\s*-->(.*?)<!--\s*/plan\s*-->", re.S)


def plan_key(plans: dict[str, str], source: str, status: str) -> str:
    """Sectiunea pentru (sursa, status): `alert` -> sursa; altfel `sursa-status` daca exista
    (de exemplu `maritime-warning`), altfel pasii generici pentru status (`warning`, `unknown`).
    O sursa din ALERT_PLAN (adsb) foloseste la `alert` planul acela (`gnss-interference`)."""
    if status == "alert":
        return ALERT_PLAN.get(source, source)
    specific = f"{source}-{status}"
    return specific if specific in plans else status


def load_plans(path: Path = PLAN_FILE) -> dict[str, str]:
    """{cheie: text Markdown}. Fisier lipsa -> {} (dashboard-ul spune ca planul lipseste)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    return {k: body.strip() for k, body in _RE.findall(text)}


def load_plans_for(lang: str) -> dict[str, str]:
    """Planul in limba aleasa, completat cu sectiunile din planul in romana care lipsesc din el."""
    plans = load_plans(PLAN_FILE)
    path = PLAN_FILES.get(lang)
    if path and path != PLAN_FILE:
        plans = {**plans, **load_plans(path)}
    return plans


def plan_file_for(lang: str) -> Path:
    path = PLAN_FILES.get(lang, PLAN_FILE)
    return path if path.is_file() else PLAN_FILE
