# Dashboard TrueSignal

Pagină HTML pentru sursele din contract (`galileo`, `copernicus`, `kineis`, `cams`, plus extra `egnos`, `maritime`, adică nave fără AIS din Sentinel-1 prin Global Fishing Watch, și `adsb`, adică integritatea GNSS raportată de avioane, cu indicele Kp): **verdictul pe fiecare loc** (`constanta-terminal`, `dobrogea-wind`), starea fiecărei surse, incidentele corelate, harta, cronologia, alertele active cu pașii de răspuns din `docs/response-plan.md`, toate evenimentele cu detaliile lor, explicațiile „În cuvinte simple” pentru manageri, fișa verdictului și ciorna raportului NIS2/CER exportabile și liniile ignorate.

![Dashboard-ul la sfârșitul exercițiului de criză, 1920×1080](docs/screenshots/html-drill-1920x1080.png)

Logica nu stă în pagină: `verdict.py` (verdictul pe loc, limitele de vechime, `correlate()`), `events.py`, `plan.py` și `i18n.py` sunt sursa adevărului, cu testele din `test_verdict.py`. `server.py` le apelează și dă rezultatul ca JSON; pagina din `web/` doar îl desenează.

## Pornire

Din rădăcina repo-ului:

```bash
./dashboard/run.sh            # date live, data/events/
./dashboard/run.sh drill      # exercițiul de criză, data/events-drill/
./dashboard/run.sh mock       # date de probă, dashboard/mock/
```

Poveștile celor două use case-uri (pentru pitch) au modurile `wind` și `cargo` (`data/events-wind/`, `data/events-cargo/`, scrise de `drill/run_stories.sh`) și pagina **`/story`**, mai jos.

Deschide <http://127.0.0.1:8501>. Serverul ascultă doar pe `127.0.0.1`, deci nu se vede din rețea (Wi-Fi-ul hackathonului), și răspunde doar cererilor cu `Host` local. La prima rulare scriptul creează `dashboard/.venv` (Python 3.12, `uv`) și instalează `requirements.txt`. Portul se schimbă cu `TRUESIGNAL_PORT=8600 ./dashboard/run.sh`.

## Aspect

„Light List”: consola întunecată a unei punți de comandă noaptea, fără emoji. Fiecare sursă e o lumină de navigație cu caracteristica ei, scrisă și desenată:

| Stare | Culoare | Desen | Notație |
| --- | --- | --- | --- |
| ok | verde | bară continuă | `F G` |
| warning | galben | sclipiri lungi | `Fl Y` |
| alert | roșu | sclipiri rapide (clipesc; oprit cu „reduce motion”) | `Q R` |
| unknown | gri | contur punctat, gol | `Unlit` |

Starea se citește și fără culoare (forma liniei și cuvântul), deci rezistă unui proiector spălat. `unknown` nu e niciodată verde. Fonturile sunt cele ale sistemului (SF Pro, SF Mono pe Mac): nimic de descărcat.

Pagina, de sus în jos:

1. **Bara de sus:** TrueSignal, ceasul (UTC pe live, ceasul exercițiului pe drill, ceasul demo pe mock), folderul cu date și numărul de evenimente, comutatorul **Live / Drill / Mock**, comutatorul **EN / RO** și verdictul general. Modul și limba stau în URL (`?mode=drill&lang=ro`), deci rămân la reîncărcare.
2. **Locurile:** două panouri cu aceeași grilă, ca să se compare rând cu rând. Fiecare are verdictul mare, cu caracteristica și ora de când, incidentul corelat (dacă există), apoi un rând pe sursă: starea, sursa cu motivul, vechimea ultimului eveniment, de când e în starea asta și dacă decide evenimentul locului sau cel global. Sub tabel, atribuirea GFW (la terminal), ciorna raportului NIS2 (doar când locul e `alert` sau `warning`, cu marginea în culoarea stării: `24 h`, `72 h`, `Final`) și fișa verdictului (`.md`, `.json`), în limba aleasă. Sub titlul incidentului corelat apare o propoziție „în cuvinte simple” (`what_happened` din `docs/plain-language.json`).
3. **Harta:** dalele Esri World Dark Gray Canvas, fără cheie, nuanțate spre bleumarinul paginii (dalele raster CARTO cer acum cheie API: returnează imaginea „API KEY REQUIRED”). Deasupra, marcajele noastre, cu aceeași formă de linie ca restul paginii: cercul mare e verdictul locului (punctat la alert, întrerupt la warning, continuu la ok, gol și punctat la unknown), pătratele mici din jurul lui sunt sursele locului, cele mov sunt navele fără AIS, iar pătratele roșii sunt avioanele cu GNSS degradat din ultima citire ADS-B a locului (`details.degraded_positions`; același marcaj ca pe Watch). O citire ADS-B veche (peste limita de vechime) nu mai pune avioane pe hartă. Mutare cu mouse-ul sau săgețile, zoom cu butoanele sau `+`/`-`, ecran complet din colțul panoului. Tooltip-ul e fix față de fereastră și se întoarce spre interior lângă margini, deci nu se taie, nici pe ecran complet.
4. **Cronologia:** o bandă pe sursă; lungimea fiecărei porțiuni e timpul petrecut în starea respectivă (cea mai gravă dintre locuri). O sursă care tace mai mult decât limita ei de vechime devine `unknown` (punctat) pe bandă, ca în verdict. Sub bandă, câte un semn pe eveniment: linie pentru real, triunghi pentru simulat. Ferestre de 1 h, 6 h (implicit), 24 h sau toate evenimentele. Un clic pe bandă deschide evenimentul cel mai apropiat.
5. **Alerte active și planul de răspuns:** sursele care nu sunt `ok`, apoi câte un singur panou pe plan: sursele cu același plan stau împreună, iar planul unei corelări (de exemplu `gnss-interference`) apare o singură dată.
6. **Înregistrări:** alertele și avertizările, toate evenimentele (primele 200, apoi „Show all”) sau liniile ignorate, cu antetul fix la derulare.

