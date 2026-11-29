# COP: integritatea unui produs Copernicus

Verifică dacă un produs Sentinel descărcat din Copernicus Data Space Ecosystem (CDSE) e identic cu ce a publicat ESA. Rezultatul e un eveniment în `data/events/copernicus.jsonl`, după contractul din `contracts/README.md`.

## Pornire

```bash
uv venv --python 3.12 copernicus/.venv
uv pip install --python copernicus/.venv/bin/python --require-hashes -r copernicus/requirements.txt
```

Datele de acces stau în `.env` din **rădăcina repo-ului** (ignorat de git), cu `CDSE_USERNAME` și `CDSE_PASSWORD`. Contul se creează pe <https://dataspace.copernicus.eu>. Variabilele pot veni și direct din mediu. Fără ele, `download` se oprește cu o eroare clară. `meta` și `verify` nu au nevoie de cont.

### Produsul peste portul Constanța

Sentinel-2A L1C, tile **T35TPJ**, achiziție 24 noiembrie 2026, 09:02 UTC, orbita R007. Nori: 5,9 % pe tot tile-ul, iar portul e senin pe previzualizarea din catalog. Arhiva are **673 281 058 octeți** (673 MB), cu 18 fișiere în urma semnată.

```bash
P=S2A_MSIL1C_20261124T090221_N0513_R007_T35TPJ_20261124T110208
copernicus/.venv/bin/python copernicus/cop_verify.py download $P
copernicus/.venv/bin/python copernicus/cop_verify.py tamper copernicus/downloads/$P.SAFE.zip
copernicus/.venv/bin/python copernicus/cop_verify.py verify copernicus/downloads/$P.SAFE.zip           # ok
copernicus/.venv/bin/python copernicus/cop_verify.py verify copernicus/downloads/$P.tampered.SAFE.zip  # alert
```

Cere circa 1,4 GB liberi (originalul și copia modificată).

Măsurat pe 28 noiembrie 2026, pe un Mac cu Apple M2:

| Pas | Durată | Rezultat |
| --- | --- | --- |
| `download` | 113 s (circa 6 MB/s, depinde de rețea) | mărimea e cea din catalog |
| `verify` pe original | 2,4 s | `ok`: MD5 și BLAKE3 din catalog, semnătura urmei (cheia fixată), 18 fișiere |
| `tamper` | 0,6 s (memorie maximă circa 640 MB) | un octet schimbat în banda B04 |
| `verify` pe copie | 3,2 s | `alert`: arhiva diferă de catalog și de urma semnată; `..._B04.jp2` modificat |

Duratele `verify` includ cererile anonime pentru metadate. Arhivele abia fuseseră scrise, deci erau probabil în cache-ul de disc; după repornire poate fi mai lent (nemăsurat). Cele două `verify` au rulat cu `--no-write`.

### Produsul mic (doar pentru teste rapide)

Sentinel-2 L1C de 3,4 MB, din altă zonă (tile T16DDJ, Antarctica): aceleași comenzi, cu `P=S2C_MSIL1C_20261101T151221_N0513_R139_T16DDJ_20261102T150522`. `drill/run_drill.sh` folosește acum T35TPJ (Constanța).

Alte comenzi: `search` (produse S2 L1C mici, recente), `meta NUME` (doar partea anonimă: catalog, urme și semnătura lor). `verify --no-write` nu scrie evenimentul. Codul de ieșire al `verify` e 0 doar pentru `ok`.

`download` scrie întâi `NAME.SAFE.part` și îl redenumește doar dacă are mărimea din catalog. La o întrerupere sau la 429/5xx reîncearcă de cel mult 3 ori, **de la zero**, cu token nou. Reluarea de la jumătate nu se poate: serverul răspunde `416 DAT-ZIP-116` („Range requests are not supported for multi-object downloads”) la orice `Range`, verificat pe 28 noiembrie 2026 pe ambele produse de mai sus.

Testele descărcării (fără rețea): `cd copernicus && .venv/bin/python -m unittest -v test_cop_verify`.

## Ce verifică

