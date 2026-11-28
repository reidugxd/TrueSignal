# adsb: interferență GNSS reală din integritatea raportată de avioane (ADS-B) + vremea spațială (Kp)

Modul extra. Întrebarea la care răspunde: **avioanele care zboară acum în jurul locului își raportează poziția
GNSS cu integritatea normală?** Fiecare avion cu ADS-B (DO-260B) transmite, pe lângă poziție, cât de sigur e
de ea: NIC (raza de izolare) și NACp (precizia). Când un avion intră într-o zonă bruiată sau falsificată, valorile
scad. Mai multe avioane degradate în aceeași zonă înseamnă probabil interferență GNSS. Asta e o măsurătoare
**reală**, nu simulată, chiar dacă nu avem receptor în port. Marea Neagră are bruiaj documentat.

Fiecare citire devine un eveniment `adsb` în `data/events/adsb.jsonl`, cu `site` și `lat`/`lon` ale locului.

## Pornire

```bash
cd adsb
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python --require-hashes -r requirements.txt   # doar h3, pentru --gpsjam

.venv/bin/python monitor.py --site constanta-terminal --once                  # date reale (adsb.lol + NOAA)
.venv/bin/python monitor.py --site constanta-terminal --interval 300          # buclă, minim 180 s
.venv/bin/python monitor.py --site constanta-terminal --once --gpsjam         # + rezumatul GPSJam de ieri
.venv/bin/python monitor.py --site constanta-terminal --sample normal         # simulat, fără rețea -> ok
.venv/bin/python monitor.py --site constanta-terminal --sample jammed         # simulat, fără rețea -> alert
.venv/bin/python -m unittest -v test_adsb                                     # teste, fără rețea
```

- Opțiuni: `--site constanta-terminal|dobrogea-wind`, `--radius-nm` (implicit 80, maxim 250; vezi „Raza”),
  `--once` (implicit) sau `--interval SECUNDE`, `--sample normal|jammed|fișier.json`, `--gpsjam`,
  `--out FIȘIER` (implicit `data/events/adsb.jsonl`; adaugă linii).
- **`adsb.py` folosește doar biblioteca standard**, ca să-l poată importa serverul dashboard-ului. `monitor.py`
  la fel. `h3` (singura dependență) se încarcă doar în `gpsjam_region`; fără el, funcția întoarce `available: false`.
- Fără chei, fără `.env`. User-Agent generic: `TrueSignal-integrity-monitor/0.1 (hackathon proof of concept)`.
- `sample/normal.json` și `sample/jammed.json` sunt **simulate** (`"_truesignal": {"simulated": true}`), cu avioane
  inventate (`SIMxxx`, hex `5e0xxx`). Evenimentele lor au `details.simulated: true`. Le regenerează
  `sample/make_samples.py`. Forma lor e cea a răspunsurilor reale din 28.11.2026.

## Interfața `adsb.py` (o folosește pagina Watch)

| Funcție | Întoarce |
| --- | --- |
| `fetch_point(lat, lon, radius_nm, timeout=10)` | `list[dict]`, câte unul pe avion: `hex, flight, lat, lon, alt_baro, nic, nac_p, seen_pos, degraded` (bool sau `None`), `why` (text scurt). Ridică `adsb.FetchError` (`.status`, `.retry_after`) |
| `fetch_kp(timeout=10)` | `{"time": "…Z", "kp": float, "storm": bool}`; `storm` = Kp ≥ 5. Ridică `FetchError` |
| `summarize(aircraft, kp)` | `n_aircraft, n_with_integrity, n_degraded, share_degraded, status, reason, reason_en`, plus `share_degraded_adj, kp, storm, possible_natural_cause, degraded_positions`. `kp` poate fi `None` |
| `mark_history(aircraft, snapshots, now=None)`, `snapshots_from(history)`, `counted(a)` | „Cum numărăm”: `jam` din istoric; `counted` = avion degradat care intră în status |
| `characterize(aircraft, history=None, *, kp=None, now=None, center=None, prev=None)` | caracterizarea efectului: `zone`, `intensity`, `duration`, `spoofing`, `hint`, `natural`, `type_known: false`, `type_note`, `snapshot` (vezi „Caracterizarea”) |
| `pattern(readings, now=None)` | durata și tiparul din citirile unui loc (`[{time, status}]`); îl folosește și dashboard-ul |
| `describe(characterization, lang)` | textele „Caracterizare” în `ro`/`en`: `lines` (`zone`, `intensity`, `duration`, `hint`, `kp`), `brief`, `type_note` |
| `gpsjam_region(date, lat, lon, radius_km)` | rezumatul zilei din GPSJam: `available, n_hexes, n_red, n_yellow, aircraft_good, aircraft_bad, worst_hexes` (max. 10). Nu ridică excepții |

