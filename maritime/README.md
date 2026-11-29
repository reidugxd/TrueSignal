# maritime: nave fără AIS în rada Constanța (Sentinel-1 + AIS, prin Global Fishing Watch)

Modul extra. Întrebarea la care răspunde: **la ultima trecere a radarului Sentinel-1 peste port și radă,
au fost nave care nu transmiteau AIS?** Global Fishing Watch (GFW) detectează navele pe imaginile radar
Sentinel-1 (Copernicus) și le potrivește cu pozițiile AIS. O navă văzută de radar, dar fără AIS,
e o „navă întunecată” (*dark vessel*). Metoda e descrisă în Paolo et al., *Nature*, 2024.

Fiecare trecere Sentinel-1 devine un eveniment `maritime` în `data/events/maritime.jsonl`, cu
`site: constanta-terminal` și `details.method: "gfw"`.

## Pornire

```bash
cd maritime
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python --require-hashes -r requirements.txt

.venv/bin/python gfw.py --days 14                  # date reale: cere GFW_API_TOKEN în mediu sau în .env din rădăcină
.venv/bin/python gfw.py --sample normal --replace  # răspuns simulat: toate navele au AIS -> ok
.venv/bin/python gfw.py --sample dark --replace    # răspuns simulat: 2 nave fără AIS -> warning
.venv/bin/python -m unittest -v test_maritime      # teste (fără rețea)
.venv/bin/python scenes.py --start 2026-11-01 --end 2026-11-23   # trecerile S1 din catalogul CDSE (fără cont)
```

- `--out FIȘIER` scrie în alt loc (implicit `data/events/maritime.jsonl`). Fără `--replace`, adaugă.
  O trecere deja scrisă nu se scrie a doua oară.
- Tokenul se face pe <https://globalfishingwatch.org/our-apis/tokens> și se pune în `.env` ca
  `GFW_API_TOKEN=...`. Nu se afișează, nu intră în evenimente și nu apare în mesajele de eroare.
- `sample/normal.json` și `sample/dark.json` sunt **simulate** (`"_truesignal": {"simulated": true}`), iar
  evenimentele lor au `details.simulated: true`. Le regenerează `sample/make_samples.py`. Navele sunt
  inventate (`SIM ...`, MMSI `0000000xx`).

## Cum funcționează

1. **Zona** (`AREA_RING` în `gfw.py`): un dreptunghi între 28,63° și 29,00° E și între 44,00° și 44,22° N,
   cam 30 × 24 km. La vest atinge țărmul, de la Mamaia până la Eforie, deci cuprinde portul Constanța
   (Nord și Sud-Agigea, cu digurile). La est merge cam 25 km în larg, ca să prindă rada, unde navele stau
   la ancoră până primesc dană. Coordonatele zonelor de ancoraj **nu sunt verificate** pe harta nautică.
   GFW nu clasifică obiectele aflate la mai puțin de 1 km de țărm, deci ce se vede e mai ales rada.
2. **Două cereri** `POST https://gateway.api.globalfishingwatch.org/v3/4wings/report` pe același poligon
   și interval: una cu `filters[0]=matched='true'` (nave potrivite cu AIS), alta cu `matched='false'`
   (nave fără AIS). Parametrii: `datasets[0]=public-global-sar-presence:latest`, `format=JSON`,
   `temporal-resolution=HOURLY`, `spatial-resolution=HIGH` (celule de 0,01°, cam 1 km),
   `group-by=FLAG`, `date-range=AAAA-LL-ZZ,AAAA-LL-ZZ`. Corpul cererii e `{"geojson": {...}}`.
   Pe 27.11.2026, `group-by=VESSEL_ID` și `MMSI` dădeau 404 pe SAR („temporarily unavailable because of
   infrastructure constraints”), deci nu avem identitatea navelor, doar pavilionul și numărul lor pe celulă.
   Cererile pleacă una după alta, pentru că GFW permite un singur raport odată (altfel dă 429).
3. **Treceri:** rândurile se grupează pe oră. Orele vecine (la cel mult o oră distanță) se unesc într-o
   singură trecere. Ce treceri există se vede în catalogul CDSE, cu `scenes.py` (mai jos, „Scena de referință”).

## Statusuri

| Status | Când | Ce înseamnă |
| --- | --- | --- |
| `ok` | la trecere au fost detectate nave și toate au AIS, sau navele fără AIS sunt sub prag (`details.below_warning_threshold`, motivul o spune) | ce vede radarul se potrivește cu ce declară AIS-ul, în limita zgomotului obișnuit al unei rade |
| `warning` | cel puțin **2** nave detectate fără AIS (`MIN_DARK_WARN`) **și** cel puțin **10 %** din detecții (`MIN_DARK_SHARE`) | de verificat. **Nu e automat un atac:** AIS oprit legal sau din greșeală, navă militară sau de stat, navă mică, potrivire ratată de GFW, ori o geamandură sau o platformă detectată greșit |
| `unknown` | lipsește tokenul, cererea a eșuat (rețea, 401, 403, 422, 429), răspunsul nu se poate citi sau nu e nicio detecție în interval | nu știm. Zero detecții nu înseamnă „radă goală”: poate Sentinel-1 nu a trecut sau datele nu au apărut încă |

