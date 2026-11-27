# Bridge: decodorul mesajelor Kineis

`decoder.py` primește mesajul de 23 de octeți (hex), verifică semnătura HMAC și contorul, apoi scrie un eveniment în `data/events/kineis.jsonl`, după [contracts/README.md](../contracts/README.md).

| Mesaj | Rezultat |
| --- | --- |
| semnătură corectă, contor nou | `ok`, „HMAC valid, contor nou” |
| semnătură corectă, dispozitivul raportează eșec OSNMA | `warning` |
| orice octet modificat sau cheie greșită | `alert`, „HMAC invalid” |
| contor deja văzut sau mai mic | `alert`, „repetat” |
| lungime sau hex greșit, versiune necunoscută | `alert` |

Un mesaj respins nu avansează contorul. Evenimentele respinse au `"verified": false` în `details`, iar valorile din ele nu sunt de încredere. **CAMS trebuie să folosească doar evenimentele `kineis` cu `status` `ok`.**

## Configurare

În `.env` din rădăcina repo-ului:

```text
KINEIS_HMAC_KEY=...   # creat de python3 bridge/make_key.py; nu îl scrie de mână
DEVICE_LAT=44.43
DEVICE_LON=26.10
```

Doar biblioteca standard Python. Pentru citirea de pe USB: `uv pip install -r bridge/requirements.txt` (pyserial).

## Rulare

```bash
python3 bridge/decoder.py hex 0A0B...                     # un mesaj
python3 bridge/decoder.py serial /dev/cu.usbserial-XXXX   # ce trimite placa pe USB
python3 bridge/simulate.py demo | python3 bridge/decoder.py stdin --reset-state
```

`simulate.py demo` dă 3 mesaje bune, unul modificat, unul repetat și încă unul bun: 4 `ok` și 2 `alert`, toate marcate `simulated`.
`simulate.py day --covered 11:00-13:00` dă o zi de mesaje cu senzorul acoperit la prânz, pentru testul CAMS.

## Teste

```bash
python3 -m unittest bridge/test_bridge.py -v
```

Testele verifică respingerea fiecărui octet modificat, a repetărilor (și după repornirea decodorului), a cheii greșite și a formatului greșit. Compilează și codul C de pe placă pe Mac și verifică că dă exact aceiași octeți ca Python-ul, plus vectorii RFC 4231 pentru HMAC-SHA256.

## Încă nu e făcut

- Citirea directă de pe platforma Verhaert (MQTT). Până atunci, `RAW_DATA` se copiază din platformă în `decoder.py hex`. Trebuie aflat pe Discord cum se abonează un client la mesajele brute.