`parse_aircraft` păstrează și `alt_geom` (altitudinea GNSS, pentru indiciul de falsificare), `sil`, `version`,
`gps_ok_before`/`gps_ok_lat`/`gps_ok_lon` (din `gpsOkBefore`/`gpsOkLat`/`gpsOkLon`) și `jam` (vezi „Cum numărăm”).
`degraded = None` (fără integritate) pentru: avion fără `nic` și fără `nac_p`, poziție MLAT sau TIS-B (`type`
care nu e `adsb_*`/`adsr_*`: valorile nu vin de la avion), poziție mai veche de 60 s, avion fără poziție.

## Pragurile și de unde vin

**Per avion (DO-260B / RTCA, ADS-B versiunea 2):**

| Câmp | Ce e | Valori |
| --- | --- | --- |
| NIC | *Navigation Integrity Category*: raza de izolare Rc a poziției | 11: < 7,5 m · 10: < 25 m · 9: < 75 m · **8: < 0,1 NM (185 m)** · **7: < 0,2 NM (370 m)** · 6: < 0,6 NM · … · 0: necunoscută |
| NACp | *Navigation Accuracy Category for position*: eroarea estimată EPU (95 %) | 11: < 3 m · 10: < 10 m · 9: < 30 m · **8: < 92,6 m (0,05 NM)** · 7: < 0,1 NM · … · 0: necunoscută |

Un avion de linie cu GNSS sănătos raportează de obicei NIC 8 și NACp 9–11 (așa arată și datele reale de mai jos).
Sub bruiaj, receptorul pierde GNSS și avionul trece pe inerțial: NIC și NACp cad, de regulă la 0.
**Degradat = NIC < 7 sau NACp < 8**, adică integritatea sau precizia sub ce dă un GNSS normal (aceleași minime ca
în regula FAA 14 CFR 91.227 pentru ADS-B Out: NACp ≥ 8, NIC ≥ 7).

**Pe zonă:** ponderea corectată ca la GPSJam, `(n_degradate − 1) / n_cu_integritate`. Scăderea unui avion
oprește un singur avion cu avionică ciudată să ridice toată zona (unele avioane raportează permanent NIC 0).

| Status | Când (constantele din `adsb.py`) |
| --- | --- |
| `unknown` | mai puțin de 5 avioane cu integritate raportată (`MIN_WITH_INTEGRITY`), sau adsb.lol nu răspunde (rețea, 429). **Niciodată `ok` fără date**. `details.unknown_cause`: `few_aircraft` sau `fetch_error` (niciuna nu e indiciu de bruiaj) |
| `ok` | niciun avion degradat, mai puțin de 3 degradate numărate, sau ponderea corectată ≤ 10 % |
| `warning` | cel puțin 3 avioane degradate numărate (`MIN_WARN_DEGRADED`) **și** ponderea corectată > 10 % (`WARN_SHARE`); sau condiția de alertă la prima citire (vezi „Persistență”); sau cel puțin 3 avioane „mereu degradate” (nu spunem `ok`) |
| `alert` | ponderea corectată > 20 % (`ALERT_SHARE`) **și** cel puțin 10 avioane cu integritate **și** cel puțin 3 degradate, **la 2 citiri la rând** (`ALERT_PERSIST_READINGS`), la cel mult 15 min una de alta |