Un clic (sau Enter) pe orice rând, pe un marcaj al hărții, pe o bandă a cronologiei sau pe „Response plan” deschide **panoul de detalii** din dreapta. Primul vine **„În cuvinte simple”** (ce s-a întâmplat, de ce contează, primul pas), pentru un manager netehnic: textele din `docs/plain-language.json`, pe sursă și stare (sau pe tipul incidentului), în limba aleasă, încărcate de server și trecute prin `esc()`. Unde lipsește un text, secțiunea sau rândul nu apare: pagina nu inventează. Apoi detaliile tehnice: motivul complet în limba aleasă, sursa, locul, starea, ora, de când, vechimea, cine decide, real sau simulat, fișierul și linia, dovezile principale (`EVIDENCE_KEYS`), JSON-ul complet, ce nu știm despre sursă și pașii de răspuns. Panoul nu e modal: pagina se actualizează în spate, iar panoul rămâne deschis și se închide cu `×` sau Escape. Panoul deschis stă în URL, deci un link îl deschide direct, util la prezentare: `http://127.0.0.1:8501/?mode=drill&lang=en#sel=source|dobrogea-wind|cams` sau `#sel=corr|constanta-terminal|gnss_interference`. Fiecare panou al paginii (hartă, cronologie, alerte, înregistrări) se restrânge și se redeschide din săgeata lui; alegerea rămâne în browser.

Trecerea cu mouse-ul peste un rând aprinde marcajul lui pe hartă și banda lui în cronologie, și invers.

**Caracterizarea ADS-B** (`adsb.characterize` + `adsb.describe`, vezi `adsb/README.md`): în panoul sursei `adsb`, secțiunea „Characterization (ADS-B)” spune zona (centrul și raza avioanelor degradate, distanța față de loc, avioanele curate din cerc), intensitatea (câte avioane au poziția pierdută, NIC/NACp, altitudinea), durata și tiparul, indiciul bruiaj/falsificare și Kp, cu fraza „tipul de bruiaj (spot/sweep/barrage) cere un senzor la sol”. Incidentul `gnss_interference` care include ADS-B primește un rând scurt cu aceeași caracterizare și aceeași frază. Pe hartă, zona e un cerc punctat roșu (`alert`) sau întrerupt galben (`warning`), doar dacă e compactă și citirea nu e veche: arată unde se termină efectul, nu unde e bruiajul. `server.py` reface durata din toate citirile `adsb` ale locului (în exercițiu, aceeași citire e repetată pe ceas) și nu trimite paginii `characterization.snapshot`.

**Harta** (ambele pagini, `web/marks.js`): forma spune ce e, culoarea și conturul spun starea, după `DESIGN.md`. Iconițe: loc monitorizat (cerc mare), avion cu GNSS degradat (siluetă roșie; gri, conturat întrerupt, dacă e nenumărat: SIL 0, ADS-B v0/v1 sau mereu 0), navă fără AIS (siluetă mov), Galileo/OSNMA (satelit), EGNOS (arce de semnal), imagine Copernicus (poză), mesaj Kineis (plic), senzor față de CAMS (soare), zona bruiajului (cerc mare punctat). Sursele simulate au insigna pătrată rotunjită. Legenda le arată pe toate. Tooltip-ul unui avion spune unde e de fapt: „în raza de 150 NM a terminalului din portul Constanța · la 184 km de el”, plus cum a fost numărat. Zoom: butoanele +/−, tastele, rotița și pinch pe trackpad (centrat pe cursor); derularea cu două degete mută harta. Pe restul paginii, derularea merge normal.

![Harta cu iconițele pe tipuri, exercițiu](docs/screenshots/html-drill-map-icons-ro.png)

![Caracterizarea ADS-B în panoul sursei, exercițiu, 1440×900](docs/screenshots/html-drill-adsb-characterization-1440x900-ro.png)

![Panoul de detalii ADS-B în exercițiu: „In plain words” deasupra detaliilor tehnice, 1440×900](docs/screenshots/html-drill-adsb-details-1440x900.png)

**Corelarea între surse (incidente).** Valoarea mai multor straturi apare când se degradează împreună (Novorossiysk 2017: fiecare receptor spunea „safe”, iar luate separat sursele păreau normale). `correlate()` din `verdict.py` caută, pe fiecare loc, surse degradate în aceeași fereastră (implicit 30 min; `?window=60` în URL-ul API-ului o schimbă). Fiecare corelare apare în panoul locului, pe un rând, în culoarea celei mai grave surse implicate: titlul, încrederea, sursele cu ora de când sunt degradate (fiecare colorată după starea ei de acum, deci o sursă revenită la ok apare verde) și butonul spre panoul incidentului, cu explicația, motivele și planul. Regulile:

