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
| `source` | da | `galileo`, `copernicus`, `kineis`, `cams` sau `egnos` (extra) |
| `status` | da | `ok`, `warning`, `alert` sau `unknown` |
| `reason` | recomandat | text scurt, citit de om în dashboard |
| `site` | nu | locul monitorizat: `constanta-terminal` sau `dobrogea-wind`. Fără `site`, evenimentul e **global** |
| `lat`, `lon` | nu | grade zecimale (WGS84). Fără ele evenimentul nu apare pe hartă |
| `details` | nu | obiect JSON cu date specifice sursei |

## Reguli

- Date lipsă sau insuficiente înseamnă `unknown`, **niciodată** `ok`.
- Datele simulate au `"simulated": true` în `details`. Dashboard-ul le marchează vizibil.
- `kineis`: `details` are cel puțin `light` (valoarea brută 0–255) și `counter`. `lat` și `lon` sunt locul cunoscut al dispozitivului, din `.env` (nu avem GNSS).
- `cams`: scrie în `data/events/cams.jsonl`. Senzorul întunecat ziua dă `alert`. Datele CAMS lipsă dau `unknown`.

## Locuri (`site`)

| `site` | Ce e | Surse monitorizate |
| --- | --- | --- |
| `constanta-terminal` | terminalul de marfă din portul Constanța | `galileo`, `copernicus` |
| `dobrogea-wind` | parcul eolian din Dobrogea, unde stă kitul de teren Kineis | `galileo`, `copernicus`, `kineis`, `cams` |

- Un eveniment **fără** `site` e global (de exemplu fluxul galmon sau un produs Sentinel verificat pentru toată regiunea) și intră în verdictul **fiecărui** loc.
- Un eveniment cu `site` intră doar în verdictul locului său.
- Altă valoare decât cele două, sau un `site` care nu e text, face linia ignorată (apare la „Linii ignorate”). Nu o tratăm ca globală: o alertă a unui loc necunoscut nu trebuie să se întindă peste toate locurile.
- Pentru `kineis`, `site` vine din `--site` al decodorului sau din `DEVICE_SITE` din `.env`.

## Verdictul pe loc

Pentru fiecare loc și fiecare sursă, dashboard-ul ia **separat** ultimul eveniment cu `site` egal cu locul și ultimul eveniment global, fiecare cu limita lui de vechime. Starea sursei pe loc e cea mai gravă dintre cele două. Așa, un `ok` global nu ascunde o alertă a locului, iar o alertă globală apare la toate locurile.

Verdictul locului e cea mai gravă stare dintre sursele lui: `alert` > `warning` > `unknown` > `ok`.

- O sursă monitorizată la un loc, fără niciun eveniment (nici al locului, nici global), e `unknown`.
- O sursă nemonitorizată la un loc (de exemplu `kineis` la terminal) nu intră în verdict, cât timp nu are evenimente pentru acel loc. Dacă apar, intră.
- `egnos` nu e monitorizată implicit nicăieri. Intră în verdict de la primul eveniment.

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
{"time":"2026-11-28T10:21:00Z","source":"galileo","site":"constanta-terminal","status":"alert","reason":"OSNMA: autentificare eșuată (E19)","details":{"sats_failed":[19],"simulated":true}}
{"time":"2026-11-28T10:30:00Z","source":"kineis","site":"dobrogea-wind","status":"alert","reason":"Mesaj respins: HMAC invalid","lat":44.58,"lon":28.55,"details":{"light":20,"counter":4,"verified":false,"simulated":true}}
```

Exemple complete, cu toate cele patru surse și toate statusurile: `dashboard/mock/` (fără `site`, deci globale). Un exercițiu complet pe cele două locuri: `drill/run_drill.sh`, care scrie în `data/events-drill/`.
