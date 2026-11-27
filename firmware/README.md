# FW: firmware pentru Grove Beginner Kit + Kineis KIM1

Sketch-ul `TrueSignal/TrueSignal.ino` citește senzorii și trimite prin Kineis un mesaj de **exact 23 de octeți**, semnat cu HMAC-SHA256 și cu un contor păstrat în EEPROM. Decodorul din `bridge/` verifică mesajul.

## Formatul mesajului

| Octeți | Câmp |
| --- | --- |
| 0–1 | temperatură int16, °C × 100 (little endian) |
| 2–3 | umiditate int16, % |
| 4–5 | presiune int16, mbar |
| 6 | lumină 0–255 |
| 7 | sunet 0–255 |
| 8 | potențiometru 0–255 |
| 9–12 | contor uint32 |
| 13–20 | HMAC-SHA256 trunchiat la 8 octeți, peste octeții 0–12 și 21–22 |
| 21 | stare OSNMA: 0 necunoscută, 1 ok, 2 eșec (placa nu are GNSS, deci mereu 0) |
| 22 | versiunea formatului (1) |

Octeții 0–8 sunt la fel ca în exemplul organizatorilor, deci convertorul ABCL de pe platformă îi citește în continuare. Pentru verificare, decodorul are nevoie de toți cei 23 de octeți (`RAW_DATA` din mesajul platformei).

## Înainte de ora cu kitul (fără hardware)

1. Instalează [Arduino IDE](https://www.arduino.cc/en/software) și, din Library Manager, „Grove Temperature And Humidity Sensor” și „Grove - Barometer Sensor BMP280” (Seeed Studio).
2. Adu biblioteca KIM1 de la organizatori: `./firmware/get_kim_library.sh`.
3. Creează cheia: `python3 bridge/make_key.py`. Scrie `KINEIS_HMAC_KEY` în `.env` și `firmware/TrueSignal/secrets.h`. Ambele sunt ignorate de git.
4. Deschide `firmware/TrueSignal/TrueSignal.ino`, alege placa **Arduino Uno** și apasă Verify (compilare fără placă).
5. Rulează testele: `python3 -m unittest bridge/test_bridge.py -v`. Ele compilează pe Mac același cod C de semnare și verifică că dă exact aceiași octeți ca Python-ul.

## În ora cu kitul

1. Verifică senzorul de temperatură: dacă kitul are DHT11, pune `#define TS_USE_DHT11 1` (DHT11 e pe D3, iar D3 e și trezirea KIM1, deci poate da probleme).
2. KIM1 pe placă, antena conectată, USB la laptop. Upload.
3. Test pe serial, fără satelit: închide Serial Monitor din IDE și rulează `python3 bridge/decoder.py serial /dev/cu.usbserial-XXXX`. La fiecare 60 s, sau la apăsarea butonului, trebuie să apară `OK HMAC valid, contor nou`.
4. Pe platformă: dispozitiv nou, Connectivity → Kineis Satellite, ID-ul KIM1, convertorul ABCL din repo-ul organizatorilor.
5. Afară, la trecerea satelitului. Ia `RAW_DATA` din platformă și verifică: `python3 bridge/decoder.py hex <RAW_DATA>`.
6. La final: **Device Settings → Connectivity → Disconnect** pe platformă, înainte să predai kitul.

## Limite

- Codul de pe placă nu a fost compilat încă pentru AVR (lipsește Arduino IDE / arduino-cli pe Mac). Partea de semnare e testată doar compilată nativ pe Mac.
- Nu a fost rulat pe hardware și nu a trecut prin satelit.
- Cheia e în flash-ul plăcii. Cine are placa fizic o poate citi. Protejăm drumul mesajului, nu dispozitivul.
- HMAC-ul trunchiat la 64 de biți e suficient pentru demo; un atacator are o șansă de 1 la 2⁶⁴ per încercare.
- Dacă EEPROM-ul plăcii e șters, contorul pornește iar de la 0 și decodorul respinge mesajele ca repetate. Atunci: `python3 bridge/decoder.py stdin --reset-state < /dev/null`.