- Se iau evenimentele locului și cele globale (fără `site`), ca la verdict. Surse degradate la locuri diferite nu se corelează.
- O sursă e degradată dacă are în fereastră un `alert` sau `warning`, ori un `unknown` venit după un `ok` al aceluiași șir în fereastră. Un `unknown` de la pornire nu contează.
- `maritime` e date întârziate (GFW publică trecerea Sentinel-1 la 3–5 zile): contează dacă ultima trecere a locului e `warning` și e mai nouă decât limita ei de vechime (7 zile).
- **Probable GNSS interference at <loc>:** cel puțin 2 surse independente din {`galileo`, `egnos`, `maritime`, `adsb`} degradate. Plan: `plan:gnss-interference`. `adsb` nu e întârziată: contează ca `galileo` și `egnos`, după ora citirii. Un Kp mare la o citire `adsb` degradată nu scade corelarea: incidentul primește eticheta „possible natural cause” și o notă în panou.
- **Possible field compromise at <loc>:** `kineis` și `cams` amândouă `alert` sau `warning` la același loc (mesaj respins plus senzor neplauzibil). Plan: `plan:kineis`.
- Încrederea: 2 surse = medie, 3 sau mai multe = ridicată.
- Corelarea **nu schimbă verdictul pe loc** (e deja cel mai grav). Îl explică și îl ridică la nivel de incident.

**Limba.** Comutatorul EN / RO schimbă toate textele (dicționarul din `i18n.py`, cu aceleași chei în ambele limbi; testele verifică și cheile folosite în `web/app.js`) și fișa verdictului exportată. Motivele evenimentelor: în EN se afișează `details.reason_en` dacă există, altfel `reason`; în RO, `reason`. Pașii de răspuns vin din `docs/response-plan.en.md` în EN și din `docs/response-plan.md` în RO; o secțiune lipsă în engleză cade pe cea în română.

**Securitate.** Tot ce vine din evenimente trece prin `esc()` înainte de DOM. Pagina nu încarcă scripturi din afară (Content-Security-Policy: `script-src 'self'`); din rețea vin doar dalele hărții. Globul cu sateliții folosește doar fișiere locale (`web/vendor/`, `web/tle/`). Fără rețea, harta rămâne fără fundal, restul merge.

## Date live, reale

```bash
./scripts/live.sh                 # sursele live + dashboard-ul, apoi http://127.0.0.1:8501/?mode=live
./scripts/live.sh --no-dashboard  # doar sursele, dacă dashboard-ul rulează deja
./scripts/live.sh --status        # ultimul eveniment al fiecărei surse
```

Scriptul pornește tot ce poate rula pe date reale și repornește singur ce se oprește: Galileo OSNMA pe fluxul live galmon (continuu), ADS-B în jurul terminalului Constanța (la 3 minute, din cauza limitei adsb.lol), navele fără AIS din GFW (la o oră; GFW publică oricum cu 3–5 zile întârziere) și reverificarea celui mai nou produs Sentinel-2 T35TPJ descărcat (la 6 ore). Jurnalele stau în `data/live/`. Nu pornește EGNOS (simulat până la aprobarea EDAS), Kineis și CAMS (cer cutia de teren). Pagina cere starea la 5 secunde, deci ce scriu sursele apare singur. Coloana „Ultimul eveniment” arată cât de vechi e fiecare.

**GFW e doar pentru demonstrație.** Datele Global Fishing Watch sunt CC BY-NC 4.0, deci necomerciale. În prototip le folosim legal, cu atribuire și cu nota „sursă doar pentru demonstrație” peste tot unde apar (cardul terminalului, harta, Watch). În produsul comercial, navele fără AIS vin din detecția noastră pe Sentinel-1 (Copernicus), iar urmărirea navelor cere acord cu GFW sau altă sursă. Vezi `docs/licensing.md`.

## Sateliții deasupra: globul 3D

Pe pagina Locuri, în coloana din dreapta, sub cronologie: un glob 3D cu cei 25 de sateliți **Kineis** (iconiță oțel: un nanosatelit, cub cu două panouri solare; legătura cutiei de teren) și **Sentinel-1C și 1D** (iconiță violet: corp, un panou solar lung și antena radar SAR; imaginile radar Copernicus din povestea STS; 1A și 1B sunt retrași). Iconițele sunt SVG inline, întoarse după direcția de deplasare de pe ecran. Pozițiile se calculează în browser cu SGP4 (`satellite.js`) din TLE-urile CelesTrak, live, o dată pe secundă. Locurile noastre au aceleași marcaje ca pe hartă (culoarea și conturul = verdictul).

![Globul în exercițiu, 1920×1080](docs/screenshots/globe-drill-1920x1080.png)

