# COP: integritatea unui produs Copernicus

Verifică dacă un produs Sentinel descărcat din Copernicus Data Space Ecosystem (CDSE) e identic cu ce a publicat ESA. Rezultatul e un eveniment în `data/events/copernicus.jsonl`, după contractul din `HANDOFF.md` §3.

## Pornire

```bash
uv venv --python 3.12 copernicus/.venv
uv pip install --python copernicus/.venv/bin/python --require-hashes -r copernicus/requirements.txt
```

Datele de acces stau în `.env` din **rădăcina repo-ului** (ignorat de git), cu `CDSE_USERNAME` și `CDSE_PASSWORD`. Contul se creează pe <https://dataspace.copernicus.eu>. Variabilele pot veni și direct din mediu. Fără ele, `download` se oprește cu o eroare clară. `meta` și `verify` nu au nevoie de cont.

Demo complet (produs Sentinel-2 L1C de 3,4 MB):

```bash
P=S2C_MSIL1C_20261101T151221_N0513_R139_T16DDJ_20261102T150522
copernicus/.venv/bin/python copernicus/cop_verify.py download $P
copernicus/.venv/bin/python copernicus/cop_verify.py tamper copernicus/downloads/$P.SAFE.zip
copernicus/.venv/bin/python copernicus/cop_verify.py verify copernicus/downloads/$P.SAFE.zip           # ok
copernicus/.venv/bin/python copernicus/cop_verify.py verify copernicus/downloads/$P.tampered.SAFE.zip  # alert
```

Alte comenzi: `search` (produse S2 L1C mici, recente), `meta NUME` (doar partea anonimă: catalog, urme și semnătura lor). `verify --no-write` nu scrie evenimentul. Codul de ieșire al `verify` e 0 doar pentru `ok`.

## Ce verifică

1. **Catalogul OData** (anonim): sumele `MD5` și `BLAKE3` din `Checksum`, calculate peste `.SAFE.zip` așa cum e descărcat, comparate cu sumele arhivei locale.
2. **Traceability** (anonim): din lista de urme se ia cea cu `event == "CREATE"`. Se verifică semnătura RSA-SHA256 (PKCS#1 v1.5) peste `signature.message`, cu certificatul din urmă, la fel ca [trace-cli](https://github.com/eu-cdse/trace-cli) (`signature.go`). În plus: certificatul era valid la momentul semnării și e emis pentru `trace.dataspace.copernicus.eu`. Se folosește doar conținutul semnat (`signature.message`), nu câmpurile nesemnate din urmă.
3. **Fiecare fișier din SAFE**: BLAKE3 pentru fiecare fișier listat în `contents` din urma semnată, comparat cu fișierul din arhivă. Așa se vede exact ce bandă a fost modificată, chiar dacă atacatorul a refăcut corect arhiva ZIP.

Starea:
- `ok`: toate sumele corespund, semnătura e validă, cu cheia fixată, iar metadatele sunt luate online.
- `warning`: toate sumele corespund, dar metadatele vin din cache sau semnătura e făcută cu o cheie care nu e fixată.
- `alert`: o sumă diferă (față de catalog sau de urma semnată), lipsește un fișier, semnătura nu se verifică, sau catalogul și urma semnată nu sunt de acord.
- `unknown`: metadatele nu pot fi luate, lipsește urma CREATE sau lista de fișiere. Niciodată `ok` din date incomplete.

`tamper` face o copie în care schimbă un bit dintr-un octet, la mijlocul benzii B04 (`--band` pentru alta), și rescrie arhiva corect (CRC recalculat). Arhiva se deschide normal, dar imaginea e falsificată.

`lat` și `lon` din eveniment sunt centrul amprentei produsului (`GeoFootprint`), nu poziția noastră.

`details.reason_en` are același motiv ca `reason`, în engleză, construit din aceleași valori (pentru dashboard-ul în engleză); `reason` rămâne în română.

## Limite

- **Lanțul certificatului nu e verificat** până la o rădăcină de încredere (urma conține doar certificatul final). În locul lui, cheia publică a certificatului e **fixată** în `TRACE_KEY_PINS` din `cop_verify.py` (SHA-256 peste SubjectPublicKeyInfo). Un certificat autosemnat cu CN-ul corect și o urmă falsă dau cel mult `warning` („cheie necunoscută”), nu `ok`. Când CDSE schimbă certificatul (cel actual expiră pe 30 decembrie 2026), `verify` dă `warning`. Cheia nouă se adaugă după verificare manuală: `meta NAME` afișează hash-ul cheii.
- Încrederea e în CDSE: dacă produsul e alterat înainte de înregistrarea urmei CREATE, nu vedem.
- Dacă rețeaua cade, `verify` folosește metadatele salvate anterior în `downloads/*.meta.json` și o spune în `details.metadata_source`. Cache-ul e local și nu e protejat, deci un rezultat din cache e cel mult `warning`, niciodată `ok`.
- **Produsul demo nu e Constanța.** Tile-ul T16DDJ e ales pentru mărime (3,4 MB). Peste Constanța trec
  tile-urile **T35TPJ și T35TPK** (orbita relativă R007, ≈ 09:00 UTC, 10 achiziții în 30 de zile, verificat pe
  API pe 27 nov 2026). Un tile L1C de acolo are 610–790 MB, deci descărcarea durează mult mai mult și poate
  depăși tokenul de 10 minute. Verificarea pe T35TPJ e pentru după hackathon sau dacă rămâne timp
  (`docs/research/technical.md`, secțiunea 4).
- **Sumele recalculate de CDSE.** În septembrie 2025, CDSE a recalculat sumele de control din catalog pentru S1, S2 Baseline 500 și S3 OLCI L2 (<https://dataspace.copernicus.eu/node/2490>). O arhivă descărcată înainte de recalculare poate să nu se mai potrivească cu catalogul, deci `verify` ar da o alarmă falsă. Produsul demo nu e afectat: e achiziționat pe 1 noiembrie 2026 și descărcat pe 27 noiembrie 2026. Pe arhivele vechi, o nepotrivire se reverifică descărcând produsul din nou, înainte să fie tratată ca atac.
- Testat doar pe produse Sentinel-2 L1C `.SAFE.zip`. Sentinel-5P (`.nc`) și produsele `.SEN3` au alte nume în Trace; netestate.
- Tokenul Keycloak expiră în 10 minute. Descărcarea unui produs mare poate depăși asta (aici, 3,4 MB, nu e cazul).
- Redirectul de descărcare păstrează antetul `Authorization` (echivalentul `curl --location-trusted`), doar pe `https` și doar spre `dataspace.copernicus.eu` sau subdomeniile lui.