**Persistență.** `summarize()` spune dacă citirea îndeplinește condiția de alertă (`alert_candidate`); `monitor.py`
scrie `alert` doar dacă și citirea anterioară a locului (din `--out`, aceeași rază, cel mult 15 min înainte) a
îndeplinit-o (`details.alert_candidate`; la liniile vechi, fără câmp, statusul `alert`). Prima citire rămâne
`warning`, cu motivul „alerta cere 2 la rând”. Probele `--sample` sunt o citire izolată, construită ca episod
deja confirmat, și sar peste persistență (demo, `drill/run_drill.sh`). Pagina Watch apelează `summarize()` direct,
fără istoric: acolo `alert` e condiția de alertă a citirii de acum.

**Raza (implicit 80 NM = 148 km, `DEFAULT_RADIUS_NM`).** Verdictul locului trebuie să spună ceva despre port, nu
despre toată Marea Neagră de vest. La 150 NM intrau avioane degradate la 200–275 km (Bulgaria, Muntenia), iar
LIMITELE spun chiar ele că un avion degradat la 200 km nu înseamnă bruiaj în port. 80 NM e cea mai mare rază din
intervalul 60–80 NM care păstrează destule avioane pentru o pondere (sub 70 NM, ziua de 28.11 e mai ales `unknown`)
și cuprinde hexagoanele GPSJam cele mai rele (65–150 km SE de Constanța). Pentru o hartă regională, rulează
separat cu `--radius-nm 150` și alt `--out`: istoricul se citește doar de la aceeași rază (±25 %).

**De ce s-au ridicat pragurile.** Pragurile GPSJam (2 % galben, 10 % roșu) sunt pentru un hexagon pe o zi întreagă,
cu sute de avioane-raport. Pe o singură citire, în cercul locului, 2 avioane din 33 dădeau `warning`, iar 5 din 26
`alert`. Simularea pe istoricul real din `data/events/adsb.jsonl` (28.11.2026, 08:53–15:47 UTC, 177 de citiri cu
instantaneu, reclasificate cu pragurile noi din pozițiile salvate):

| Reguli | ok | unknown | warning | alert |
| --- | --- | --- | --- | --- |
| vechi, 150 NM (ce s-a scris în fișier) | 48 | 0 | 91 | 38 |
| noi, 150 NM | 139 | 0 | 37 | 1 |
| **noi, 80 NM (implicit)** | **75** | **78** | **22** | **2** |

Episodul de la 12:08–12:24 UTC (3–5 avioane degradate din 10–15 în 80 NM) rămâne prins: `warning`, apoi `alert` la
12:15 și la 12:21 UTC, de fiecare dată la a doua citire la rând. Vârful izolat de la 15:20 UTC (11 din 12, o singură citire, la citirile
vecine 0–3 degradate) rămâne `warning`. Restul zilei e `ok` sau `unknown` (puține avioane în 80 NM).

**Kp (vremea spațială):** Kp ≥ 5 este furtună geomagnetică G1 pe scara NOAA (G2 = 6 … G5 = 9). Kp mare
**nu** anulează și nu scade starea. La `warning`/`alert` cu Kp ≥ 5, motivul primește „cauză posibil naturală”,
iar `details.possible_natural_cause` e `true`. Kp singur nu ridică starea. La 44° N, o furtună G1 rar degradează
GNSS-ul avioanelor; contează mai ales furtunile mari (scintilație ionosferică). Dacă NOAA nu răspunde, `kp` e
`null` și evenimentul merge mai departe (`details.kp_error`).