- **Sub glob**, pentru fiecare loc: satelitul Kineis vizibil acum (peste 10° elevație), până când, și următoarea trecere Kineis („în 5 min: KINEIS-5A, maximum 30°”). Apoi următoarele două treceri Sentinel-1 peste Constanța (peste 10°; dacă fac imagini depinde de planul de achiziție ESA). Asta leagă direct de alarma Kineis din povestea STS.
- **Cifrele zilei**, calculate la deschidere din TLE pentru București, următoarele 24 h: 100–103 treceri Kineis de cel puțin 10° (după fereastră), pauza mediană 12 min, cea mai lungă 79 min (28.11, 17:10–17:20). Confirmă cifrele lui `reidu` (~102, 11 min, 79 min).
- **Ceasul de pe glob** e mereu cerul real. În Drill și în modurile demo scrie și „locurile pe ceasul exercițiului / demonstrației”: culorile locurilor urmează ceasul paginii, sateliții nu.
- **Pe glob:** o urmă scurtă pe orbită (6 min; 7 în reluare) pentru fiecare satelit; pentru sateliții Kineis care văd un loc acum, cercul de acoperire la 10° elevație (raza ~1.850 km la ~650 km altitudine, punctat) și linia punctată loc–satelit. Hover pe satelit: numele, altitudinea, următoarea trecere peste loc.
- **Reluare 28 nov.:** evenimentul real, 11:20–12:30 ora României, de 60 de ori mai repede, cu Pornește/Pauză și derulare pe bandă (clic sau tragere). Trecerile peste București sunt calculate din TLE și ies exact ca în jurnal: 3E 11:26–11:34, 3D 11:52–12:01, 3C 12:03–12:12, 3B 12:16–12:25 la 89° (plus 2C, 11:37–11:40, la 12°). Banda „cutia a transmis (+TX=0), recepția neconfirmată” acoperă 11:26–12:25; nu avem ora fiecărui mesaj, deci nu desenăm mesaje individuale.
- **Interacțiune:** globul se rotește încet (oprit la `prefers-reduced-motion`), se trage și se mărește; se oprește la prima atingere și repornește după 30 s. Butonul cu ținta îl centrează pe Marea Neagră. Panoul se restrânge ca celelalte și are vedere pe tot ecranul (globul în stânga, tabelul în dreapta).
- **Linkuri directe** (pentru pitch): `/?mode=drill#globe=replay@12:18,full` (reluarea oprită la 12:18, pe tot ecranul), `/?mode=live#globe=live,full`.
- **Bugetul:** randarea se oprește când tab-ul e ascuns, când panoul e restrâns sau nu e pe ecran. Live: o actualizare pe secundă, urmele refăcute la 5 s; reluarea: 10 pe secundă. Calculul trecerilor (24 h, 25 de sateliți, 4 locuri) durează ~0,2 s, un satelit pe rând, fără să blocheze pagina.

![Reluarea din 28 noiembrie pe tot ecranul, 1920×1080](docs/screenshots/globe-replay-full-1920x1080.png)

**TLE-uri.** Copia locală stă în `web/tle/` (`kineis.txt`, `sentinel1.txt`, `meta.json`) și intră în git, ca pe scenă, fără rețea, să meargă. Se reîmprospătează singure, pe două căi:

- **GitHub Actions** (`.github/workflows/tle-refresh.yml`): zilnic la 03:15 UTC rulează `python dashboard/tle.py --force`, verifică din nou sumele de control și, dacă s-a schimbat ceva în `dashboard/web/tle/`, face commit pe `main` ca `github-actions[bot]` („TLE: daily refresh from CelesTrak …”). Merge independent de orice calculator. Dacă CelesTrak nu răspunde, jobul lasă un avertisment, nu face commit și copia din git rămâne. Pornire manuală: `gh workflow run tle-refresh.yml` (sau „Run workflow” în fila Actions).
- **Serverul** (`server.py`): la pornire și apoi la fiecare 3 h, într-un fir separat, aduce TLE-urile dacă au peste 20 h și există rețea. Pagina nu așteaptă după el. Fără rețea sau cu un răspuns stricat, copia bună rămâne. Astfel Mac-ul de demo are date proaspete chiar fără `git pull`. `TRUESIGNAL_TLE_REFRESH=0` oprește firul. Testele: `test_tle.py`.

Comanda manuală rămâne ca rezervă:

```bash
dashboard/.venv/bin/python dashboard/tle.py          # doar dacă are peste 20 h
dashboard/.venv/bin/python dashboard/tle.py --force
```

Scriptul folosește doar biblioteca standard și verifică suma de control a fiecărei linii și numărul de sateliți; un răspuns greșit nu suprascrie copia bună (fișierele se scriu prin `.tmp` și se înlocuiesc atomic). Sub glob se vede când au fost aduse și cât de vechi sunt elementele; peste 3 zile apare un avertisment.

**Fișiere locale, fără CDN.** `web/vendor/`: globe.gl 2.46.2 (cu three.js r185 inclus), satellite.js 7.2.0 și textura NASA Blue Marble (noiembrie 2004, 4096×2048), cu licențele și sursa, versiunea și hash-ul verificat în `web/vendor/README.md`. Pământul are culorile lui naturale, puțin desaturate și întunecate (un shader în `globe.js`, `GROUND`), ca să stea în paleta Grafit neutru și ca iconițele și luminile locurilor să rămână cele mai luminoase de pe glob. Atribuirea (CelesTrak, NASA, ESA/Copernicus) e sub glob. CSP-ul nu s-a schimbat: nu e nevoie de `blob:` sau `worker-src`.

## Watch: o țintă urmărită în timp

A doua pagină, <http://127.0.0.1:8501/watch> (link „Sites / Watch” în bara de sus a ambelor pagini). Pagina principală răspunde „e sigur fiecare loc?”. Watch răspunde altă întrebare: **ce a făcut ținta asta, semnal cu semnal, și cât de proaspăt e ce văd?** Nu dă verdicte noi. Arată semnalele unei ținte și vechimea lor.

![Watch: nava MSC GRETA III, date reale GFW, 1440×900](docs/screenshots/watch-vessel-live-1440x900.png)

- **Stânga, lista țintelor urmărite**, grupate pe fel, fiecare cu lumina ei. Dedesubt e formularul de adăugare. Lista stă în `localStorage` (`ts.watch`). Ținta curentă stă în URL, deci linkul se poate trimite: `/watch?mode=live&lang=en&kind=vessel&q=636021356`, `…&kind=point&lat=44.155&lon=28.64&r=150` sau `…&kind=site&site=dobrogea-wind`.
- **Antetul țintei:** identitatea, cifrele principale și o linie despre prospețimea datelor: întârzierea GFW, ADS-B live sau starea semnăturii.
- **Harta și înregistratorul de semnale.** Toate benzile țintei stau pe o singură axă a timpului. Cursorul urmează mouse-ul pe toate benzile deodată și arată valoarea fiecăreia în acel moment. Un clic deschide înregistrarea. Hover pe o bandă sau pe un rând aprinde marcajul de pe hartă.
- **Istoricul:** toate înregistrările țintei, cele mai noi primele. Un clic deschide panoul cu înregistrarea brută (JSON).

