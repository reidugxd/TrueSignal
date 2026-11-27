# Dashboard TrueSignal

Dashboard Streamlit pentru cele patru surse din contract (`galileo`, `copernicus`, `kineis`, `cams`): starea fiecărei surse, starea generală, cronologia evenimentelor, lumina senzorului Kineis, lista alertelor, harta și liniile ignorate.

## Pornire

Din rădăcina repo-ului:

```bash
./dashboard/run.sh
```

Deschide <http://localhost:8501>. La prima rulare scriptul creează `dashboard/.venv` (Python 3.12, `uv`) și instalează `requirements.txt`.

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
- Opțional, o sursă al cărei ultim eveniment e mai vechi de N minute devine `unknown` (bara laterală, 0 = dezactivat).
- Starea generală e cea mai gravă: `alert` > `warning` > `unknown` > `ok`.
- Evenimentele cu `details.simulated: true` sunt marcate 🧪 SIMULATED pe carduri, triunghi în cronologie, coloană în tabele și pe hartă. Se pot ascunde din bara laterală.
- Liniile invalide nu opresc aplicația. Apar în „Ignored lines” cu fișierul, linia și motivul.
- Pe hartă apare cel mai recent eveniment pentru fiecare sursă și loc. Sursele din același loc sunt decalate puțin, ca să se vadă toate. Harta de fundal se încarcă de pe internet.

## Fișiere

- `app.py`: interfața.
- `events.py`: citirea și validarea liniilor.
- `run.sh`: pornirea, cu crearea mediului la nevoie.
- `mock/`: date de probă.
