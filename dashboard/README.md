# Dashboard TrueSignal

Pagină HTML pentru sursele din contract (`galileo`, `copernicus`, `kineis`, `cams`, plus extra `egnos` și `maritime`, adică nave fără AIS din Sentinel-1 prin Global Fishing Watch): **verdictul pe fiecare loc** (`constanta-terminal`, `dobrogea-wind`), starea fiecărei surse, incidentele corelate, harta, cronologia, alertele active cu pașii de răspuns din `docs/response-plan.md`, toate evenimentele cu detaliile lor, fișa verdictului exportabilă și liniile ignorate.

![Dashboard-ul la sfârșitul exercițiului de criză, 1920×1080](docs/screenshots/html-drill-1920x1080.png)

Logica nu stă în pagină: `verdict.py` (verdictul pe loc, limitele de vechime, `correlate()`), `events.py`, `plan.py` și `i18n.py` sunt sursa adevărului, cu testele din `test_verdict.py`. `server.py` le apelează și dă rezultatul ca JSON; pagina din `web/` doar îl desenează. Vechea interfață Streamlit (`app.py`) folosește același cod și rămâne ca rezervă.

## Pornire

Din rădăcina repo-ului:

```bash
./dashboard/run.sh            # date live, data/events/
./dashboard/run.sh drill      # exercițiul de criză, data/events-drill/
./dashboard/run.sh mock       # date de probă, dashboard/mock/
```

Deschide <http://127.0.0.1:8501>. Serverul ascultă doar pe `127.0.0.1`, deci nu se vede din rețea (Wi-Fi-ul hackathonului), și răspunde doar cererilor cu `Host` local. La prima rulare scriptul creează `dashboard/.venv` (Python 3.12, `uv`) și instalează `requirements.txt`. Portul se schimbă cu `TRUESIGNAL_PORT=8600 ./dashboard/run.sh`.

Rezerva Streamlit, până când pagina nouă trece exercițiul la prezentare:

```bash
./dashboard/run.sh streamlit drill    # http://127.0.0.1:8502
```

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
2. **Locurile:** două panouri cu aceeași grilă, ca să se compare rând cu rând. Fiecare are verdictul mare, cu caracteristica și ora de când, incidentul corelat (dacă există), apoi un rând pe sursă: starea, sursa cu motivul, vechimea ultimului eveniment, de când e în starea asta și dacă decide evenimentul locului sau cel global. Sub tabel, atribuirea GFW (la terminal) și fișa verdictului (`.md`, `.json`), în limba aleasă.
3. **Harta:** dalele Esri World Dark Gray Canvas, fără cheie, nuanțate spre bleumarinul paginii (dalele raster CARTO cer acum cheie API: returnează imaginea „API KEY REQUIRED”). Deasupra, marcajele noastre, cu aceeași formă de linie ca restul paginii: cercul mare e verdictul locului (punctat la alert, întrerupt la warning, continuu la ok, gol și punctat la unknown), pătratele mici din jurul lui sunt sursele locului, cele mov sunt navele fără AIS. Mutare cu mouse-ul sau săgețile, zoom cu butoanele sau `+`/`-`, ecran complet din colțul panoului. Tooltip-ul e fix față de fereastră și se întoarce spre interior lângă margini, deci nu se taie, nici pe ecran complet.
4. **Cronologia:** o bandă pe sursă; lungimea fiecărei porțiuni e timpul petrecut în starea respectivă (cea mai gravă dintre locuri). O sursă care tace mai mult decât limita ei de vechime devine `unknown` (punctat) pe bandă, ca în verdict. Sub bandă, câte un semn pe eveniment: linie pentru real, triunghi pentru simulat. Ferestre de 1 h, 6 h (implicit), 24 h sau toate evenimentele. Un clic pe bandă deschide evenimentul cel mai apropiat.
5. **Alerte active și planul de răspuns:** sursele care nu sunt `ok`, apoi câte un singur panou pe plan: sursele cu același plan stau împreună, iar planul unei corelări (de exemplu `gnss-interference`) apare o singură dată.
6. **Înregistrări:** alertele și avertizările, toate evenimentele (primele 200, apoi „Show all”) sau liniile ignorate, cu antetul fix la derulare.

