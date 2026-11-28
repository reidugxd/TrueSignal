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
2. Adu biblioteca KIM1 de la organizatori: `./firmware/get_kim_library.sh`. Scriptul e fixat la un commit și verifică SHA-256 înainte să copieze fișierele.
3. Creează cheia: `python3 bridge/make_key.py`. Scrie `KINEIS_HMAC_KEY` în `.env` și `firmware/TrueSignal/secrets.h`. Ambele sunt ignorate de git.
4. Deschide `firmware/TrueSignal/TrueSignal.ino`, alege placa **Arduino Uno** și apasă Verify (compilare fără placă).
5. Rulează testele: `python3 -m unittest bridge/test_bridge.py -v`. Ele compilează pe Mac același cod C de semnare și verifică că dă exact aceiași octeți ca Python-ul.

## În ora cu kitul

1. La pornire, Serial Monitor arată `Pressure chip ID`: 0x58 înseamnă BMP280 (merge), 0x11 înseamnă SPA06 (kit nou, presiunea rămâne 0; biblioteca Seeed 1.0.1 îl refuză, deci nu trimitem o valoare greșită). Verifică apoi senzorul de temperatură: dacă kitul are DHT11, pune `#define TS_USE_DHT11 1` (DHT11 e pe D3, iar D3 e și trezirea KIM1, deci poate da probleme).
2. KIM1 pe placă, antena conectată, USB la laptop. Upload.
3. Test pe serial, fără satelit: închide Serial Monitor din IDE și rulează `bridge/.venv/bin/python bridge/decoder.py serial /dev/cu.usbserial-XXXX --site dobrogea-wind` (portul îl vezi cu `ls /dev/cu.*` după ce conectezi placa). La fiecare 60 s, sau la apăsarea butonului, trebuie să apară `OK HMAC valid, contor nou`.
4. Pe platformă: dispozitiv nou, Connectivity → Kineis Satellite, ID-ul KIM1, convertorul ABCL din repo-ul organizatorilor.
5. Afară, la trecerea satelitului. Ia `RAW_DATA` din platformă și verifică: `python3 bridge/decoder.py hex <RAW_DATA>`.
6. **Înainte să predai kitul**, în ordinea asta:
   1. Încarcă `firmware/Wipe/Wipe.ino`. Umple tot flash-ul aplicației cu zerouri și șterge EEPROM-ul. Un sketch gol nu ajunge: bootloader-ul rescrie doar paginile pe care le folosește. Arduino IDE trebuie să arate peste 31 000 de octeți folosiți, iar Serial Monitor „Wipe gata”.
   2. Pe platformă: **Device Settings → Connectivity → Disconnect**.
   3. Cheia rămâne în `.env` până după demo, pentru că mesajele reale primite în ora cu kitul se verifică doar cu ea. Ajunge la noi necompromisă, pentru că Wipe a șters-o de pe placă înainte de predare. După hackathon: `python3 bridge/make_key.py --rotate`.
7. Salvează fiecare `RAW_DATA` real, cu ora din platformă, în `bridge/recorded/real.jsonl`, câte o linie `{"raw": "...", "time": "..."}`. Mesajele nu sunt secrete și le putem arăta în demo cu `decoder.py stdin`.

## Rezultatul orei cu kitul (28.11)

- Placa Grove (DHT20, BMP280 `0x58`) + KIM1 (ID 217122, firmware `KIM1_V2.1`) a funcționat. Mesajele semnate sunt acceptate de decodor pe USB.
- **Reparație:** KIM1 intră în repaus și nu răspundea la `AT+TX` (timp expirat). Firmware-ul îl trezește acum și face PING înainte de fiecare transmisie. Exemplul organizatorilor nu face asta. După reparație, KIM1 confirmă fiecare TX cu `+TX=0`.
- Peste 90 de mesaje transmise afară, pe ploaie, în trecerile de la 11:26–12:25 (calculate din orbitele CelesTrak). **Pe platformă nu a ajuns niciunul.** Cauza nu e cunoscută: recepție sau legătura Kineis–Verhaert pentru ID-ul 217122. Organizatorii au fost întrebați pe Discord.
- **Senzorul de lumină (A6) al kitului nu a reacționat** nici la lanternă (~5/255). Ceilalți senzori merg.
- Clipul pentru demo e făcut cu `bridge/demo_usb.py`: mesaj real OK, octet modificat → HMAC invalid, mesaj retrimis → repetat.
- Predare: `Wipe.ino` încărcat și confirmat („Wipe gata”).

## Limite

- Compilat pentru Arduino Uno (arduino-cli 1.4.1, arduino:avr 1.8.7), dar nu e rulat pe placă. `TrueSignal.ino`: 20 560 de octeți de flash (63%) și 904 de octeți de RAM (44%), deci rămân 1 144 de octeți pentru stivă. `Wipe.ino`: 31 650 de octeți (98%). Partea de semnare e testată, compilată nativ, pe Mac.
- Avertismentele de compilare din `TrueSignal.ino` (șirurile `ID`, `TX`, `PWR` fără terminator și șirurile constante trimise ca `char*`) vin din exemplul organizatorilor. Biblioteca KIM1 le folosește exact așa, deci nu le schimbăm.
- Nu a fost rulat pe hardware și nu a trecut prin satelit.
- Cheia e în flash-ul plăcii (PROGMEM). E copiată în RAM doar cât durează semnarea, apoi e ștearsă. Cine are placa în timp ce rulează firmware-ul nostru poate citi flash-ul prin USB. De aceea avem pașii de la predare. Pentru un produs: cheie separată pe fiecare dispozitiv și biți de blocare a citirii, setați prin ISP.
- HMAC-ul trunchiat la 64 de biți e suficient pentru demo; un atacator are o șansă de 1 la 2⁶⁴ per încercare.
- Dacă EEPROM-ul plăcii e șters, contorul pornește iar de la 0 și decodorul respinge mesajele ca repetate. Atunci rotești cheia (`make_key.py --rotate`), reprogramezi placa și ștergi `data/bridge-state.json`. Nu repornim contorul cu aceeași cheie, pentru că s-ar putea repeta mesajele capturate înainte.
- Un senzor de temperatură sau umiditate care nu răspunde trimite valoarea-santinelă `-32768`. Decodorul o arată ca lipsă și dă `warning`.