Nu dăm niciodată `ok` fără date. Modulul nu dă `alert`: o singură sursă cu întârziere de zile nu poate
susține o alertă.

**Pragul (de ce nu „o navă fără AIS = warning”).** Într-o radă sunt mereu câteva detecții SAR fără AIS potrivit:
nave de stat, remorchere, nave mici, potriviri ratate de GFW. Pe trecerile reale din tabelul de mai jos, 4 din 6
aveau câte o navă fără AIS din 24–31, deci portul ar fi fost galben aproape mereu (și 7 zile după fiecare trecere).
Cu pragul, doar trecerea din 24.11 (3 din 27, 11 %) rămâne `warning`. Diferență față de `contracts/README.md` („o navă fără AIS
dă `warning`, nu `alert`”): plafonul (niciodată `alert`) rămâne; o singură navă fără AIS dă acum `ok` cu nota.

**Erori tranzitorii.** Un `unknown` fără trecere (rețea, 429/5xx, fără token, nicio detecție în interval) nu se mai
scrie dacă fișierul are deja o trecere mai nouă de 7 zile (`KEEP_PASS_DAYS`): se afișează doar pe stderr. Altfel
`unknown` cu `time=now` ar fi devenit ultimul eveniment și ar fi ascuns trecerile bune. O trecere republicată de GFW
cu alte numere (`with_ais`, `without_ais`) se scrie din nou. Eșecul cererii `last-report` (după HTTP 524) dă
`unknown` cu motivul, nu un traceback.

### Câmpurile din `details`

| Câmp | Ce conține |
| --- | --- |
| `method` | `"gfw"` |
| `detections`, `with_ais`, `without_ais` | numărul de detecții la trecere, câte au AIS și câte nu (sume pe celule) |
| `pass_time`, `pass_time_resolution` | ora trecerii, rotunjită la oră (`hour`), sau doar ziua (`day`) dacă API-ul dă rânduri zilnice. Ora e și `time` la eveniment |
| `without_ais_positions` | `[{lat, lon, detections}]`: centrul celulei de 0,01° pentru fiecare navă fără AIS |
| `with_ais_cells` | primele 50 de celule cu nave cu AIS: `lat`, `lon`, `detections`, `flag`, `vessels` (`vesselIDs` din API) |
| `dataset`, `group_by`, `area`, `area_polygon`, `interval`, `data_source`, `fetched_at`, `attribution` | proveniența |
| `simulated` | `true` doar pentru datele de probă |
| `reason_en` | același motiv ca `reason`, în engleză, construit din aceleași valori (pentru dashboard-ul în engleză); `reason` rămâne în română |

`lat` și `lon` ale evenimentului sunt centrul zonei (44,11° N, 28,815° E), nu poziția unei nave.

## Limite

- **Doar navele mari, mai ales cele industriale.** Radarul are rezoluție de cam 20 m. GFW ratează majoritatea
  navelor sub 15 m, iar bărcile mici, de lemn sau fibră de sticlă, aproape nu se văd.
- **Nu e timp real.** Documentația spune că datele GFW apar cu o întârziere de circa 5 zile. Pe 27.11.2026,
  datasetul (`v5.0`) avea `endDate` 25.11, iar ultima trecere cu date era cea din 24.11, 15 UTC. Evenimentul spune ce era în radă
  acum câteva zile. E bun pentru tipare și pentru verificări după un incident, nu pentru alarma de acum.
- **Sentinel-1 nu trece în fiecare zi și nu acoperă mereu toată zona.** În catalogul CDSE, între 1 și 22
  noiembrie 2026, 13 treceri (S1C și S1D) ating zona, dar numai trecerea descendentă de la ≈ 04:12 UTC o
  acoperă întreagă, o dată la 6 zile (5, 11 și 17 noiembrie). Celelalte prind doar o parte din zonă, deci
  numără doar o parte din nave. Între treceri nu știm nimic.
- **Spoofing-ul AIS nu e detectat direct.** O poziție AIS falsă fără navă reală nu apare ca navă fără AIS.
  Apare, eventual, ca navă AIS pe care radarul nu o vede, iar modulul nu caută încă acest caz. O navă care
  își mută poziția AIS în altă parte, dar stă în radă, apare ca navă fără AIS.
- **Lângă țărm:** GFW nu clasifică obiectele la mai puțin de 1 km de țărm, deci bazinele portului sunt
  slab acoperite.