Un clic (sau Enter) pe orice rând, pe un marcaj al hărții, pe o bandă a cronologiei sau pe „Response plan” deschide **panoul de detalii** din dreapta: motivul complet în limba aleasă, sursa, locul, starea, ora, de când, vechimea, cine decide, real sau simulat, fișierul și linia, dovezile principale (`EVIDENCE_KEYS`), JSON-ul complet, ce nu știm despre sursă și pașii de răspuns. Panoul nu e modal: pagina se actualizează în spate, iar panoul rămâne deschis și se închide cu `×` sau Escape. Panoul deschis stă în URL, deci un link îl deschide direct, util la prezentare: `http://127.0.0.1:8501/?mode=drill&lang=en#sel=source|dobrogea-wind|cams` sau `#sel=corr|constanta-terminal|gnss_interference`. Fiecare panou al paginii (hartă, cronologie, alerte, înregistrări) se restrânge și se redeschide din săgeata lui; alegerea rămâne în browser.

Trecerea cu mouse-ul peste un rând aprinde marcajul lui pe hartă și banda lui în cronologie, și invers.

**Corelarea între surse (incidente).** Valoarea mai multor straturi apare când se degradează împreună (Novorossiysk 2017: fiecare receptor spunea „safe”, iar luate separat sursele păreau normale). `correlate()` din `verdict.py` caută, pe fiecare loc, surse degradate în aceeași fereastră (implicit 30 min; `?window=60` în URL-ul API-ului o schimbă). Fiecare corelare apare în panoul locului, pe un rând, în culoarea celei mai grave surse implicate: titlul, încrederea, sursele cu ora de când sunt degradate (fiecare colorată după starea ei de acum, deci o sursă revenită la ok apare verde) și butonul spre panoul incidentului, cu explicația, motivele și planul. Regulile:

- Se iau evenimentele locului și cele globale (fără `site`), ca la verdict. Surse degradate la locuri diferite nu se corelează.
- O sursă e degradată dacă are în fereastră un `alert` sau `warning`, ori un `unknown` venit după un `ok` al aceluiași șir în fereastră. Un `unknown` de la pornire nu contează.
- `maritime` e date întârziate (GFW publică trecerea Sentinel-1 la 3–5 zile): contează dacă ultima trecere a locului e `warning` și e mai nouă decât limita ei de vechime (7 zile).
- **Probable GNSS interference at <loc>:** cel puțin 2 surse independente din {`galileo`, `egnos`, `maritime`} degradate. Plan: `plan:gnss-interference`.
- **Possible field compromise at <loc>:** `kineis` și `cams` amândouă `alert` sau `warning` la același loc (mesaj respins plus senzor neplauzibil). Plan: `plan:kineis`.
- Încrederea: 2 surse = medie, 3 sau mai multe = ridicată.
- Corelarea **nu schimbă verdictul pe loc** (e deja cel mai grav). Îl explică și îl ridică la nivel de incident.

**Limba.** Comutatorul EN / RO schimbă toate textele (dicționarul din `i18n.py`, cu aceleași chei în ambele limbi; testele verifică și cheile folosite în `web/app.js`) și fișa verdictului exportată. Motivele evenimentelor: în EN se afișează `details.reason_en` dacă există, altfel `reason`; în RO, `reason`. Pașii de răspuns vin din `docs/response-plan.en.md` în EN și din `docs/response-plan.md` în RO; o secțiune lipsă în engleză cade pe cea în română.