Pragurile de zonă pornesc de la GPSJam și sunt ridicate după o singură zi de istoric real (tabelul de mai sus): nu sunt calibrate statistic. Sunt constante, ușor de schimbat.

## Cum numărăm avioanele degradate

NIC 0 / NACp 0 nu înseamnă neapărat bruiaj: unele avioane raportează mereu 0 (avionică veche, sursă GPS
necalificată). Fiecare avion degradat primește `jam` (în `parse_aircraft`, rafinat de `mark_history`):

| `jam` | Când | Se numără? |
| --- | --- | --- |
| `gps_lost` | răspunsul adsb.lol are `gpsOkBefore` (+ `gpsOkLat`/`gpsOkLon`): readsb a văzut GPS bun, apoi l-a pierdut. **Semnalul cel mai bun de bruiaj** | da |
| `was_good` | același avion (`hex`) avea NIC/NACp bune într-o citire anterioară din ultimele 6 h (instantaneele din `details.characterization.snapshot`) | da, chiar cu SIL 0 |
| `degraded` | degradat acum, fără alt indiciu | da |
| `avionics` | **SIL 0** (sursă GNSS fără integritate declarată) sau **ADS-B v0/v1** (alt înțeles pentru NIC/NACp) | **nu** |
| `always` | degradat la toate citirile anterioare: cel puțin 3, pe cel puțin 45 min și 300 km de traseu, niciodată bun, **și** în citirea de acum are avioane curate la cel mult 50 km (`ALWAYS_CLEAN_NEAR_KM`). Fără vecini curați e probabil un avion care traversează o zonă bruiată persistentă: rămâne `degraded`. Cu 3 sau mai multe `always`, zona nu e `ok`, ci cel puțin `warning` | **nu** |

Avioanele nenumărate ies și din numărător, și din numitor (`n_excluded`, `excluded_positions`); motivul spune câte
au fost excluse. Pe 28.11.2026 la 10:20 UTC, din 144 de avioane în 250 NM: THY5MT avea `gpsOkBefore` (GPS bun până
la 10:05 UTC, la 41,72° N 28,32° E), THA936 avea NIC/NACp 0 cu SIL 0 (exclus), KAYI0002 era ADS-B v0 (exclus),
PGT76HP avea NIC/NACp 0 cu SIL 3 (numărat, `degraded`). `gpsOkBefore` apare rar (1 din 144 atunci): când lipsește,
contează istoricul. „Mereu degradat” cere istoric: la prima rulare `--once`, avionul rămâne `degraded`.
Proba `jammed` are 4 avioane cu `gpsOkBefore`; proba `normal` are un avion cu NIC 0 și SIL 0, exclus.

## Caracterizarea: unde, cât durează, cât de grav

`monitor.py` pune în `details.characterization` ieșirea lui `adsb.characterize()`, la fiecare citire cu date
(nu la `unknown` fără răspuns adsb.lol). Ce **nu** spune, explicit: **tipul de bruiaj (spot/sweep/barrage) cere un
senzor la sol.** Din ADS-B vedem efectul asupra receptoarelor GNSS din avioane, nu semnalul radio. Zona **nu**
localizează emițătorul (`type_known: false`, `type_note`).

