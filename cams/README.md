# CAMS: plauzibilitatea datelor de teren

Compară lumina măsurată de senzorul de teren (evenimentele `kineis`) cu radiația solară dată de
Copernicus CAMS pentru același loc și moment. Un senzor întunecat în plină zi înseamnă senzor
acoperit, mutat sau date false la sursă. Scrie câte un eveniment `cams` pentru fiecare mesaj
`kineis` în `data/events/cams.jsonl`, după contract (`contracts/README.md`).

## Pornire

```bash
cd cams
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python --require-hashes -r requirements.txt
.venv/bin/python check.py          # citește data/events/kineis.jsonl, adaugă în data/events/cams.jsonl
```

`check.py` adaugă doar mesajele noi (cheie: ora, contorul și lumina mesajului kineis), deci poate fi
rulat repetat. Cu `--replace` rescrie tot fișierul de ieșire.

Opțiuni: `--input F [F ...]`, `--out F`, `--reference auto|cams|local`.

| `--reference` | Ce face |
| --- | --- |
| `auto` (implicit) | CAMS când se poate; altfel calcul clear-sky local (pvlib Ineichen), marcat în `details.ref_source` și `details.note` |
| `cams` | doar CAMS; fără date CAMS, fiecare eveniment are `status: "unknown"` |
| `local` | doar calculul local, fără rețea |

`details.reason_en` are același motiv ca `reason`, în engleză, construit din aceleași valori (pentru dashboard-ul în engleză); `reason` rămâne în română.

**`site`:** fiecare eveniment `cams` primește `site` din evenimentul `kineis` verificat (de exemplu `dobrogea-wind`).
Fără el, evenimentul ar fi global (`contracts/README.md`) și o alertă CAMS de la parcul eolian ar colora și terminalul din port.
Evenimentele `kineis` fără `site` (decodorul fără `DEVICE_SITE`) dau evenimente `cams` tot fără `site`.

**Referința în timp real e pvlib, nu CAMS.** CAMS are date cel mult până ieri, deci pentru mesajele de azi
`auto` folosește modelul local pvlib. Eticheta din motiv spune atunci „referința pvlib (clear-sky local, fără date
CAMS)”, iar `details.ref_label` e `pvlib (local clear-sky, no CAMS data)`. Pe scenă: „pvlib clear-sky în timp
real, reverificat cu CAMS a doua zi” (`check.py --reference cams --input <kineis de ieri>`).

## Date simulate (până vin date reale de la FW)

```bash
.venv/bin/python simulate_kineis.py --scenario normal  --out sim/kineis_normal.jsonl
.venv/bin/python simulate_kineis.py --scenario covered --out sim/kineis_covered.jsonl
.venv/bin/python check.py --input sim/kineis_normal.jsonl  --out sim/cams_normal.jsonl  --replace   # rezultat serie: ok
.venv/bin/python check.py --input sim/kineis_covered.jsonl --out sim/cams_covered.jsonl --replace   # rezultat serie: alert
```

- Locul: `DEVICE_LAT`/`DEVICE_LON` din `.env`, altfel București (44.43, 26.10), marcat; sau `--lat`/`--lon`.
- Un mesaj la 15 minute, o zi UTC (implicit azi; `--date YYYY-MM-DD`).
- `covered`: senzorul e acoperit între 09:00 și 12:00 UTC (`--cover-start`, `--cover-end`).
- Fiecare linie are `"simulated": true` și `"scenario"` în `details`; evenimentele `cams` le preiau.
- `--install` scrie seria în `data/events/kineis.jsonl`, dar refuză dacă fișierul conține deja
  vreo linie nesimulată (date reale de la FW).

Rulat pe 27 nov 2026, cu CAMS ADS real (`--reference cams`, serii pentru 26 nov, cer
`observed_cloud`): `normal` dă `ok=96`, `covered` dă `alert=12, ok=84`. Cu referința locală:
același rezultat pentru 8 seed-uri și 3 date (20 mar, 21 iun, 25 nov).