Ținte:

| Țintă | De unde | Ce arată |
| --- | --- | --- |
| **Navă** (MMSI 9 cifre, IMO 7 cifre sau nume) | GFW API v3: `GET /v3/vessels/search` (`public-global-vessel-identity:latest`), apoi un `POST /v3/events` cu intrările în port, golurile AIS, staționările și întâlnirile, pe 7, 30 sau 90 de zile | identitatea (MMSI, IMO, indicativ, pavilion, tip, id GFW), intrările în port ca bare de durată, golurile AIS (galben = posibil intenționat), staționările, întâlnirile, distanța la terminal, navele fără AIS de la ultima trecere Sentinel-1 (`maritime`) și câte sunt la cel mult 10 NM de traseu. La un nume cu mai multe potriviri apare lista lor |
| **Punct sau zonă** (lat, lon, rază ≤ 250 NM) | `adsb/adsb.py`: `fetch_point`, `fetch_kp`, `summarize` (adsb.lol și NOAA SWPC) | starea zonei ADS-B, avioanele cu NIC/NACp (verzi, roșii dacă sunt degradate, punctate fără integritate), Kp cu pragul G1, citirile `adsb/monitor.py` din `adsb.jsonl` făcute pe același punct, evenimentele oricărei surse din rază și navele fără AIS din rază |
| **Cutia de teren** (`dobrogea-wind`) | evenimentele `kineis` și `cams` ale locului și cele globale, ca la verdict | semnătura HMAC (bandă), lumina brută, verificarea CAMS, raportul cu clear-sky, GHI clear-sky, contorul (scade la o repetare), temperatura, umiditatea, presiunea. Mesajele respinse sunt cercuri roșii: valorile lor nu sunt de încredere. Cifrele arată mesajele acceptate, repetările respinse și HMAC-urile greșite |

Limite spuse pe pagină:

- **GFW e istoric recent, nu timp real.** Antetul arată ultima poziție AIS pe care o are GFW (pentru MSC GRETA III, pe 28.11: 25.11 23:58 UTC, adică acum 2 zile și 9 ore) și ultimul eveniment. Documentația GFW spune că AIS apare cu circa 96 de ore întârziere, iar SAR cu circa 5 zile. Atribuirea „Powered by Global Fishing Watch” e în antet, sub hartă și în panoul de detalii. Datele sunt CC BY-NC 4.0, deci doar pentru uz necomercial.
- **Traseul AIS nu e disponibil.** API-ul GFW nu are un endpoint documentat de traseu. Singura cale documentată spre pozițiile AIS ale unei nave e raportul 4Wings `public-global-presence:latest` filtrat pe `vessel_id`, iar acesta răspundea 404, „temporarily unavailable because of infrastructure constraints”, pe 28.11.2026 (la fel ca `group-by=VESSEL_ID` pe SAR, vezi `maritime/README.md`). Linia punctată de pe hartă unește pozițiile evenimentelor GFW: intrări în port, capetele golurilor, staționări, întâlniri. Pagina scrie asta sub hartă.
- **Caracterizarea pe punct (Live):** sub linia „Live”, „Caracterizare (ADS-B)” pe citirea adsb.lol de acum (`adsb.characterize`), deschisă când există avioane degradate. Durata vine din seria punctului (citirile monitorului și eșantioanele paginii); salturile de poziție se verifică față de citirea adsb.lol anterioară, ținută în memorie pe server. Zona compactă apare pe hartă ca cerc punctat. În Exercițiu și Probă, nu există (nu citim adsb.lol).
- **ADS-B se adună cât pagina e deschisă.** Serverul ține în memorie cel mult un eșantion la 20 s pe punct (pagina cere la 30 s), până la 720 de eșantioane. La repornirea serverului rămân doar citirile din `adsb.jsonl`.
- **Fără rețea (`drill`, `mock`):** Watch nu face niciun apel extern. Spune ce lipsește și arată doar evenimentele locale.
- În `live`, evenimentele `kineis` și `cams` fără `site` (de exemplu cele simulate, la poziția din `.env`) intră pe cutia de teren ca evenimente globale, la fel ca în verdict.

Securitate: apelurile externe (GFW, adsb.lol, NOAA) se fac doar pe server, în `watch.py`, cu timeout și cache scurt (GFW 10 min, ADS-B 20 s, Kp 10 min, erorile 30 s). Browserul vede doar `/api/watch/*`, iar CSP-ul rămâne `connect-src 'self'`. Tokenul GFW se citește din mediu sau din `.env`. Nu apare în răspunsuri și nici în erori, unde e înlocuit cu `***`. Parametrii se validează strict înainte de orice apel. Un parametru greșit dă `400 {"error":"bad_param","code":…}`, iar pagina arată mesajul în limba aleasă.

## Story: cele două use case-uri în patru pași

`/story?case=wind` (noaptea lui Mihai, parcul eolian) și `/story?case=cargo` (grâul Anei, furat pe mare de la navă la navă): pagina pentru pitch, citibilă pe proiector. Fiecare caz are patru pași: **normal → atac → detecție → răspuns**. Pasul e în URL (`#1`…`#4`). Navigarea merge cu butoanele, cu ←/→, PageUp/PageDown (telecomanda de prezentare), Home și End. Pagina se deschide în engleză și are comutator RO.