1. **Catalogul OData** (anonim): sumele `MD5` și `BLAKE3` din `Checksum`, calculate peste `.SAFE.zip` așa cum e descărcat, comparate cu sumele arhivei locale.
2. **Traceability** (anonim): din lista de urme se ia cea cu `event == "CREATE"`. Se verifică semnătura RSA-SHA256 (PKCS#1 v1.5) peste `signature.message`, cu certificatul din urmă, la fel ca [trace-cli](https://github.com/eu-cdse/trace-cli) (`signature.go`). În plus: certificatul era valid la momentul semnării și e emis pentru `trace.dataspace.copernicus.eu`. Se folosește doar conținutul semnat (`signature.message`), nu câmpurile nesemnate din urmă.
2b. **Conținutul semnat e al acestui produs:** `name` din mesajul semnat trebuie să fie `<produs>.SAFE.zip`, `event` `CREATE`, iar `size` mărimea arhivei locale. Altfel `alert` (o urmă validă a altui produs, cu arhiva lui, nu mai trece sub alt nume). Momentul semnării (`timestamp`, pentru validitatea certificatului) nu e în mesajul semnat: e luat din urmă, nesemnat.
3. **Fiecare fișier din SAFE**: BLAKE3 pentru fiecare fișier listat în `contents` din urma semnată, comparat cu fișierul din arhivă. Așa se vede exact ce bandă a fost modificată, chiar dacă atacatorul a refăcut corect arhiva ZIP.

Starea:
- `ok`: toate sumele corespund, semnătura e validă, cu cheia fixată, iar metadatele sunt luate online.
- `warning`: toate sumele corespund, dar metadatele vin din cache sau semnătura e făcută cu o cheie care nu e fixată.
- `alert`: o sumă diferă (față de catalog sau de urma semnată), lipsește un fișier, semnătura nu se verifică, sau catalogul și urma semnată nu sunt de acord.
- `unknown`: metadatele nu pot fi luate, lipsește urma CREATE sau lista de fișiere. Niciodată `ok` din date incomplete.

`tamper` face o copie în care schimbă un bit dintr-un octet, la mijlocul benzii B04 (`--band` pentru alta), și rescrie arhiva corect (CRC recalculat). Arhiva se deschide normal, dar imaginea e falsificată.

`lat` și `lon` din eveniment sunt centrul amprentei produsului (`GeoFootprint`), nu poziția noastră.

**`site`:** `constanta-terminal` dacă amprenta produsului acoperă terminalul (44,155° N, 28,640° E; `SITE_FOOTPRINT`), altfel evenimentul e global. `details.covers_site` spune rezultatul. T35TPJ acoperă terminalul; T16DDJ (Antarctica) nu.

**Intrări malformate:** o urmă stricată (câmp lipsă, base64 sau certificat ilizibil, mesaj semnat care nu e JSON) sau o arhivă care nu e ZIP dau `alert` cu motivul („urmă sau arhivă malformată”), nu un traceback. O arhivă care nu se poate citi (lipsă, permisiuni) dă `unknown`. Copiile făcute de `tamper` (`.tampered.` în nume) au `details.simulated: true`.

`details.reason_en` are același motiv ca `reason`, în engleză, construit din aceleași valori (pentru dashboard-ul în engleză); `reason` rămâne în română.

## Limite

- **Lanțul certificatului nu e verificat** până la o rădăcină de încredere (urma conține doar certificatul final). În locul lui, cheia publică a certificatului e **fixată** în `TRACE_KEY_PINS` din `cop_verify.py` (SHA-256 peste SubjectPublicKeyInfo). Un certificat autosemnat cu CN-ul corect și o urmă falsă dau cel mult `warning` („cheie necunoscută”), nu `ok`. Când CDSE schimbă certificatul (cel actual expiră pe 30 decembrie 2026), `verify` dă `warning`. Cheia nouă se adaugă după verificare manuală: `meta NAME` afișează hash-ul cheii.
- Încrederea e în CDSE: dacă produsul e alterat înainte de înregistrarea urmei CREATE, nu vedem.
- Dacă rețeaua cade, `verify` folosește metadatele salvate anterior în `downloads/*.meta.json` și o spune în `details.metadata_source`. Cache-ul e local și nu e protejat, deci un rezultat din cache e cel mult `warning`, niciodată `ok`.
- **Drill-ul folosește produsul de la Constanța** (T35TPJ, 673 MB; verificarea durează câteva secunde). Portul e pe
  tile-ul **T35TPJ**; T35TPK atinge doar marginea lui de nord (terminalul, nu și partea de sud). Parcul eolian din
  Dobrogea (44,58° N) e în afara tile-ului T35TPJ, deci evenimentul nu intră în verdictul lui.
- Se verifică **integritatea arhivei**, nu conținutul imaginii: nu detectăm nimic în port. `lat` și `lon` din
  eveniment sunt centrul tile-ului (43,74° N, 28,92° E, în mare), nu portul. Octetul modificat de `tamper` e la
  mijlocul fișierului B04, nu neapărat într-un loc anume din imagine.
- **Sumele recalculate de CDSE.** În septembrie 2025, CDSE a recalculat sumele de control din catalog pentru S1, S2 Baseline 500 și S3 OLCI L2 (<https://dataspace.copernicus.eu/node/2490>). O arhivă descărcată înainte de recalculare poate să nu se mai potrivească cu catalogul, deci `verify` ar da o alarmă falsă. Produsele de mai sus nu sunt afectate: sunt achiziționate în noiembrie 2026 și descărcate pe 27–28 noiembrie 2026. Pe arhivele vechi, o nepotrivire se reverifică descărcând produsul din nou, înainte să fie tratată ca atac.
- Testat doar pe produse Sentinel-2 L1C `.SAFE.zip`. Sentinel-5P (`.nc`) și produsele `.SEN3` au alte nume în Trace; netestate.
- Tokenul Keycloak expiră în 10 minute. Descărcarea de 673 MB a durat 113 s. Nu e testat ce face serverul cu o
  descărcare mai lungă de 10 minute (sub circa 1,2 MB/s). Dacă o taie, reîncercările pornesc de la zero și eșuează:
  atunci e nevoie de o rețea mai bună. Descărcați din timp; `verify` nu cere cont.
- Redirectul de descărcare păstrează antetul `Authorization` (echivalentul `curl --location-trusted`), doar pe `https` și doar spre `dataspace.copernicus.eu` sau subdomeniile lui.