| Parte | Ce calculează | Euristica |
| --- | --- | --- |
| `zone` | centrul ponderat al avioanelor degradate (poziție pierdută = 1, ușor degradat = 0,5), raza care le cuprinde (min. 5 km), aria, distanța și direcția față de loc, câte avioane curate sunt în cerc, cel mai apropiat avion curat din afară | doar de la 2 avioane degradate. `compact: false` când în cerc sunt mai multe curate decât degradate: avioane degradate răzlețe, nu o zonă. Arată **unde se termină efectul**, ca indiciu brut |
| `intensity` | ponderea, `n_lost` (NACp 0 și NIC 0: poziție pierdută), `n_mild` (ușor degradat), `n_integrity_only` (NIC mic, NACp bun: de obicei avionica), NIC/NACp minime și mediane, benzile de altitudine (< 10k, 10–25k, ≥ 25k ft) | `trend` (`low_more`, `high_more`, `flat`) doar cu cel puțin 2 benzi de câte ≥ 2 avioane; diferență ≥ 25 puncte procentuale |
| `duration` | `pattern`: `new`, `continuous`, `continuous_gaps`, `intermittent`, `ended`, `stale`, `none`, `no_history`; `since`, `run_since`, numărul de citiri, minutele, pauzele | din citirile locului din ultimele 6 h (`monitor.py` le citește din `--out`, adică `data/events/adsb.jsonl`). O perioadă se încheie doar la un `ok` văzut: o pauză fără citiri (> 20 min) nu e „oprit”, e `continuous_gaps`. `since_is_window_start`: „cel puțin din” |
| `spoofing`, `hint` | salturi de poziție față de citirea anterioară (≤ 15 min; > 20 km și > 1 300 km/h) și altitudine GNSS diferită de cea barometrică cu peste 3 000 ft, **la avioane cu NIC ≥ 7** | `hint`: `jamming` (NIC/NACp prăbușite la majoritatea avioanelor degradate, ≥ 2), `possible_spoofing` (indicii cu NIC bun), `mixed`, `inconclusive`, `none`. Fără citire anterioară apropiată, salturile nu sunt verificate și textul o spune |
| `natural` | Kp, `storm`, `possible_natural_cause` | ca până acum: cauză posibil naturală, starea nu scade |
| `snapshot` | `[[hex, lat, lon, nic], …]` ale avioanelor cu integritate | doar pentru salturile de la citirea următoare (~1–4 KB pe linie); dashboard-ul nu-l trimite în pagină |

Toate pragurile sunt constante în `adsb.py` (`RUN_MAX_GAP_MIN`, `JUMP_SPEED_KMH`, `GEOM_BARO_MAX_FT`…), alese
din bun-simț și din 4 citiri reale, **necalibrate**. Indiciul jamming/spoofing e o euristică, nu o dovadă: un
spoofing bine făcut, care mută lent poziția, nu sare și păstrează NIC bun, nu se vede. `alt_geom` nu e trimis de
toate avioanele. La `--once` fără citiri anterioare în fișier, durata e `new` sau `no_history`.

Cu date reale, pe 28.11.2026 la 10:11 UTC (`--once`, 150 NM): `warning`, 2 din 39 de avioane cu NIC/NACp 0, la
~350 km unul de altul, cu 28 de avioane curate între ele: `zone.compact: false` (răzlețe), durata `intermittent`
(4 citiri degradate în fișier, despărțite de o pauză; regula de pauză de mai sus a fost scrisă după asta), `hint:
jamming` (semnătura NIC/NACp 0, nu o zonă). Proba `jammed`: zonă compactă de ~65 km la 129 km NE de terminal,
8/26 cu poziția pierdută, `jamming`.

```bash
.venv/bin/python monitor.py --site constanta-terminal --sample jammed --out /tmp/x.jsonl
# ... alert: GNSS degradat la 8 din 26 avioane (31%) ...
#   caracterizare: zona ~65 km la 129 km NE · din 10:07 · 8/26 cu GNSS pierdut · compatibil cu bruiajul (tipul de bruiaj nu se vede din ADS-B)
```

## Evenimentul

```json
{"time":"2026-11-28T08:53:24Z","source":"adsb","site":"constanta-terminal","status":"warning",
 "reason":"GNSS degradat la 2 din 24 avioane (8%): de urmărit","lat":44.155,"lon":28.64,
 "details":{"n_aircraft":24,"n_with_integrity":24,"n_degraded":2,"share_degraded":0.083,"radius_nm":150,
            "kp":2.67,"kp_time":"2026-11-28T03:00:00Z","storm":false,"possible_natural_cause":false,
            "degraded_positions":[{"lat":43.78,"lon":26.22,"nic":6,"nac_p":6,"flight":"ETD75F"}, …],
            "thresholds":{…},"data_source":"adsb.lol /v2/point","attribution":[…],
            "reason_en":"GNSS degraded on 2 of 24 aircraft (8%): watch"}}
```

