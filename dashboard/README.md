# Dashboard TrueSignal

Dashboard Streamlit pentru sursele din contract (`galileo`, `copernicus`, `kineis`, `cams`, plus extra `egnos` și `maritime`, adică nave fără AIS din Sentinel-1 prin Global Fishing Watch): **verdictul pe fiecare loc** (`constanta-terminal`, `dobrogea-wind`), filtrul pe loc, starea fiecărei surse, cronologia, lumina senzorului Kineis, alertele cu pașii de răspuns din `docs/response-plan.md`, harta cu cele două locuri, fișa verdictului exportabilă și liniile ignorate.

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

- Implicit `data/events/*.jsonl` (formatul din `contracts/README.md`). Din bara laterală se poate trece pe `data/events-drill/` (exercițiul) sau pe `dashboard/mock/`.
- `dashboard/mock/` are evenimente simulate pentru toate sursele, cu toate statusurile, plus câteva linii invalide puse intenționat, ca să se vadă că sunt ignorate.
- Fișierele se recitesc la fiecare reîmprospătare (implicit la 5 s, se schimbă din bara laterală). Liniile noi apar fără reîncărcarea paginii.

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
- Lângă fiecare sursă care nu e `ok` și sub lista de alerte apar pașii din `docs/response-plan.md` (secțiunile marcate `<!-- plan:... -->`, citite de `plan.py`).
- **Fișa verdictului** (butoanele de sub fiecare loc, Markdown sau JSON): verdictul, regula, ce surse, ce stare, de când, local sau global, ce e simulat, dovezile din `details` cu fișierul și linia, ce nu știm despre fiecare sursă, pașii de răspuns și un loc pentru decizia omului. E o ciornă de dovezi pentru audit, nu conformitate NIS2.
- Pe exercițiu, „acum” e ceasul exercițiului (ultimul eveniment din `data/events-drill/`), iar limitele de vechime rămân pornite.
- O linie cu `site` necunoscut e ignorată, nu tratată ca globală.
- `maritime` (nave fără AIS): pe hartă, punctele mov sunt navele fără AIS de la ultima trecere Sentinel-1 (centre de celule de 1 km). Sursa dă cel mult `warning`, cu pașii din `plan:maritime-warning`: verificare cu VTS sau căpitănia portului, fără escaladare automată. Atribuirea „Powered by Global Fishing Watch” apare pe cardul sursei, sub verdictul terminalului, pe hartă și în fișa verdictului.
- Evenimentele cu `details.simulated: true` sunt marcate 🧪 SIMULATED pe carduri, triunghi în cronologie, coloană în tabele și pe hartă. Se pot ascunde din bara laterală.
- Liniile invalide nu opresc aplicația. Apar în „Ignored lines” cu fișierul, linia și motivul.
- Pe hartă apare cel mai recent eveniment pentru fiecare sursă și loc. Sursele din același loc sunt decalate puțin, ca să se vadă toate. Harta de fundal se încarcă de pe internet.

## Fișiere

- `app.py`: interfața.
- `events.py`: citirea și validarea liniilor.
- `verdict.py`: verdictul pe loc, locurile (`SITE_INFO`), limitele de vechime implicite și fișa verdictului.
- `plan.py`: citește pașii din `docs/response-plan.md`.
- `test_verdict.py`: teste (`cd dashboard && .venv/bin/python -m unittest test_verdict.py`).
- `run.sh`: pornirea, cu crearea mediului la nevoie.
- `mock/`: date de probă.
