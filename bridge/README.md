# Bridge: decodorul mesajelor Kineis

`decoder.py` primește mesajul de 23 de octeți (hex), verifică semnătura HMAC și contorul, apoi scrie un eveniment în `data/events/kineis.jsonl`, după [contracts/README.md](../contracts/README.md).

| Mesaj | Rezultat |
| --- | --- |
| semnătură corectă, contor nou | `ok`, „HMAC valid, contor nou” |
| semnătură corectă, dar senzor care nu răspunde sau eșec OSNMA raportat | `warning` |
| orice octet modificat sau cheie greșită | `alert`, „HMAC invalid”; de la 5 pe oră, și „posibilă sondare” |
| contor deja văzut sau mai mic | `alert`, „repetat” |
| exact ultimul mesaj acceptat, primit iar în 10 minute (de exemplu prin doi sateliți) | ignorat, fără eveniment |
| lungime sau hex greșit, versiune necunoscută | `alert` |

Un mesaj respins nu avansează contorul. Evenimentele respinse au `"verified": false` în `details`, iar valorile din ele nu sunt de încredere. **CAMS trebuie să folosească doar evenimentele `kineis` cu `status` `ok`.**

## Configurare

În `.env` din rădăcina repo-ului:

```text
KINEIS_HMAC_KEY=...   # creat de python3 bridge/make_key.py; nu îl scrie de mână
DEVICE_LAT=44.43
DEVICE_LON=26.10
DEVICE_SITE=dobrogea-wind   # opțional: locul monitorizat, câmpul `site` din contract
```

Doar biblioteca standard Python. Pentru citirea de pe USB, o dată: `uv venv bridge/.venv && uv pip install --python bridge/.venv/bin/python -r bridge/requirements.txt` (pyserial). Apoi modul `serial` se rulează cu `bridge/.venv/bin/python`.

## Rulare

```bash
python3 bridge/decoder.py hex 0A0B...                     # un mesaj
python3 bridge/decoder.py serial /dev/cu.usbserial-XXXX   # ce trimite placa pe USB
python3 bridge/simulate.py demo | python3 bridge/decoder.py stdin --state data/bridge-state-sim.json
```

Simulările au starea lor (`bridge-state-sim.json`), ca să nu atingă contorul plăcii reale.

Pentru exercițiul de criză (drill), lanțul real până în `data/events/kineis.jsonl`, pe locul parcului eolian:

```bash
python3 bridge/simulate.py demo | python3 bridge/decoder.py stdin --state data/bridge-state-sim.json --site dobrogea-wind
```

Scrie 4 `ok` și 2 `alert` (unul modificat, unul repetat), marcate `simulated`. Se poate rula de mai multe ori: simulatorul continuă contorul din `bridge-state-sim.json`.
`simulate.py demo --start 2026-11-28T10:00:00Z` fixează ora primului mesaj, apoi câte un mesaj la 10 minute.

## Citirea automată de pe platformă (Verhaert Connect)

Convertorul ABCL de pe platformă pune toți cei 23 de octeți în valoarea `raw` (tip `hexstring`). `att_source.py` citește valoarea prin API, la fiecare 20 de secunde, și o trimite în decodor. Fiecare mesaj intră o singură dată, chiar după o repornire (`data/bridge-att-seen.json`).

În `.env` (secrete, nu în git sau chat):

```text
ATT_DEVICE_ID=...   # din adresa paginii dispozitivului: .../device/<ID>
ATT_TOKEN=...       # DEVICE SETTINGS > Authentication > Device Token
ATT_API_URL=https://verhaert.allthingstalk.io   # spațiul Verhaert; adresa implicită api.allthingstalk.io dă 403
```

```bash
python3 bridge/decoder.py att --site dobrogea-wind          # rulează continuu
python3 bridge/decoder.py att --once --site dobrogea-wind   # o singură citire
```

Ora evenimentului e ora la care platforma a primit mesajul. Nu e semnată, deci evenimentul are `time_unsigned: true`. Verificat pe platforma reală (28.11, fără mesaje încă): tokenul de dispozitiv și adresa `verhaert.allthingstalk.io` merg, iar dispozitivul are toate valorile, inclusiv `raw` (String). Netestat: un mesaj real venit prin satelit.

## Starea și cheia

- Starea (`data/bridge-state.json`) ține ultimul contor acceptat și amprenta cheii, nu cheia.
- **Stare coruptă: decodorul se oprește cu eroare.** Nu pornește de la zero, pentru că ar accepta din nou mesaje vechi.
- Nu există resetare manuală. Dacă trebuie repornit contorul (EEPROM șters, stare coruptă, kit predat): `python3 bridge/make_key.py --rotate`, reprogramezi placa, ștergi fișierul de stare. Decodorul vede cheia nouă, iar mesajele capturate cu cheia veche sunt respinse de HMAC.
- Ora din intrarea JSON nu e semnată (placa nu are ceas). Evenimentul are atunci `"time_unsigned": true`. Un mesaj reținut și livrat mai târziu e acceptat dacă niciun mesaj mai nou nu a ajuns înaintea lui. E o limită cunoscută.

`simulate.py demo` dă 3 mesaje bune, unul modificat, unul repetat și încă unul bun: 4 `ok` și 2 `alert`, toate marcate `simulated`.
`simulate.py day --covered 11:00-13:00` dă o zi de mesaje cu senzorul acoperit la prânz, pentru testul CAMS.

## Teste

```bash
python3 -m unittest bridge/test_bridge.py -v
```

Testele verifică respingerea fiecărui octet modificat, a repetărilor (și după repornirea decodorului), a cheii greșite și a formatului greșit. Compilează și codul C de pe placă pe Mac și verifică că dă exact aceiași octeți ca Python-ul, plus vectorii RFC 4231 pentru HMAC-SHA256.

## Încă nu e făcut

- Citirea directă de pe platforma Verhaert (MQTT). Până atunci, `RAW_DATA` se copiază din platformă în `decoder.py hex`. Trebuie aflat pe Discord cum se abonează un client la mesajele brute.