**Securitate.** Tot ce vine din evenimente trece prin `esc()` înainte de DOM. Pagina nu încarcă scripturi din afară (Content-Security-Policy: `script-src 'self'`); din rețea vin doar dalele hărții. Fără rețea, harta rămâne fără fundal, restul merge.

## API

- `GET /api/state?mode=live|drill|mock&lang=en|ro&window=30`: tot ce desenează pagina (locurile cu sursele, corelările, alertele active, planurile pe cheie, ultimele 2000 de evenimente, navele, liniile ignorate, textele i18n).
- `GET /api/sheet?mode=…&lang=…&site=constanta-terminal&fmt=md|json`: fișa verdictului, ca fișier.

Pagina cere `/api/state` la fiecare 5 s. Dacă serverul nu răspunde, păstrează ultima stare și spune de când.

## Ce citește

- Implicit `data/events/*.jsonl` (formatul din `contracts/README.md`), sau `data/events-drill/` (exercițiul) ori `dashboard/mock/`, din comutatorul de mod sau din `run.sh`.
- `dashboard/mock/` are evenimente simulate pentru toate sursele, cu toate statusurile, plus câteva linii invalide puse intenționat, ca să se vadă că sunt ignorate.
- Fișierele se recitesc la fiecare cerere, deci liniile noi apar fără reîncărcarea paginii.

## Reguli de afișare

- Starea unei surse e statusul ultimului ei eveniment. O sursă fără evenimente e `unknown`, niciodată `ok`.
- O sursă al cărei ultim eveniment e mai vechi decât limita ei devine `unknown` (activ implicit pe datele live): galileo 2 min, kineis 15 min, cams 15 min, copernicus 24 h, egnos 5 min, maritime 7 zile (GFW publică trecerile cu 3–5 zile întârziere). Afară, la trecerile satelitului, kineis și cams au nevoie de o limită mai mare (aproximativ 2 × intervalul dintre treceri): `TRUESIGNAL_STALE_MIN="kineis=200,cams=200" ./dashboard/run.sh`. 0 oprește limita pentru o sursă.
- O redare dintr-o înregistrare (de exemplu `galileo/run_osnma.py sbf`) are ora înregistrării, deci apare `unknown` (vechi) pe datele live. Pentru demo se oprește limita sursei respective cu `TRUESIGNAL_STALE_MIN="galileo=0"` (sau din bara laterală a rezervei Streamlit).
- Pe datele live, o linie cu `time` mai târziu de acum + 5 min e respinsă și apare în „Ignored lines”: altfel ar rămâne mereu „ultimul” eveniment și ar ascunde alertele de după.
- În modul mock, „acum” este ceasul demo (ultimul eveniment din `dashboard/mock/`), iar limitele de vechime sunt oprite implicit.
- `reason` se afișează ca text simplu, fără Markdown, pentru că vine din fișiere pe care le poate scrie oricine are acces local.
- **Verdictul pe loc** (`verdict.py`): pentru fiecare loc și sursă se iau separat ultimul eveniment al locului și ultimul eveniment global (fără `site`), fiecare cu limita lui de vechime; starea sursei e cea mai gravă dintre ele, iar verdictul locului e cea mai gravă dintre surse: `alert` > `warning` > `unknown` > `ok`. Un `ok` global nu ascunde o alertă a locului. Sursele monitorizate pe loc: terminalul `galileo`, `copernicus`, `maritime`; parcul eolian `galileo`, `copernicus`, `kineis`, `cams`. O sursă monitorizată fără evenimente e `unknown`. Una nemonitorizată intră în verdict doar dacă are evenimente pentru loc. `egnos` e intenționat nemonitorizată implicit: datele ei sunt simulate până la aprobarea EDAS și augmentează doar GPS. Ca sursă obligatorie, ar face terminalul `unknown` ori de câte ori monitorul EGNOS nu rulează. Cu evenimente pentru loc sau globale, intră în verdict ca orice sursă (în exercițiu, la terminal).
- Starea generală e cea mai gravă dintre verdictele locurilor afișate.
- Pentru fiecare sursă care nu e `ok` pe locurile afișate, secțiunea „Active alerts and response plan” arată pașii din `docs/response-plan.md` (secțiunile marcate `<!-- plan:... -->`, citite de `plan.py`), câte un panou pe plan, fără duplicate.
- **Fișa verdictului** (butoanele de sub fiecare loc, servite de `/api/sheet`, Markdown sau JSON): verdictul, regula, ce surse, ce stare, de când, local sau global, ce e simulat, dovezile din `details` cu fișierul și linia, ce nu știm despre fiecare sursă, pașii de răspuns și un loc pentru decizia omului. E o ciornă de dovezi pentru audit, nu conformitate NIS2.
- Pe exercițiu, „acum” e ceasul exercițiului (ultimul eveniment din `data/events-drill/`), iar limitele de vechime rămân pornite.
- O linie cu `site` necunoscut e ignorată, nu tratată ca globală.
- `maritime` (nave fără AIS): pe hartă, punctele mov sunt navele fără AIS de la ultima trecere Sentinel-1 (centre de celule de 1 km). Sursa dă cel mult `warning`, cu pașii din `plan:maritime-warning`: verificare cu VTS sau căpitănia portului, fără escaladare automată. Atribuirea „Powered by Global Fishing Watch” apare sub tabelul terminalului, sub hartă și în fișa verdictului.
- Evenimentele cu `details.simulated: true` sunt marcate cu eticheta „Simulated” pe rânduri, în incidente, în tooltip și în panoul de detalii, cu triunghi în cronologie și cu marcaj pătrat pe hartă. (Ascunderea lor există doar în rezerva Streamlit.)
- Liniile invalide nu opresc aplicația. Apar în „Ignored lines” cu fișierul, linia și motivul.
- Pe hartă, fiecare sursă a unui loc apare ca punct în jurul cercului locului, colorat după starea ei acolo; o sursă al cărei eveniment are alt loc apare la coordonatele lui. Evenimentele fără lat/lon (de exemplu Galileo global) intră în verdict, dar nu apar pe hartă. Harta de fundal se încarcă de pe internet.