- **Celule de 1 km:** pozițiile sunt centre de celule, nu poziția exactă a navei.
- **Ora e rotunjită la oră.** API-ul nu dă identificatorul scenei Sentinel-1.
- **Licența GFW e necomercială** (CC BY-NC 4.0). Pentru un serviciu plătit, vândut operatorilor din port,
  e nevoie de un acord separat cu GFW sau de o detecție proprie pe imaginile Sentinel-1.
- **Netestat pe date reale:** forma exactă a răspunsului, valorile permise pentru `group-by` pe datasetul SAR
  și forma corpului `geojson` (obiect sau text) nu sunt confirmate pe un apel live. Codul acceptă ambele forme
  ale răspunsului și reîncearcă `geojson` ca text dacă primește 422. Vezi „Ce e confirmat din documentație”.

## Doar pentru demonstrație

GFW e CC BY-NC 4.0: în prototipul de hackathon îl folosim necomercial, cu atribuire. În produsul comercial, modulul e înlocuit de detecția proprie de nave pe Sentinel-1 din Copernicus Data Space, sau se folosește cu un acord comercial cu GFW (vezi `docs/licensing.md`).

## Atribuire (cerută de GFW)

Oriunde apar datele (dashboard, pitch, grafice): **„Powered by Global Fishing Watch.”**, cu link la
<https://globalfishingwatch.org>. Textul e și în `details.attribution`.

Varianta lungă, pentru documente: „Global Fishing Watch. 2026, updated daily. public-global-sar-presence
(v5.0), [interval]. Data set accessed AAAA-LL-ZZ at https://globalfishingwatch.org/our-apis/.”

Metoda: Paolo, F. S., Kroodsma, D., Raynor, J. et al. *Satellite mapping reveals extensive industrial activity
at sea.* Nature 625, 85–91 (2024). <https://doi.org/10.1038/s41586-023-06825-8>. Citarea nu e în paginile
API-ului pe care le-am citit. E din articol.

