"""Pasii de raspuns din docs/response-plan.md, intre marcajele <!-- plan:KEY --> si <!-- /plan -->."""

from __future__ import annotations

import re
from pathlib import Path

PLAN_FILE = Path(__file__).resolve().parent.parent / "docs" / "response-plan.md"
_RE = re.compile(r"<!--\s*plan:([a-z]+)\s*-->(.*?)<!--\s*/plan\s*-->", re.S)


def load_plans(path: Path = PLAN_FILE) -> dict[str, str]:
    """{cheie: text Markdown}. Fisier lipsa -> {} (dashboard-ul spune ca planul lipseste)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    return {k: body.strip() for k, body in _RE.findall(text)}