## Fișiere

- `server.py`: serverul (biblioteca standard, plus pandas, deja instalat): pagina din `web/`, `/api/state` și `/api/sheet`. Doar `127.0.0.1`.
- `web/index.html`, `web/style.css`, `web/app.js`: pagina, fără framework, fără pas de build, fără biblioteci externe (harta e desenată de `app.js` din dale).
- `i18n.py`: textele în engleză și română și `event_reason()` (motivul în limba aleasă).
- `verdict.py`: verdictul pe loc, locurile (`SITE_INFO`), limitele de vechime implicite, corelarea între surse (`correlate`) și fișa verdictului.
- `events.py`: citirea și validarea liniilor.
- `plan.py`: pașii din `docs/response-plan.md` (RO) și `docs/response-plan.en.md` (EN), cu fallback pe română.
- `test_verdict.py`: teste (`cd dashboard && .venv/bin/python -m unittest test_verdict.py`).
- `run.sh`: pornirea, cu crearea mediului la nevoie; `streamlit` ca prim argument pornește rezerva.
- `app.py`, `style.css`, `.streamlit/config.toml`: rezerva Streamlit.
- `mock/`: date de probă (motivele valide au și `details.reason_en`).
- `docs/screenshots/`: `html-*` sunt pagina nouă: drill la sfârșitul exercițiului (1920×1080, 1440×900, 390×844, pagina întreagă, EN și RO), panoul de detalii al unei surse și al incidentului, mock (EN și RO) și live. `before-*` și `after-*` sunt interfața Streamlit, înainte și după restilizarea ei.
- `PRODUCT.md`, `.impeccable/`: contextul de design (machetele celor trei direcții, direcția aleasă).