Comenzile cu CAMS real (data trebuie să fie cel mult ieri):

```bash
.venv/bin/python simulate_kineis.py --scenario normal  --date 2026-11-26 --out sim/kineis_normal.jsonl
.venv/bin/python check.py --input sim/kineis_normal.jsonl  --out sim/cams_normal.jsonl  --replace --reference cams
.venv/bin/python simulate_kineis.py --scenario covered --date 2026-11-26 --out sim/kineis_covered.jsonl
.venv/bin/python check.py --input sim/kineis_covered.jsonl --out sim/cams_covered.jsonl --replace --reference cams
```

## Sursa CAMS

- Atmosphere Data Store, dataset `cams-solar-radiation-timeseries` (CAMS solar radiation
  time-series: McClear pentru cer senin, plus all-sky). Parametrii au fost luați din formularul
  dataset-ului (`form.json` din catalogul ADS), nu presupuși:
  `sky_type` (`clear` sau `observed_cloud`), `location` (`latitude`, `longitude`), `altitude`
  (`-999` = altitudine din SRTM), `date` (`AAAA-LL-ZZ/AAAA-LL-ZZ`), `time_step` (`1minute`,
  `15minute`, `1hour`, `1day`, `1month`), `time_reference` (`universal_time`, `true_solar_time`),
  `data_format` (`csv`, `csv_expert`, `netcdf`).
- Cerem `observed_cloud` (dă și clear-sky, și all-sky), cu pas de 15 minute în UT; dacă eșuează,
  încercăm `clear`. Răspunsurile se păstrează în `cams/cache/`.
- **Date doar până ieri.** Formularul ADS permitea pe 27 nov data maximă 26 nov, și pentru
  clear-sky. Pentru mesajele de azi `auto` folosește rezerva locală, iar `cams` dă `unknown`.
  Pentru demo cu CAMS real: `simulate_kineis.py --date <ieri>`.
- Cotă ADS: câteva sute de cereri pe zi pe utilizator. Facem o cerere pe loc și zi.

### Configurare: un singur `.env`, în rădăcina repo-ului

Secretele și locul senzorului stau în `.env` din **rădăcina** repo-ului (ignorat de git, îl creează
omul). Codul îl citește cu python-dotenv. Nu folosim `cams/.env` sau `~/.cdsapirc`.

| Variabilă | Rol |
| --- | --- |
| `CDSAPI_URL` | `https://ads.atmosphere.copernicus.eu/api` |
| `CDSAPI_KEY` | cheia API (Personal Access Token) din profilul ADS |
| `DEVICE_LAT`, `DEVICE_LON` | locul declarat al senzorului, comun cu FW |

- Fără `CDSAPI_KEY`, sau dacă ADS refuză cererea (de exemplu 401), nu există date CAMS: cu
  `--reference cams` statusul e `unknown`, iar cu `auto` se folosește rezerva locală, marcată.
- `DEVICE_LAT`/`DEVICE_LON` se folosesc când un eveniment kineis nu are `lat`/`lon`; dacă lipsesc
  și ele, statusul e `unknown`. Generatorul simulat le folosește ca loc; dacă lipsesc, pune
  București (44.43, 26.10) și notează asta în `details.location_source`.

### Acces ADS (îl face omul)

1. Cont pe <https://ads.atmosphere.copernicus.eu>.
2. Pe pagina setului **CAMS solar radiation time-series** (`cams-solar-radiation-timeseries`),
   tab-ul Download, jos, la „Terms of use”: acceptă **CC-BY licence** (CC-BY-4.0). Altfel ADS
   refuză cererile.
3. Pune `CDSAPI_URL` și `CDSAPI_KEY` în `.env` din rădăcină.

## Cum se compară (praguri în capul fișierului `check.py`)

Senzorul nu e calibrat în W/m², deci comparăm tiparul, nu valoarea.

