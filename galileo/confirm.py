"""Confirmarea alertelor OSNMA: un singur tag eșuat, izolat, dă `warning`, nu `alert`.

Fluxul galmon vine de la receptoare terțe, prin internet. Un tag eșuat izolat (restul tag-urilor ok, fără eșec de
cheie TESLA, MACSEQ, DSM-KROOT sau cheie publică) e mai probabil o eroare de bit sau de releu decât un atac.
Reguli (README, „Confirmarea alertei”):
  - eșec de cheie TESLA, MACSEQ, KROOT sau cheie publică                    -> `alert` imediat
  - tag-uri eșuate la cel puțin MIN_SATS_ALERT sateliți în același subcadru -> `alert`
  - același satelit eșuat și în subcadrul precedent (cel mult MAX_GAP_S)    -> `alert` (2 subcadre la rând)
  - cel puțin MIN_TAGS_WINDOW tag-uri eșuate în ultimele WINDOW_S secunde   -> `alert`
  - altfel (un eșec izolat)                                                 -> `warning`, „de confirmat”
Doar biblioteca standard.
"""
from __future__ import annotations

from datetime import datetime

MIN_SATS_ALERT = 2
MAX_GAP_S = 60          # subcadrele sunt la 30 s; 60 s acceptă un subcadru lipsă de la releu
WINDOW_S = 300          # 10 subcadre
MIN_TAGS_WINDOW = 3


class Confirmer:
    def __init__(self):
        self.prev_t: datetime | None = None
        self.prev_failed: set[int] = set()
        self.window: list[tuple[datetime, int]] = []   # (timpul subcadrului, tag-uri eșuate)

    def apply(self, t: datetime, status: str, reason: str, details: dict) -> tuple[str, str]:
        """Primește ieșirea lui classify() pentru subcadrul de la `t`; întoarce (status, reason) după confirmare.
        Modifică `details` (reason_en, `confirmation`). Trebuie apelat pentru fiecare subcadru, în ordine."""
        tags_failed = int(details.get("tags_failed") or 0)
        failed = set(details.get("sats_failed") or [])
        self.window = [(wt, n) for wt, n in self.window if 0 <= (t - wt).total_seconds() <= WINDOW_S]
        self.window.append((t, tags_failed))
        consecutive = (self.prev_t is not None and 0 < (t - self.prev_t).total_seconds() <= MAX_GAP_S
                       and bool(failed & self.prev_failed))
        self.prev_t, self.prev_failed = t, failed
        if status != "alert":
            return status, reason
        hard = (details.get("tesla_keys_failed") or 0) or (details.get("macseq_failed") or 0) \
            or details.get("kroot_failed") or details.get("pkr_failed")
        in_window = sum(n for _, n in self.window)
        if hard:
            why = "material criptografic (cheie TESLA, MACSEQ, KROOT sau cheie publică)"
        elif len(failed) >= MIN_SATS_ALERT:
            why = f"{len(failed)} sateliți în același subcadru"
        elif consecutive:
            why = "același satelit, 2 subcadre la rând"
        elif in_window >= MIN_TAGS_WINDOW:
            why = f"{in_window} tag-uri eșuate în {WINDOW_S // 60} min"
        else:
            details["confirmation"] = "isolated"
            details["reason_en"] = (details.get("reason_en") or "") + \
                "; isolated failure (other tags ok), to be confirmed: alert needs 2 subframes in a row or more tags"
            return "warning", reason + "; eșec izolat (restul tag-urilor ok), de confirmat: alerta cere 2 subcadre " \
                                     "la rând sau mai multe tag-uri"
        details["confirmation"] = why
        return "alert", reason
