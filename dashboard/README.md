# Dashboard TrueSignal

Dashboard Streamlit pentru cele patru surse din contract (`galileo`, `copernicus`, `kineis`, `cams`): starea fiecărei surse, starea generală, cronologia evenimentelor, lumina senzorului Kineis, lista alertelor, harta și liniile ignorate.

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

Alte opțiuni Streamlit merg după, de exemplu `./dashboard/run.sh --server.port 8502`.

## Ce citește

- Implicit `data/events/*.jsonl` (formatul din `contracts/README.md`). Din bara laterală se poate trece pe `dashboard/mock/`.
- `dashboard/mock/` are evenimente simulate pentru toate sursele, cu toate statusurile, plus câteva linii invalide puse intenționat, ca să se vadă că sunt ignorate.
- Fișierele se recitesc la fiecare reîmprospătare (implicit la 5 s, se schimbă din bara laterală). Liniile noi apar fără reîncărcarea paginii.

## Reguli de afișare

- Starea unei surse e statusul ultimului ei eveniment. O sursă fără evenimente e `unknown`, niciodată `ok`.
- O sursă al cărei ultim eveniment e mai vechi decât limita ei devine `unknown` (activ implicit pe datele live): galileo 2 min, kineis 15 min, cams 15 min, copernicus 24 h. Afară, la trecerile satelitului, kineis și cams au nevoie de o limită mai mare (aproximativ 2 × intervalul dintre treceri): din bara laterală sau cu `TRUESIGNAL_STALE_MIN="kineis=200,cams=200" ./dashboard/run.sh`. 0 oprește limita pentru o sursă.
- O redare dintr-o înregistrare (de exemplu `galileo/run_osnma.py sbf`) are ora înregistrării, deci apare `unknown` (vechi) pe datele live. Pentru demo se oprește limita sursei respective din bara laterală.
- Pe datele live, o linie cu `time` mai târziu de acum + 5 min e respinsă și apare în „Ignored lines”: altfel ar rămâne mereu „ultimul” eveniment și ar ascunde alertele de după.
- În modul mock, „acum” este ceasul demo (ultimul eveniment din `dashboard/mock/`), iar limitele de vechime sunt oprite implicit.
- `reason` se afișează ca text simplu, fără Markdown, pentru că vine din fișiere pe care le poate scrie oricine are acces local.
- Starea generală e cea mai gravă: `alert` > `warning` > `unknown` > `ok`.
- Evenimentele cu `details.simulated: true` sunt marcate 🧪 SIMULATED pe carduri, triunghi în cronologie, coloană în tabele și pe hartă. Se pot ascunde din bara laterală.
- Liniile invalide nu opresc aplicația. Apar în „Ignored lines” cu fișierul, linia și motivul.
- Pe hartă apare cel mai recent eveniment pentru fiecare sursă și loc. Sursele din același loc sunt decalate puțin, ca să se vadă toate. Harta de fundal se încarcă de pe internet.

## Fișiere

- `app.py`: interfața.
- `events.py`: citirea și validarea liniilor.
- `run.sh`: pornirea, cu crearea mediului la nevoie.
- `mock/`: date de probă.
