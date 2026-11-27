# COP: integritatea unui produs Copernicus

Verifică dacă un produs Sentinel descărcat din Copernicus Data Space Ecosystem (CDSE) e identic cu ce a publicat ESA. Rezultatul e un eveniment în `data/events/copernicus.jsonl`, după contractul din `HANDOFF.md` §3.

## Pornire

```bash
uv venv --python 3.12 copernicus/.venv
uv pip install --python copernicus/.venv/bin/python -r copernicus/requirements.txt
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
- `ok`: toate sumele corespund și semnătura e validă.
- `alert`: o sumă diferă, lipsește un fișier, semnătura nu se verifică, sau catalogul și urma semnată nu sunt de acord.
- `unknown`: metadatele nu pot fi luate, lipsește urma CREATE sau lista de fișiere. Niciodată `ok` din date incomplete.

`tamper` face o copie în care schimbă un bit dintr-un octet, la mijlocul benzii B04 (`--band` pentru alta), și rescrie arhiva corect (CRC recalculat). Arhiva se deschide normal, dar imaginea e falsificată.

`lat` și `lon` din eveniment sunt centrul amprentei produsului (`GeoFootprint`), nu poziția noastră.

## Limite

- **Lanțul certificatului nu e verificat** până la o rădăcină de încredere. Verificăm semnătura, perioada de valabilitate și numele din certificat. Cine controlează răspunsul Trace (de exemplu un MITM fără TLS valid) ar putea pune alt certificat cu același CN. Protecția reală vine din HTTPS spre `trace.dataspace.copernicus.eu`.
- Încrederea e în CDSE: dacă produsul e alterat înainte de înregistrarea urmei CREATE, nu vedem.
- Dacă rețeaua cade, `verify` folosește metadatele salvate anterior în `downloads/*.meta.json` și o spune în `details.metadata_source`. Cache-ul e local și nu e protejat; doar semnătura urmei, reverificată la fiecare rulare, îl face greu de falsificat.
- Testat doar pe produse Sentinel-2 L1C `.SAFE.zip`. Sentinel-5P (`.nc`) și produsele `.SEN3` au alte nume în Trace; netestate.
- Tokenul Keycloak expiră în 10 minute. Descărcarea unui produs mare poate depăși asta (aici, 3,4 MB, nu e cazul).
- Redirectul de descărcare păstrează antetul `Authorization` (echivalentul `curl --location-trusted`), doar spre domenii `*.dataspace.copernicus.eu`.