Condiții: [License and rate limits](https://globalfishingwatch.org/our-apis/documentation/docs/license-rate-limits).

## Rezultate pe date reale (27 noiembrie 2026)

`gfw.py --days 14` (interval 13–27.11.2026) a scris 6 evenimente, câte unul pe trecere:

| Trecere (UTC) | Status | Detecții | Cu AIS | Fără AIS | Poziții fără AIS |
| --- | --- | --- | --- | --- | --- |
| 13.11, ora 15 | `ok` | 1 | 1 | 0 | |
| 17.11, ora 04 | `warning` | 24 | 23 | 1 | 44,09° N, 28,72° E |
| 18.11, ora 15 | `warning` | 24 | 23 | 1 | 44,10° N, 28,72° E |
| 19.11, ora 15 | `ok` | 2 | 2 | 0 | |
| 23.11, ora 04 | `warning` | 31 | 30 | 1 | 44,15° N, 28,77° E |
| 24.11, ora 15 | `warning` | 27 | 24 | 3 | 44,05° N, 28,80°; 44,05° N, 28,86°; 44,14° N, 28,77° E |

- Trecerile corespund cu cele din catalogul CDSE (`scenes.py`). Cele care acoperă doar o parte din zonă
  dau puține detecții (13.11 și 19.11). Pe 18.11, la 04 UTC, scena atinge doar un colț al zonei, iar GFW nu
  dă nimic.
- Pe 17.11 și pe 18.11 apare câte o detecție fără AIS în aceeași celulă, sau în celula vecină (44,09–44,10° N,
  28,72° E), la cam 5 km de țărm, în dreptul Agigea. Poate fi aceeași navă fără AIS, stând la ancoră, sau un obiect fix
  pe care GFW nu l-a filtrat. Nu am verificat.
- Statusurile din tabel sunt cele scrise atunci, fără prag. Cu pragul actual, 17.11, 18.11 și 23.11 devin `ok`
  (1 navă fără AIS), iar 24.11 rămâne `warning` (3 din 27).

## Scena de referință

Aleasă pe 27 noiembrie 2026 din catalogul CDSE (`scenes.py`, OData, fără cont). E singura trecere recentă care
acoperă toată zona (5/5) și e în intervalul acoperit de GFW:

| | |
| --- | --- |
| Produs | `S1D_IW_GRDH_1SDV_20261117T041257_20261117T041322_005502_00A84B_01C3.SAFE` |
| Varianta COG (GeoTIFF, mai ușor de încărcat) | `S1D_IW_GRDH_1SDV_20261117T041257_20261117T041322_005502_00A84B_BE28_COG.SAFE` |
| ID în CDSE | `f216eb37-c10b-463a-882a-2759206090b9` |
| Trecerea | 17 noiembrie 2026, 04:12:57–04:13:22 UTC, Sentinel-1D, descendentă, orbita absolută 5502 |
| Mărime | ≈ 1,8 GB (nu se descarcă pentru GFW) |
| GFW pe această scenă (date reale, cerute pe 27.11.2026) | **24 de detecții: 23 cu AIS, 1 fără AIS** (celula 44,09° N, 28,72° E). Evenimentul: `pass_time` `2026-11-17T04:00:00Z`, `status` `warning` |

Rezervă, aceeași orbită: `S1C_IW_GRDH_1SDV_20261111T041244_20261111T041309_010284_014898_ABC9.SAFE`
(11 noiembrie, 04:12:44 UTC). Comanda pentru numerele GFW:

```bash
.venv/bin/python gfw.py --days 14
```

Linia cu `"pass_time": "2026-11-17T04:00:00Z"` dă `detections`, `with_ais` și `without_ais`.

## FlyPix

FlyPix a fost evaluat și amânat pentru după hackathon (fără model de nave în contul hackathonului). Sursa
`maritime` are doar `details.method = "gfw"`.

## Ce e confirmat din documentația GFW v3

Citit pe 27 noiembrie 2026: [4Wings](https://globalfishingwatch.org/our-apis/documentation/docs/v3/4wings),
[report](https://globalfishingwatch.org/our-apis/documentation/docs/v3/4wings/report),
[autentificare](https://globalfishingwatch.org/our-apis/documentation/docs/authentication),
[licență și limite](https://globalfishingwatch.org/our-apis/documentation/docs/license-rate-limits).

**Confirmat în documentație:**
- autentificarea cu `Authorization: Bearer <token>`. Tokenul nu expiră. Un utilizator are cel mult 5 tokenuri;
- poligonul propriu se trimite doar cu `POST /v3/4wings/report`, în corp, ca `geojson`;
- datasetul `public-global-sar-presence:latest` acoperă perioada din 2017 până acum circa 5 zile, cu
  actualizare „după treceri”, în unități de „detecții”;
- filtrul `matched='true'`/`'false'` și filtrele `flag`, `vessel_id`, `geartype`, `neural_vessel_type`,
  `shiptype`. Nu există filtru de lungime pentru SAR;
- `temporal-resolution`: `HOURLY`, `DAILY`, `MONTHLY`, `YEARLY`, `ENTIRE`. `spatial-resolution`: `LOW`
  (0,1°) sau `HIGH` (0,01°). `format`: `JSON`, `CSV`, `TIF`;
- răspunsul are `entries`, `limit`, `metadata`, `nextOffset`, `offset`, `total`. Rândurile au `date`,
  `detections`, `lat`, `lon` (centrul celulei) și câmpuri de identitate (`vesselId`, `mmsi`, `shipName`,
  `flag`...). Valorile sunt sume pe celulă;
- un singur raport odată (altfel 429). Peste 100 de secunde, 524, iar rezultatul se ia cu `last-report`.
  Limitele: 50.000 de cereri pe zi și 1.500.000 pe lună;
- licență necomercială CC BY-NC 4.0 și atribuirea „Powered by Global Fishing Watch.”.

**Verificat pe API-ul real (27.11.2026):**
- tokenul nou are acces la datasetul SAR. `public-global-sar-presence:latest` e alias pentru
  `public-global-sar-presence:v5.0`, cu `startDate` 2017-01-01 și `endDate` 2026-11-25;
- rândurile vin sub cheia `"public-global-sar-presence:v5.0"` din `entries`. Fără date, valoarea poate fi `null`;
- `geojson` ca obiect JSON e acceptat. Răspunsul `format=JSON` vine direct, nu arhivat;
- la `HOURLY`, câmpul `date` are forma `"2026-11-17 04:00"`. La `DAILY` are forma `"2026-11-17"`. `HIGH` dă celule
  de 0,01°;
- `group-by=FLAG` merge. `VESSEL_ID` și `MMSI` dau **404** („temporarily unavailable because of infrastructure
  constraints and an upstream data dependency issue”). Rândurile au `date`, `detections`, `flag`, `lat`, `lon`,
  `vesselIDs`. La cele fără AIS, `flag` e gol;
- filtrul `matched='false'` merge. Rândurile nu au câmpul `matched`;
- antetele `x-ratelimit-*` sunt cele din documentație (50.000 pe zi, 1.500.000 pe lună);
- **acoperirea Mării Negre:** GFW are detecții la Constanța pentru trecerile Sentinel-1 din catalogul CDSE.

**Încă neconfirmat:**
- intervalul maxim pe cerere (nu e documentat; 14 zile merg);
- revenirea `VESSEL_ID`. Când merge din nou, se schimbă `GROUP_BY` în `gfw.py`, iar `with_ais_cells` primește
  și `vessel_id`, `mmsi`, `ship_name`;
- comportamentul la 429 și 524 (`last-report`): nu l-am provocat.