| Câmp `details` | Ce conține |
| --- | --- |
| `n_aircraft`, `n_with_integrity`, `n_degraded`, `share_degraded` | avioane în rază, câte au integritate validă, câte sunt degradate, ponderea brută |
| `radius_nm` | raza cererii (mile marine) |
| `kp`, `kp_time`, `storm`, `possible_natural_cause`, `note`, `kp_error` | Kp-ul planetar NOAA (ultimul interval de 3 ore, `kp_time` = începutul lui) |
| `degraded_positions` | `[{lat, lon, nic, nac_p, flight, kind}]` pentru avioanele degradate numărate (pentru hartă) |
| `n_excluded`, `excluded_positions` | avioanele degradate nenumărate (SIL 0, ADS-B v0/v1, mereu degradate), cu `kind` |
| `thresholds` | pragurile folosite |
| `data_source`, `attribution` | `adsb.lol /v2/point` sau `sample:<nume>`; textele de atribuire |
| `retry_after_s` | doar la 429: câte secunde cere adsb.lol |
| `gpsjam` | doar cu `--gpsjam`: rezumatul GPSJam al zilei precedente pentru raza respectivă (o dată pe zi) |
| `characterization` | zona, intensitatea, durata, indiciul bruiaj/falsificare, Kp (secțiunea „Caracterizarea”) |
| `simulated` | `true` doar pe datele de probă |
| `reason_en` | motivul în engleză |

`lat`/`lon` ale evenimentului sunt ale locului (copie din `dashboard/verdict.py`, `SITE_INFO`), nu ale avioanelor.
Probe: `contracts/samples/adsb.jsonl` (ok, alert, unknown; simulate).

## Surse, termeni și atribuire (citite pe 28.11.2026)