| Situație | Regulă | Status |
| --- | --- | --- |
| lipsește referința CAMS (sau `light`) | | `unknown` |
| noapte (soarele sub −6°) | lumină ≤ 100/255 | `ok` |
| noapte | lumină > 100/255 | `warning` (lumină artificială, senzor mutat, date false) |
| soare jos (clear-sky < 100 W/m²) | orice valoare | `ok` (comparație slabă) |
| zi (clear-sky ≥ 100 W/m²) | lumină ≤ 20/255 | **`alert`** senzor întunecat ziua |
| zi | raport lumină/clear-sky < 0,35 × mediana zilei | `warning`; `ok` dacă CAMS all-sky arată nori groși (all-sky/clear-sky < 0,35) |
| zi | corelația Spearman lumină vs. clear-sky pe zi < 0,3 (minim 6 puncte) | `warning` (lumina nu urmează soarele) |
| zi | altfel | `ok` |

Raportul folosește lumina normalizată (`light/255`) și clear-sky normalizat la maximul zilei, deci
contează forma curbei, nu scara.

## Limite

- Senzorul Grove de lumină nu e calibrat, se saturează în soare direct și depinde de orientare.
  Valoarea absolută nu se compară cu W/m².
- Pragurile (20/255 „întunecat”, 100 W/m² „zi”) sunt alese pentru modelul simulat. Trebuie
  reglate pe date reale de la FW. Un senzor la umbră sau în interior poate da `alert` fals.
- Fără CAMS all-sky (azi, sau doar clear-sky), norii groși pot da `warning` la scăderi bruște.
  Pragul de `alert` presupune că și o zi complet înnorată e mult mai luminoasă decât un senzor acoperit.
- Testul prinde „acoperit” sau „întuneric ziua”. Nu prinde date false care imită bine curba
  soarelui (de exemplu o înregistrare veche reluată). De asta se ocupă HMAC-ul și contorul din FW.
- `lat`/`lon` sunt locul declarat (`DEVICE_LAT`/`DEVICE_LON`), nu avem GNSS. Un dispozitiv mutat în altă țară dar
  la aceeași oră locală nu se vede.
- `time` e considerat momentul măsurătorii. Dacă decodorul pune ora recepției Kineis, aceasta poate
  întârzia câteva minute, până la circa 15 ([SpaceOps 2025, lucrarea 277](https://publications.spaceops.org/2025/download_by_id.php?id=0277);
  [FAQ Kineis](https://kineis.com/faq/)). La pași CAMS de 15 minute, eroarea e de cel mult un pas, dar
  dimineața și seara curba se schimbă repede. Un mesaj trimis când nu e niciun satelit deasupra se pierde
  (KIM1 nu are confirmări), nu întârzie. Placa nu are ceas, deci ora măsurătorii nu e semnată. De verificat cu FW.
- Mesajele `kineis` cu status `alert`/`unknown` (respinse de decodor) sunt sărite.
- Calea ADS reală e testată o singură dată (26 nov, București), cu un singur pas de timp (15 min).
  Parserul a citit CSV-ul real (`# Observation period;TOA;Clear sky GHI;...;GHI;...;Reliability`).
  Coloana `Reliability` nu e folosită încă.
- Pe 26 nov, CAMS all-sky arăta nori groși (all-sky/clear-sky până la 0,09). Seria simulată nu
  modelează norii reali, deci regula de `warning` pentru scăderi nu e încercată pe date reale.
- Datele de la FW încă nu există. Tot ce e în `data/events/` acum e simulat (`"simulated": true`).

## Fișiere

- `check.py`: verificarea, scrie `data/events/cams.jsonl`
- `simulate_kineis.py`: generatorul de serii `kineis` simulate
- `requirements.in` (specificația) și `requirements.txt` (generat, cu versiuni fixe și hash-uri), `.gitignore` (`.venv/`, `.env`, `cache/`, `sim/`)
- `../contracts/samples/cams.jsonl`: câteva linii de probă (noapte ok, zi ok, alert, unknown)
