# Dashboard TrueSignal

Dashboard Streamlit pentru sursele din contract (`galileo`, `copernicus`, `kineis`, `cams`, plus extra `egnos` și `maritime`, adică nave fără AIS din Sentinel-1 prin Global Fishing Watch): **verdictul pe fiecare loc** (`constanta-terminal`, `dobrogea-wind`), filtrul pe loc, starea fiecărei surse, cronologia, lumina senzorului Kineis, alertele active cu pașii de răspuns din `docs/response-plan.md`, harta cu cele două locuri, fișa verdictului exportabilă și liniile ignorate.

![Dashboard-ul pe exercițiul de criză](docs/screenshots/after-drill-1280x720.png)

## Aspect

Temă întunecată de consolă de operațiuni, fără emoji. Capturi înainte și după, în toate cele trei moduri, la 1440 px (pagina întreagă) și la 1280×720 (proiector): [`docs/screenshots/`](docs/screenshots/).

Pagina, de sus în jos:

1. **Bara de sus:** TrueSignal, „Integrity monitor”, ceasul (UTC pe live, ceasul exercițiului sau ceasul demo altfel), folderul cu date, numărul de evenimente și de fișiere, reîmprospătarea, starea generală ca pastilă, comutatorul de mod **Live / Drill / Mock** (același cu cel din bara laterală, ca demo-ul să nu depindă de ea) și comutatorul de limbă **EN / RO** (implicit EN). Sub 1400 px lățime, reîmprospătarea și nota se ascund, ca să rămână loc pentru ceas, date și verdict. Modul și limba stau în URL (`?mode=drill&lang=ro`), deci rămân la reîmprospătare.
2. **Site verdict:** câte un card pe loc, cu bandă colorată în stânga, verdictul ca pastilă, „Sources live” și un tabel compact: status, sursa cu motivul pe scurt (textul întreg la trecerea cu mouse-ul), vechimea ultimului eveniment, de când e în starea curentă și dacă starea vine din evenimentul locului sau din cel global. Sub tabel, „Details” deschide panoul de detalii al unei surse. Dedesubt, exportul fișei verdictului (`.md`, `.json`), în limba aleasă.
3. **Map:** pydeck pe baza CARTO dark-matter (fără token), cu locurile, ultimul eveniment pe sursă și navele fără AIS. Zoom-ul inițial cuprinde locurile și navele, cu margine. Numele locurilor stau sub hartă („Sites, north to south”, cu verdictul) și în tooltip, nu pe hartă. Tooltip-ul e un card de cel mult 340 px, pe mai multe rânduri: sursa și statusul, locul și ora, motivul (până la 4 rânduri), apoi numărul de nave fără AIS și eticheta „Simulated”. Se deschide spre interiorul paginii și nu e tăiat de marginea hărții, nici în fullscreen.
4. **Timeline:** o bandă pe sursă, puncte colorate după status (cerc real, triunghi simulat), linia „now” și o fereastră de 1 h, 6 h (implicit), 24 h sau toate evenimentele. Axa începe la primul eveniment din fereastră. O bandă fără evenimente în fereastră spune cât de vechi e ultimul ei eveniment (de exemplu trecerea GFW de acum 3 zile din exercițiu). Dedesubt, lumina senzorului Kineis, într-un panou.
5. **Active alerts and response plan:** sursele care nu sunt `ok` acum pe locurile afișate (alert, warning, unknown), într-un tabel cu rânduri selectabile, iar pașii de răspuns în panouri închise, câte unul pe plan afișat: sursele cu același plan (de exemplu `unknown`) stau într-un singur panou, cu titlul care listează sursele și locurile afectate.
6. **Records:** evenimentele de alertă și avertizare și toate evenimentele (rânduri selectabile), plus liniile ignorate, fiecare într-un panou.

**Corelarea între surse (incidente).** Valoarea mai multor straturi apare când se degradează împreună (Novorossiysk 2017: fiecare receptor spunea „safe”, iar luate separat sursele păreau normale). `correlate()` din `verdict.py` caută, pe fiecare loc afișat, surse degradate în aceeași fereastră (implicit 30 min, se schimbă din „Settings”). Fiecare corelare apare ca un banner sub bara de sus, cu bandă în stânga (roșie la încredere ridicată, chihlimbar la medie): titlul, sursele ca pastile cu ora de când sunt degradate, fereastra, iar într-un panou motivele și planul de răspuns. Fără corelări nu apare nimic. Regulile:

- Se iau evenimentele locului și cele globale (fără `site`), ca la verdict. Surse degradate la locuri diferite nu se corelează.
- O sursă e degradată dacă are în fereastră un `alert` sau `warning`, ori un `unknown` venit după un `ok` al aceluiași șir în fereastră. Un `unknown` de la pornire nu contează.
- `maritime` e date întârziate (GFW publică trecerea Sentinel-1 la 3–5 zile): contează dacă ultima trecere a locului e `warning` și e mai nouă decât limita ei de vechime (7 zile).
- **Probable GNSS interference at <loc>:** cel puțin 2 surse independente din {`galileo`, `egnos`, `maritime`} degradate. Plan: `plan:gnss-interference`.
- **Possible field compromise at <loc>:** `kineis` și `cams` amândouă `alert` sau `warning` la același loc (mesaj respins plus senzor neplauzibil). Plan: `plan:kineis`.
- Încrederea: 2 surse = medie, 3 sau mai multe = ridicată.
- Corelarea **nu schimbă verdictul pe loc** (e deja cel mai grav). Îl explică și îl ridică la nivel de incident.

**Panoul de detalii.** Un rând selectat în „Active alerts” sau în „Records”, ori o sursă aleasă din „Details” pe un card, deschide un singur panou, chiar sub locul de unde a venit: motivul complet în limba aleasă, sursa, locul, statusul, ora, de când e în starea asta, dacă starea vine din evenimentul locului sau din cel global, dacă e simulat, fișierul și linia, dovezile principale (`EVIDENCE_KEYS` din `verdict.py`), JSON-ul complet într-un panou și pașii de răspuns pentru tipul de alertă. Panoul rămâne deschis la reîmprospătare și se închide cu „Close”.

**Limba.** Comutatorul EN / RO schimbă toate textele dashboard-ului (dicționarul din `i18n.py`, cu aceleași chei în ambele limbi, verificate de teste) și fișa verdictului exportată. Alegerea stă în URL (`?lang=ro`), deci rămâne la reîmprospătare. Motivele evenimentelor: în EN se afișează `details.reason_en` dacă există, altfel `reason`; în RO, `reason`. Pașii de răspuns vin din `docs/response-plan.en.md` în EN și din `docs/response-plan.md` în RO (textul de referință). O secțiune care lipsește din versiunea în engleză cade pe cea în română; testele verifică faptul că ambele fișiere au aceleași ID-uri de plan.

Statusurile au aceleași culori peste tot (ok verde, warning chihlimbar, alert roșu, unknown gri, cu cerc gol), iar textul statusului apare mereu lângă culoare. Fonturile sunt Inter și JetBrains Mono din Google Fonts. Fără rețea rămân fonturile sistemului, iar harta de fundal nu se încarcă. Meniul Streamlit și butonul „Deploy” sunt ascunse (`client.toolbarMode` și `style.css`). Butonul care redeschide bara laterală rămâne vizibil, stilizat în tema consolei. Motivele liniilor ignorate (`events.py`) sunt în engleză în ambele limbi.

## Pornire

Din rădăcina repo-ului:

```bash
./dashboard/run.sh
```

Deschide <http://127.0.0.1:8501>. Serverul ascultă doar pe `127.0.0.1`, deci nu se vede din rețea (Wi-Fi-ul hackathonului). La prima rulare scriptul creează `dashboard/.venv` (Python 3.12, `uv`) și instalează `requirements.txt`.

Cu datele de probă selectate din start:

```bash
./dashboard/run.sh mock
```

Pe exercițiul de criză (`drill/run_drill.sh` scrie în `data/events-drill/`):

```bash
./dashboard/run.sh drill
```

Alte opțiuni Streamlit merg după, de exemplu `./dashboard/run.sh --server.port 8502`.

## Ce citește

- Implicit `data/events/*.jsonl` (formatul din `contracts/README.md`). Din bara laterală („Data source”: Live, Drill, Mock) se poate trece pe `data/events-drill/` (exercițiul) sau pe `dashboard/mock/`. Restul setărilor (reîmprospătarea, limitele de vechime, ascunderea datelor simulate) stau în panoul „Settings” din bara laterală.
- `dashboard/mock/` are evenimente simulate pentru toate sursele, cu toate statusurile, plus câteva linii invalide puse intenționat, ca să se vadă că sunt ignorate.
- Fișierele se recitesc la fiecare reîmprospătare (implicit la 5 s, se schimbă din „Settings”). Liniile noi apar fără reîncărcarea paginii.

## Reguli de afișare