**adsb.lol** – `GET https://api.adsb.lol/v2/point/{lat}/{lon}/{radius_nm}`
- Date sub **Open Database License (ODbL) 1.0** ([docs](https://www.adsb.lol/docs/open-data/api/)). ODbL cere
  atribuire și share-alike pentru baze de date derivate. Pagina nu dă un text de atribuire; folosim
  **„ADS-B data: adsb.lol, ODbL 1.0”** (e și în `details.attribution`). Codul API-ului e BSD-3-Clause.
- Limite: **500 de cereri pe zi pe IP fără cheie** (antetul `x-ratelimit-limit: 500;w=86400` confirmă).
  Peste: 429 cu `Retry-After`; fereastra se resetează la 00:00 UTC. Cheie (`x-api-key`) gratuită la cerere:
  1.000/zi; feeder: 7.200/zi. README-ul spune că în viitor cheia va fi obligatorie (fără dată).
  De aceea `--interval` are minimum 180 s (480 cereri/zi). **Pagina Watch folosește același IP și aceeași cotă.**
- API-ul e compatibil cu ADSBExchange. Raza maximă nu e documentată; o limităm la 250 NM.
- Uz comercial: nespecificat (ODbL îl permite cu atribuire și share-alike).

**NOAA SWPC** – `https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json`
- Date ale guvernului SUA, **domeniu public** ([disclaimer NWS](https://www.weather.gov/disclaimer), la care trimite
  SWPC; pagina proprie SWPC dădea 404). Fără atribuire obligatorie; nu ai voie să sugerezi aprobarea NOAA.
  Credităm totuși: **„Kp index: NOAA Space Weather Prediction Center”**.
- Fără limită numerică; cer „doar datele necesare” și reîncercări la cel puțin 1 minut. Kp se schimbă la 3 ore.
- Scara G: [NOAA Space Weather Scales](https://www.swpc.noaa.gov/noaa-scales-explanation) (G1 = Kp 5).

**GPSJam** (opțional, `--gpsjam`) – `https://gpsjam.org/data/<AAAA-LL-ZZ>-h3_4.csv`, CSV gzip
`hex,count_good_aircraft,count_bad_aircraft` pe hexagoane H3 de rezoluție 4, pe 24 de ore; ziua apare după
miezul nopții UTC (ziua curentă dă 404). Culorile și formula sunt din [FAQ](https://gpsjam.org/faq).
Licența datelor **nu e declarată**; le folosim doar ca context, cu atribuire **„GPSJam.org (John Wiseman)”**.
GPSJam agregă date de la ADS-B Exchange și airplanes.live (noi nu apelăm airplanes.live).

## Limite

- **Avioanele zboară doar pe rute.** Vedem interferența acolo unde sunt avioane, la altitudine de croazieră,
  nu la sol. **ADS-B nu acoperă zona de la sol a portului**: un bruiaj mic, local, la sol, poate să nu atingă
  avioanele de la 10 km. Invers, un avion degradat la 200 km nu înseamnă bruiaj în port.
- **Noaptea și dimineața devreme sunt mai puține avioane**, deci mai des `unknown`.
- **Acoperirea depinde de receptoarele voluntarilor adsb.lol.** Pe 28.11, toate avioanele din cerc erau la
  vest și sud de Constanța (Muntenia, Bulgaria); deasupra mării, la est, aproape nimic. Bruiajul de pe mare se vede
  doar pe marginea lui.
- **Raza**: implicit 80 NM (148 km); la 150 NM (278 km) cercul amestecă zone bruiate și curate departe de port. Pozițiile avioanelor degradate
  (`degraded_positions`) spun mai mult decât procentul.
- **Integritatea scăzută nu e mereu bruiaj:** avionică veche (ADS-B v0/v1 are alte semnificații), avioane care
  raportează permanent NIC 0, pierderea GNSS din alte motive. Cu un singur avion nu ridicăm zona.
- **Spoofing-ul bine făcut nu se vede**: un receptor păcălit poate raporta NIC/NACp bune. Prindem mai ales
  bruiajul și spoofing-ul grosolan.
- **Kp e global, la 3 ore**; nu spune nimic despre ionosfera locală.
- **Tipul de bruiaj (spot/sweep/barrage) nu se poate afla din ADS-B**: cere un senzor radio la sol. Zona din
  caracterizare e unde sunt avioanele afectate, deci unde se termină efectul, nu poziția emițătorului.
- Datele sunt neautentificate: un emițător ADS-B fals poate injecta avioane (cunoscut pentru ADS-B).

## Rezultat pe date reale (28.11.2026, 08:53 UTC)

`monitor.py --site constanta-terminal --once --gpsjam`, raza 150 NM:

- **`warning`**: 24 de avioane, toate cu integritate, **2 degradate (8 %)**: ETD75F la 43,78° N 26,22° E
  (NIC 6, NACp 6) și un avion fără indicativ la 43,20° N 27,89° E (NIC 0, NACp 0). Kp 2,67 (fără furtună).
- La o citire de verificare, cu 5 minute înainte (20 de avioane), erau 3 degradate: ETD75F (6/6) și două avioane cu
  NIC 0, dar NACp 8 (GIA088, QTR1R): integritate necunoscută, precizie bună. Asta e semnătura avionicii care
  nu transmite raza de izolare, nu neapărat bruiaj; regula de mai sus le numără ca degradate.
- **GPSJam, 27.11.2026, raza 278 km:** 107 hexagoane, **22 roșii, 37 galbene**; 904 din 12.014 avioane-raport
  degradate. Cele mai rele hexagoane sunt pe mare, la 65–150 km sud-est de Constanța (43,1–43,7° N,
  29,1–29,7° E, 31–35 %). Asta confirmă interferența reală de deasupra Mării Negre.