Pe fiecare pas: o frază mare și 3–4 rânduri scurte, cu cifrele luate din date; un singur grafic (la parc: MW de la SCADA și de la cutie, apoi decalajul de timp în µs, cu pragurile de 1 și 10 µs; la marfă: harta cu ruta planificată, pozițiile autentificate, AIS-ul fals și detecțiile Sentinel-1, plus benzile pe aceeași axă de timp: AIS, tracker-ul obișnuit, C/N0 la cutie, trapa și mesajele Kineis semnate); cele trei piese ale produsului (senzor GNSS, cutie de teren, analiză), aprinse când acționează; verdictul calculat cu `verdict.py` la ora pasului, fără dovezile publicate mai târziu (`details.available_at`); eticheta SIMULATED. La pasul „atac”, în locul verdictului apare „Without TrueSignal: No alarm”. La „răspuns”: ciorna NIS2 (vânt) sau jurnalul de custodie MD și JSON (marfă).

![Povestea eoliană, pasul 3 (detecția), 1920×1080](docs/screenshots/story-wind-step3-1920x1080.png)

Poveștile sunt simulate (`drill/README.md`, „Poveștile celor două use case-uri”); codul de verificare și verdictul sunt cele reale.

**Surse și loc noi (propuse lui `reidu` pentru contract):** `scada` (legătura de monitorizare a parcului: `ok` cât raportează, `unknown` după 5 min de tăcere, `alert` dacă puterea raportată diferă cu peste 20 % de cutia semnată), `cargo` (verificarea mărfii pe fiecare mesaj semnat: trapa sau ușa, bruiajul GNSS, AIS-ul față de poziția autentificată, ruta, opțional temperatura; limită de vechime 30 min) și locul mobil `cargo-1` (lat/lon pe fiecare eveniment, la ultima poziție autentificată; pe hartă e un pătrat rotunjit; apare doar când are evenimente). Corelările noi: **„Operator blind, site alive”** (`monitoring_blind`: SCADA tace sau e degradată, cutia trimite semnat și recent) și **„Probable theft in progress”** (`probable_theft`: un eveniment `cargo` cu `theft_probable`, adică trapă deschisă pe mare cu bruiaj sau AIS oprit/fals; încredere `high` cu toate trei semnele). Senzorul GNSS de la stație folosește sursa `galileo` cu `details.check: "time"` și `gps_minus_galileo_us`, cu varianta proprie de „În cuvinte simple” (`galileo_time`). În modurile `wind` și `cargo`, verdictul folosește doar sursele care au evenimente (`present_only`).

**Jurnalul de custodie** (`custody.py`, `/api/custody`): fiecare mesaj al cutiei de pe marfă, acceptat sau respins, cu contorul, trapa, bruiajul (C/N0), poziția (autentificată sau, fără fix, ultima autentificată), AIS-ul, custodia și verificarea. Intrările sunt legate într-un lanț SHA-256 (`prev` și `hash`), deci o modificare ulterioară se vede. Jurnalul nu e încă semnat cu o cheie a noastră, iar exportul spune asta.

**Eticheta piesei.** Pe pagina principală, fiecare sursă are o etichetă mică: GNSS sensor (`galileo` la loc), Field box (`kineis`), Analysis (`cargo`), Operator system (`scada`) sau Public data (restul și fluxul Galileo global).

## API

- `GET /api/state?mode=live|drill|mock|wind|cargo&lang=en|ro&window=30`: tot ce desenează pagina (locurile cu sursele, corelările, alertele active, planurile pe cheie, ultimele 2000 de evenimente, navele, avioanele degradate, liniile ignorate, textele i18n, textele „În cuvinte simple” în limba aleasă și etapele raportului NIS2).
- `GET /api/sheet?mode=…&lang=…&site=constanta-terminal&fmt=md|json`: fișa verdictului, ca fișier.
- `GET /api/report?mode=…&lang=…&site=…&stage=early_warning|notification|final&fmt=md|json`: ciorna raportului de incident NIS2/CER (`report/nis2.py`, importat prin `sys.path`), ca fișier, cu antetul „DRAFT: to be verified by the operator before submission” (și antetul de date simulate, dacă e cazul). Aceleași date și același „acum” ca fișa. Loc sau etapă necunoscute: 404. Nu e formularul oficial DNSC; vezi `report/README.md`.
- `GET /api/watch/meta?mode=…&lang=…`: ceasul, textele, verdictele locurilor (pentru bara de sus a paginii Watch).
- `GET /api/watch/vessel?mode=live&lang=…&q=636021356&id=<id GFW>&days=7|30|90`: nava (doar `live` face apeluri GFW).
- `GET /api/watch/point?mode=…&lang=…&lat=44.155&lon=28.64&r=150`: punctul (`r` între 1 și 250 NM, implicit 150).
- `GET /api/watch/site?mode=…&lang=…&site=dobrogea-wind|cargo-1`: cutia de teren. Pentru marfă are și seria `cargo`, iar Watch arată benzile semnătură, marfă, trapă, indicator de bruiaj (prag 100), C/N0 (prag 20 dB-Hz) și contor.
- `GET /api/story?case=wind|cargo&lang=…`: povestea: pașii cu verdictul la ora fiecăruia, textele, seriile pentru grafice. Fără date: `ready: false`.
- `GET /api/custody?mode=cargo&lang=…&site=cargo-1&fmt=md|json`: jurnalul de custodie, ca fișier. Doar pentru locurile mobile.

Pagina cere `/api/state` la fiecare 5 s. Watch cere `/api/watch/meta` la 5 s, iar ținta la 5 s (cutia de teren), 30 s (punct) sau 2 min (navă). Dacă serverul nu răspunde, păstrează ultima stare și spune de când.

## Ce citește