- Starea unei surse e statusul ultimului ei eveniment. O sursă fără evenimente e `unknown`, niciodată `ok`.
- O sursă al cărei ultim eveniment e mai vechi decât limita ei devine `unknown` (activ implicit pe datele live): galileo 2 min, kineis 15 min, cams 15 min, copernicus 24 h, egnos 5 min, maritime 7 zile (GFW publică trecerile cu 3–5 zile întârziere). Afară, la trecerile satelitului, kineis și cams au nevoie de o limită mai mare (aproximativ 2 × intervalul dintre treceri): din bara laterală sau cu `TRUESIGNAL_STALE_MIN="kineis=200,cams=200" ./dashboard/run.sh`. 0 oprește limita pentru o sursă.
- O redare dintr-o înregistrare (de exemplu `galileo/run_osnma.py sbf`) are ora înregistrării, deci apare `unknown` (vechi) pe datele live. Pentru demo se oprește limita sursei respective din bara laterală.
- Pe datele live, o linie cu `time` mai târziu de acum + 5 min e respinsă și apare în „Ignored lines”: altfel ar rămâne mereu „ultimul” eveniment și ar ascunde alertele de după.
- În modul mock, „acum” este ceasul demo (ultimul eveniment din `dashboard/mock/`), iar limitele de vechime sunt oprite implicit.
- `reason` se afișează ca text simplu, fără Markdown, pentru că vine din fișiere pe care le poate scrie oricine are acces local.
- **Verdictul pe loc** (`verdict.py`): pentru fiecare loc și sursă se iau separat ultimul eveniment al locului și ultimul eveniment global (fără `site`), fiecare cu limita lui de vechime; starea sursei e cea mai gravă dintre ele, iar verdictul locului e cea mai gravă dintre surse: `alert` > `warning` > `unknown` > `ok`. Un `ok` global nu ascunde o alertă a locului. Sursele monitorizate pe loc: terminalul `galileo`, `copernicus`, `maritime`; parcul eolian `galileo`, `copernicus`, `kineis`, `cams`. O sursă monitorizată fără evenimente e `unknown`. Una nemonitorizată intră în verdict doar dacă are evenimente pentru loc. `egnos` e intenționat nemonitorizată implicit: datele ei sunt simulate până la aprobarea EDAS și augmentează doar GPS. Ca sursă obligatorie, ar face terminalul `unknown` ori de câte ori monitorul EGNOS nu rulează. Cu evenimente pentru loc sau globale, intră în verdict ca orice sursă (în exercițiu, la terminal).
- Starea generală e cea mai gravă dintre verdictele locurilor afișate.
- Filtrul „Site” arată un singur loc: verdictul lui, sursele lui (ale locului plus cele globale), cronologia și alertele lui.
- Pentru fiecare sursă care nu e `ok` pe locurile afișate, secțiunea „Active alerts and response plan” arată pașii din `docs/response-plan.md` (secțiunile marcate `<!-- plan:... -->`, citite de `plan.py`), în panouri care se deschid la click.
- **Fișa verdictului** (butoanele de sub fiecare loc, Markdown sau JSON): verdictul, regula, ce surse, ce stare, de când, local sau global, ce e simulat, dovezile din `details` cu fișierul și linia, ce nu știm despre fiecare sursă, pașii de răspuns și un loc pentru decizia omului. E o ciornă de dovezi pentru audit, nu conformitate NIS2.
- Pe exercițiu, „acum” e ceasul exercițiului (ultimul eveniment din `data/events-drill/`), iar limitele de vechime rămân pornite.
- O linie cu `site` necunoscut e ignorată, nu tratată ca globală.
- `maritime` (nave fără AIS): pe hartă, punctele mov sunt navele fără AIS de la ultima trecere Sentinel-1 (centre de celule de 1 km). Sursa dă cel mult `warning`, cu pașii din `plan:maritime-warning`: verificare cu VTS sau căpitănia portului, fără escaladare automată. Atribuirea „Powered by Global Fishing Watch” apare sub tabelul terminalului, pe hartă și în fișa verdictului.
- Evenimentele cu `details.simulated: true` sunt marcate cu eticheta „Simulated” în carduri și în lista alertelor active, cu triunghi în cronologie, într-o coloană în tabele și în tooltip pe hartă. Se pot ascunde din „Settings”.
- Liniile invalide nu opresc aplicația. Apar în „Ignored lines” cu fișierul, linia și motivul.
- Pe hartă apare cel mai recent eveniment pentru fiecare sursă și loc. Sursele din același loc sunt decalate puțin, ca să se vadă toate. Harta de fundal se încarcă de pe internet.

## Fișiere

- `app.py`: interfața.
- `i18n.py`: textele în engleză și română și `event_reason()` (motivul în limba aleasă).
- `style.css` și `.streamlit/config.toml`: tema (culori, fonturi, componentele HTML ale paginii). Paleta e aceeași în ambele.
- `docs/screenshots/`: capturi înainte și după restilizare (`before-*`, `after-*`), pentru fiecare mod, plus drill în română (`*-ro.png`), tooltip-ul hărții (`after-drill-map-tooltip.png`) și panoul de detalii (`after-drill-details-1440.png`).
- `events.py`: citirea și validarea liniilor.
- `verdict.py`: verdictul pe loc, locurile (`SITE_INFO`), limitele de vechime implicite, corelarea între surse (`correlate`) și fișa verdictului.
- `plan.py`: citește pașii din `docs/response-plan.md` (RO) și `docs/response-plan.en.md` (EN), cu fallback pe română.
- `test_verdict.py`: teste (`cd dashboard && .venv/bin/python -m unittest test_verdict.py`).
- `run.sh`: pornirea, cu crearea mediului la nevoie.
- `mock/`: date de probă (motivele valide au și `details.reason_en`).
