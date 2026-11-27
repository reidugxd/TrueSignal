# GAL: autenticitate Galileo (OSNMA)

Rulează [OSNMAlib](https://github.com/Algafix/OSNMA) v3.2.5 și scrie câte un eveniment pe subcadru Galileo (30 s GST)
în `data/events/galileo.jsonl`, după contractul din `HANDOFF.md` §3.

## Instalare (o dată)

```bash
./galileo/setup.sh
```

Clonează OSNMAlib v3.2.5 în `galileo/vendor/OSNMA` (sparse, ~10 MB în loc de ~417 MB) și creează `galileo/.venv`
cu Python 3.12 prin `uv`. Biblioteca nu e pe PyPI și nu are `setup.py`. Merkle tree-ul și cheia publică (PKID 2, în
vigoare din 2025-12-10) vin din clonă. Testat pe macOS (Darwin 25, Apple Silicon, Python 3.12).

## Pornire

Din rădăcina repo-ului:

```bash
# Flux live galmon (rulează până la Ctrl+C)
galileo/.venv/bin/python galileo/run_osnma.py galmon

# Înregistrare reală Septentrio (12 dec. 2025, ~78 min, durează ~3 s)
galileo/.venv/bin/python galileo/run_osnma.py sbf

# DEMO: aceeași înregistrare, cu efemeridele lui E19 modificate după 15 min -> alert (marcat simulated)
galileo/.venv/bin/python galileo/run_osnma.py sbf --tamper-svid 19
```

Opțiuni utile: `--max-subframes N` (oprire după N evenimente), `--out FIȘIER`, `--verbose` (logurile OSNMAlib).
Logurile complete OSNMAlib ajung în `galileo/.runs/` (ignorat de git; ~4 MB la o rulare `sbf`, câțiva MB pe oră pe galmon, se pot șterge oricând).

## Ce înseamnă fiecare status

| status | când |
| --- | --- |
| `ok` | OSNMAlib e pornit (lanț TESLA verificat cu cheia publică) și cel puțin un tag din subcadru s-a verificat, fără niciun eșec. |
| `alert` | cel puțin un tag, o cheie TESLA, un MACSEQ, DSM-KROOT sau cheia publică nu s-au verificat. `details.sats_failed` arată sateliții. |
| `warning` | Galileo transmite starea NMA `DONT_USE`: autentificarea nu e garantată. |
| `unknown` | nu sunt date OSNMA sau OSNMAlib nu poate verifica încă (pornire, așteaptă DSM-KROOT, nicio verificare în subcadru). Niciodată `ok`. |

`time` e timpul GST al subcadrului convertit în UTC (UTC = GST − 18 s). La înregistrare e data înregistrării,
nu momentul rulării; momentul rulării e în `details.processed_at`. Evenimentele nu au `lat`/`lon`: OSNMA nu dă o
poziție, iar fluxul galmon nu vine de la un receptor al nostru.

`details` conține: `input` (`galmon` sau `sbf`), `gst` [WN, TOW], `osnmalib_state`, `nmas`, `cpks`, `pkid`,
`sats_with_osnma`, `sats_authenticated`, `tags_ok`, `tags_failed`, `tesla_keys_ok`, `tesla_keys_failed`,
`macseq_failed`, eventual `sats_failed`, `recording` sau `feed`. Rularea cu `--tamper-svid` adaugă
`"simulated": true` și `tampered_svid`.

## Limite

- **Fluxul galmon arată mecanismul, nu detecție la fața locului.** Paginile I/NAV vin de la receptoarele rețelei
  galmon, nu de la un receptor în locul monitorizat (nu avem receptor GNSS). Un `ok` spune că semnalul Galileo
  primit de rețea e autentic, nu că semnalul din locul nostru nu e falsificat.
- OSNMA autentifică datele de navigație (efemeride, ceas, stare), nu măsurătorile de distanță. Un atac de tip
  replay/meaconing cu întârziere mică nu e prins doar de OSNMA; OSNMAlib cere o sincronizare de timp (TS = 30 s)
  pe care o presupunem, nu o verificăm.
- `--tamper-svid` e o simulare: modifică un bit din efemeride (word 1–4, ADKD0) în înregistrare și păstrează CRC-ul
  marcat valid. Arată ce vede sistemul când datele nu se potrivesc cu tag-urile, nu un atac real.
- La pornire primele subcadre sunt `unknown` până sosesc DSM-KROOT și o cheie TESLA (pe galmon, pe 27 nov.: ~1 min).
- Dacă fluxul galmon se oprește, nu se scriu evenimente noi (nu există încă un heartbeat `unknown`).
- Testat doar pe macOS; OSNMAlib e testată oficial pe Linux și Windows.
