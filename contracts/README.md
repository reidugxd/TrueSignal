# Contractul dintre module

Contractul se schimbă doar cu acordul echipei. Fișierul acesta îl explică pentru cine scrie un modul nou.

## Unde se scrie

Fiecare modul **adaugă** (append) câte o linie JSON în `data/events/<source>.jsonl`. O linie, un eveniment. Nu rescrie fișierul și nu șterge linii vechi. Dashboard-ul citește toate fișierele `data/events/*.jsonl`.

`data/` nu intră în git. Câteva linii de probă pentru fiecare modul stau în `contracts/samples/<source>.jsonl`.

## Formatul unei linii

```json
{"time":"2026-11-28T10:00:00Z","source":"galileo","status":"ok","reason":"text scurt","lat":44.43,"lon":26.10,"details":{}}
```

| Câmp | Obligatoriu | Valori |
| --- | --- | --- |
| `time` | da | UTC, ISO 8601, de exemplu `2026-11-28T10:00:00Z` |
| `source` | da | `galileo`, `copernicus`, `kineis` sau `cams` |
| `status` | da | `ok`, `warning`, `alert` sau `unknown` |
| `reason` | recomandat | text scurt, citit de om în dashboard |
| `lat`, `lon` | nu | grade zecimale (WGS84). Fără ele evenimentul nu apare pe hartă |
| `details` | nu | obiect JSON cu date specifice sursei |

## Reguli

- Date lipsă sau insuficiente înseamnă `unknown`, **niciodată** `ok`.
- Datele simulate au `"simulated": true` în `details`. Dashboard-ul le marchează vizibil.
- `kineis`: `details` are cel puțin `light` (valoarea brută 0–255) și `counter`. `lat` și `lon` sunt locul cunoscut al dispozitivului, din `.env` (nu avem GNSS).
- `cams`: scrie în `data/events/cams.jsonl`. Senzorul întunecat ziua dă `alert`. Datele CAMS lipsă dau `unknown`.

## Ce face dashboard-ul cu liniile

- Starea unei surse e `status`-ul ultimului ei eveniment, după `time`. O sursă fără evenimente apare ca `unknown`.
- O linie e ignorată (și listată în dashboard la „Linii ignorate”) dacă nu e JSON, nu e obiect, are `source` sau `status` în afara listei de mai sus, ori `time` lipsă sau invalid.
- `lat`/`lon` în afara intervalelor valide sunt ignorate, dar evenimentul rămâne.
- Un `time` fără fus orar e considerat UTC.

## Exemple

```json
{"time":"2026-11-28T10:20:00Z","source":"galileo","status":"alert","reason":"OSNMA: tag invalid pentru E24","lat":44.43,"lon":26.10,"details":{"svid":"E24"}}
{"time":"2026-11-28T12:15:00Z","source":"copernicus","status":"alert","reason":"Checksum diferit de catalog","details":{"product":"S2B_MSIL2A_..."}}
{"time":"2026-11-28T10:00:00Z","source":"kineis","status":"ok","reason":"HMAC valid, contor nou","lat":44.43,"lon":26.10,"details":{"light":172,"counter":42}}
{"time":"2026-11-28T13:00:00Z","source":"cams","status":"alert","reason":"Senzor întunecat ziua","lat":44.43,"lon":26.10,"details":{"light":12,"simulated":true}}
```

Exemple complete, cu toate cele patru surse și toate statusurile: `dashboard/mock/`.