- Implicit `data/events/*.jsonl` (formatul din `contracts/README.md`), sau `data/events-drill/` (exercițiul) ori `dashboard/mock/`, din comutatorul de mod sau din `run.sh`.
- `dashboard/mock/` are evenimente simulate pentru toate sursele, cu toate statusurile, plus câteva linii invalide puse intenționat, ca să se vadă că sunt ignorate.
- Fișierele se recitesc la fiecare cerere, deci liniile noi apar fără reîncărcarea paginii.

## Reguli de afișare

- Starea unei surse e statusul ultimului ei eveniment. O sursă fără evenimente e `unknown`, niciodată `ok`.
- O sursă al cărei ultim eveniment e mai vechi decât limita ei devine `unknown` (activ implicit pe datele live): galileo 2 min, kineis 15 min, cams 15 min, copernicus 24 h, egnos 5 min, maritime 7 zile (GFW publică trecerile cu 3–5 zile întârziere), adsb 15 min (`adsb/monitor.py` citește la cel puțin 180 s, de obicei la 300 s: 15 min înseamnă 3–5 citiri pierdute). Afară, la trecerile satelitului, kineis și cams au nevoie de o limită mai mare (aproximativ 2 × intervalul dintre treceri): `TRUESIGNAL_STALE_MIN="kineis=200,cams=200" ./dashboard/run.sh`. 0 oprește limita pentru o sursă.
- O redare dintr-o înregistrare (de exemplu `galileo/run_osnma.py sbf`) are ora înregistrării, deci apare `unknown` (vechi) pe datele live. Pentru demo se oprește limita sursei respective cu `TRUESIGNAL_STALE_MIN="galileo=0"`.
- Pe datele live, o linie cu `time` mai târziu de acum + 5 min e respinsă și apare în „Ignored lines”: altfel ar rămâne mereu „ultimul” eveniment și ar ascunde alertele de după.
- În modul mock, „acum” este ceasul demo (ultimul eveniment din `dashboard/mock/`), iar limitele de vechime sunt oprite implicit.
- `reason` se afișează ca text simplu, fără Markdown, pentru că vine din fișiere pe care le poate scrie oricine are acces local.
- **Verdictul pe loc** (`verdict.py`): pentru fiecare loc și sursă se iau separat ultimul eveniment al locului și ultimul eveniment global (fără `site`), fiecare cu limita lui de vechime; starea sursei e cea mai gravă dintre ele, iar verdictul locului e cea mai gravă dintre surse: `alert` > `warning` > `unknown` > `ok`. Un `ok` global nu ascunde o alertă a locului. Sursele monitorizate pe loc: terminalul `galileo`, `copernicus`, `maritime`; parcul eolian `galileo`, `copernicus`, `kineis`, `cams`. O sursă monitorizată fără evenimente e `unknown`. Una nemonitorizată intră în verdict doar dacă are evenimente pentru loc. `egnos` e intenționat nemonitorizată implicit: datele ei sunt simulate până la aprobarea EDAS și augmentează doar GPS. Ca sursă obligatorie, ar face terminalul `unknown` ori de câte ori monitorul EGNOS nu rulează. Cu evenimente pentru loc sau globale, intră în verdict ca orice sursă (în exercițiu, la terminal).
- **`adsb`** (`adsb/monitor.py`, `site` scris de monitor) e, ca `egnos`, nemonitorizată implicit: intră în verdict doar când are evenimente pentru loc. Altfel terminalul ar fi `unknown` pe date live de câte ori monitorul nu rulează (și noaptea, când sunt puține avioane). La `alert` folosește `plan:gnss-interference` (`plan.py`, `ALERT_PLAN`), la `warning` și `unknown` pașii generici. Kp ≥ 5 (`details.possible_natural_cause` sau `details.storm`) apare ca eticheta „possible natural cause” pe rând, în incident și în panou, cu valoarea Kp; starea nu e redusă. Câmpurile folosite (`degraded_positions`, `possible_natural_cause`, `storm`, `kp`) sunt cele scrise acum de `adsb/`; contractul sursei așteaptă confirmarea lui `reidu`.
- Starea generală e cea mai gravă dintre verdictele locurilor afișate.
- Pentru fiecare sursă care nu e `ok` pe locurile afișate, secțiunea „Active alerts and response plan” arată pașii din `docs/response-plan.md` (secțiunile marcate `<!-- plan:... -->`, citite de `plan.py`), câte un panou pe plan, fără duplicate.
- **Fișa verdictului** (butoanele de sub fiecare loc, servite de `/api/sheet`, Markdown sau JSON): verdictul, regula, ce surse, ce stare, de când, local sau global, ce e simulat, dovezile din `details` cu fișierul și linia, ce nu știm despre fiecare sursă, pașii de răspuns și un loc pentru decizia omului. E o ciornă de dovezi pentru audit, nu conformitate NIS2.
- Pe exercițiu, „acum” e ceasul exercițiului (ultimul eveniment din `data/events-drill/`), iar limitele de vechime rămân pornite.
- O linie cu `site` necunoscut e ignorată, nu tratată ca globală.
- `maritime` (nave fără AIS): pe hartă, punctele mov sunt navele fără AIS de la ultima trecere Sentinel-1 (centre de celule de 1 km). Sursa dă cel mult `warning`, cu pașii din `plan:maritime-warning`: verificare cu VTS sau căpitănia portului, fără escaladare automată. Atribuirea „Powered by Global Fishing Watch” apare sub tabelul terminalului, sub hartă și în fișa verdictului.
- Evenimentele cu `details.simulated: true` sunt marcate cu eticheta „Simulated” pe rânduri, în incidente, în tooltip și în panoul de detalii, cu triunghi în cronologie și cu marcaj pătrat pe hartă.
- Liniile invalide nu opresc aplicația. Apar în „Ignored lines” cu fișierul, linia și motivul.
- Pe hartă, fiecare sursă a unui loc apare ca punct în jurul cercului locului, colorat după starea ei acolo; o sursă al cărei eveniment are alt loc apare la coordonatele lui. Evenimentele fără lat/lon (de exemplu Galileo global) intră în verdict, dar nu apar pe hartă. Harta de fundal se încarcă de pe internet.

## Fișiere

- `server.py`: serverul (biblioteca standard, plus pandas, deja instalat): pagina din `web/`, `/api/state`, `/api/sheet`, `/api/report` (prin `report/nis2.py`) și textele din `docs/plain-language.json` (recitite când se schimbă fișierul). Doar `127.0.0.1`.
- `web/index.html`, `web/style.css`, `web/app.js`: pagina, fără framework, fără pas de build, fără biblioteci externe (harta e desenată de `app.js` din dale).
- `web/globe.js` (modul ES): globul cu sateliții (globe.gl + satellite.js din `web/vendor/`, TLE din `web/tle/`); `tle.py`: reîmprospătarea TLE-urilor de pe CelesTrak.
- `i18n.py`: textele în engleză și română și `event_reason()` (motivul în limba aleasă).
- `verdict.py`: verdictul pe loc, locurile (`SITE_INFO`), limitele de vechime implicite, corelarea între surse (`correlate`) și fișa verdictului.
- `events.py`: citirea și validarea liniilor.
- `plan.py`: pașii din `docs/response-plan.md` (RO) și `docs/response-plan.en.md` (EN), cu fallback pe română.
- `test_verdict.py`, `test_watch.py`, `test_story.py`, `test_tle.py`: teste (`cd dashboard && .venv/bin/python -m unittest test_verdict test_watch test_story test_tle`). `test_tle.py` simulează CelesTrak (fără rețea, răspuns stricat, copie proaspătă) și verifică că firul din server nu strică copia bună. `test_story.py` acoperă sursele și locul noi, corelarea `monitoring_blind`, `present_only` și lanțul jurnalului de custodie. `test_watch.py` simulează GFW, adsb.lol și NOAA: fără rețea.
- `watch.py`: pagina Watch pe server: validarea parametrilor, clientul GFW (căutare, evenimente), `adsb/adsb.py` importat prin `sys.path`, seriile cutiei de teren, cache-ul.
- `web/watch.html`, `web/watch.css`, `web/watch.js`: pagina Watch (aceleași variabile și componente din `style.css`).
- `story.py`, `web/story.html`, `web/story.css`, `web/story.js`: pagina `/story` (textele poveștilor în EN și RO, graficele SVG fără bibliotecă).
- `custody.py`: jurnalul de custodie cu lanț de hash-uri.
- `run.sh`: pornirea, cu crearea mediului la nevoie.
- `mock/`: date de probă (motivele valide au și `details.reason_en`). `mock/adsb.jsonl`: o citire `ok` și una `warning` cu Kp 5,67 (furtună), făcute din `contracts/samples/adsb.jsonl`.
- `docs/screenshots/`: iconițele hărții: `html-drill-map-icons-ro.png`, `watch-point-live-icons-1440x900-ro.png` (date reale, 28.11.2026 10:24 UTC). Caracterizarea ADS-B: `html-drill-adsb-characterization-1440x900.png` (EN) și `-ro.png` (panoul sursei), `html-drill-map-icons-ro.png` (harta cu cercul zonei). `html-drill-adsb-details-1440x900.png` (panoul ADS-B, cu „In plain words” deasupra detaliilor), `html-drill-incident-plain-1440x900-ro.png` (incidentul GNSS cu 4 surse, în română), `html-mock-adsb-natural-1440x900-ro.png` (ADS-B `warning` cu Kp 5,67: cauză posibil naturală); `html-drill-1920x1080.png` și `html-drill-full-1440.png` sunt refăcute cu ADS-B și butoanele NIS2. Celelalte `html-*` sunt pagina nouă: drill la sfârșitul exercițiului (1920×1080, 1440×900, 390×844, pagina întreagă, EN și RO), panoul de detalii al unei surse și al incidentului, mock (EN și RO) și live. `watch-*` sunt pagina Watch: nava MSC GRETA III pe date reale GFW (EN, RO, 390×844), portul Constanța cu rază de 150 NM pe ADS-B live și în drill, cutia de teren în drill (1920×1080 EN, 1440×900 RO).
- `docs/screenshots/globe-*`: globul cu sateliții: `globe-drill-1920x1080.png` (pagina în exercițiu), `globe-drill-card-1440-ro.png` și `globe-live-card-1440.png` (panoul la 1440), `globe-drill-full-1440x900-ro.png` (pe tot ecranul, cerul live în exercițiu), `globe-replay-full-1920x1080.png` (reluarea din 28.11 la 12:18).
- `docs/screenshots/story-*`: pagina `/story`, pașii 1–4 pentru ambele cazuri la 1920×1080 (EN), plus `story-wind-step3-1440x900-ro.png` și `story-cargo-step3-1440x900-ro.png`. `html-wind-1440x900.png` și `html-cargo-1440x900.png`: pagina principală în modurile poveștilor (cu eticheta piesei pe fiecare sursă). `watch-site-cargo-1440x900.png`: grâul (`cargo-1`) pe Watch.
- `PRODUCT.md`, `.impeccable/`: contextul de design (machetele celor trei direcții, direcția aleasă).
