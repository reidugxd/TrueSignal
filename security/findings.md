# Probleme găsite în alte foldere

Găsite la sarcina SEC, vineri 27 noiembrie 2026, pe commit-ul `a87d775`. Fiecare proprietar decide. **Stare:** C1–C11 (`coleg`) sunt rezolvate în aceeași zi (coloana „Propunere”, marcate ✅). F1–F9 (`reidu`) și P1–P3 sunt încă deschise. Contextul și maparea SPARTA / SPACE-SHIELD sunt în [`docs/threat-model.md`](../docs/threat-model.md) (coloana „Risc”).

Severitate: **Mare** = poate face demo-ul să arate fals „ok” sau să expună cheia; **Medie** = atac care cere acces local sau la rețea; **Mică** = calitate sau întărire.

Nicio problemă nu e un secret în repo: gitleaks dă 0 rezultate (vezi [README](README.md)).

## `reidu`: `firmware/`, `bridge/`

| # | Fișier:linie | Sev. | Risc | Problema | Propunere |
| --- | --- | --- | --- | --- | --- |
| F1 | `firmware/TrueSignal/TrueSignal.ino:23`, `:136` | Mare | R1 | Cheia HMAC e în flash (și în SRAM, `static const` fără `PROGMEM`). Prin bootloader-ul Arduino se citește doar pe USB (`avrdude -U flash:r`). Kitul se predă organizatorilor. | Înainte de predare: sketch gol sau `avrdude -e`, apoi cheie nouă cu `make_key.py` și notă în pitch. După hackathon: cheie per dispozitiv și biți de blocare prin ISP. |
| F2 | `bridge/decoder.py:78-82` | Mare | R2 | Dacă `bridge-state.json` e corupt, decodorul pornește de la zero (`last_counter = -1`). Atunci acceptă din nou orice mesaj vechi. Eșec deschis. | Stare coruptă: oprire cu eroare (`sys.exit`). Resetarea să se facă doar explicit, cu `--reset-state`. |
| F3 | `bridge/decoder.py:184-185`, `firmware/README.md:45` | Mare | R2 | `--reset-state` după ștergerea EEPROM redeschide repetarea tuturor mesajelor capturate până atunci. | În README: după ștergerea EEPROM se generează **cheie nouă** și se reprogramează placa. `--reset-state` doar împreună cu cheie nouă. |
| F4 | `bridge/decoder.py:125-128` | Medie | R2 | Un duplicat identic, de exemplu același mesaj auzit de doi sateliți, e marcat `alert` „repetat”. Pe platformă nu e verificat dacă se întâmplă. | Dacă `raw` e identic cu ultimul acceptat și a venit în ultimele câteva minute: îl ignori sau dai `ok` cu „duplicat”, fără `alert`. |
| F5 | `bridge/decoder.py:90-136`, `:153` | Medie | R2 | Payload-ul nu are timp semnat. Un mesaj reținut și livrat târziu e acceptat. `time` din intrarea JSON (`stdin`) nu e semnat. | Verificare de ritm: creșterea contorului față de timpul scurs (60 s pe mesaj). Abaterea mare dă `warning`. Câmpul `time` din JSON să fie marcat „nesemnat” în `details`. |
| F6 | `bridge/decoder.py:47-57` | Mică | R1 | Este acceptată și o cheie formată numai din zerouri (modelul `secrets.h.example` are `{ 0 }`). | Să respingă cheia cu toți octeții 0. |
| F7 | `firmware/get_kim_library.sh:6-8` | Medie | R8 | Biblioteca KIM1 vine cu `curl` de pe ramura `main`, fără hash, și intră direct în firmware. | Commit SHA fix în URL și `shasum -a 256 -c` după descărcare. |
| F8 | `firmware/TrueSignal/TrueSignal.ino:116-119` | Mică | – | Dacă DHT nu răspunde, `readTemperature()` dă NaN. `(int16_t)(NaN*100)` e comportament nedefinit, iar valoarea e semnată ca reală. | `isnan()` și o valoare-santinelă (de exemplu `INT16_MIN`), pe care decodorul o arată ca „lipsă”. |
| F9 | `bridge/decoder.py:122-124` | Mică | R6 | Nu există o alarmă agregată pentru multe eșecuri HMAC, care ar arăta sondare sau o cheie greșită. | Opțional: `warning` la mai mult de N eșecuri pe oră. |

## `coleg`: restul (`dashboard/`, `copernicus/`, `galileo/`, `cams/`)

| # | Fișier:linie | Sev. | Risc | Problema | Propunere |
| --- | --- | --- | --- | --- | --- |
| C1 | `dashboard/app.py:48-49` | **Mare** | R3 | Limita de vechime e `0 = off` implicit. O sursă care tace (bruiaj, modul oprit) rămâne verde la nesfârșit. | Implicit activ, pe sursă: galileo 2 min, kineis 15 min pe serial (sau 2 × intervalul dintre treceri), cams la fel ca kineis, copernicus 24 h. ✅ **Rezolvat:** limite implicite pe sursă în `STALE_DEFAULT_MIN` (`dashboard/app.py`), se schimbă din bara laterală sau cu `TRUESIGNAL_STALE_MIN`. În modul mock sunt oprite implicit (ceas demo). |
| C2 | `dashboard/app.py:86`, `dashboard/events.py:60-62` | Medie | R3 | Un eveniment cu `time` în viitor rămâne mereu „ultimul” și nu devine niciodată vechi, pentru că vârsta e negativă. Așa pot fi ascunse alertele ulterioare. | În `parse_line`: respinge `time` mai mare decât acum + 5 min (apare în „Ignored lines”). ✅ **Rezolvat:** `parse_line(raw, now)` respinge `time` > acum + 5 min (`MAX_FUTURE`, `dashboard/events.py`). Linia apare în „Ignored lines”. Doar pe datele live. |
| C3 | `dashboard/run.sh:10` | Medie | R7 | Fără `--server.address`, Streamlit ascultă pe toate interfețele. Pe Wi-Fi-ul hackathonului, oricine vede dashboard-ul și locul dispozitivului. | Adaugă `--server.address 127.0.0.1`. ✅ **Rezolvat:** `--server.address 127.0.0.1` în `dashboard/run.sh`. Verificat: `lsof` arată `127.0.0.1:8599`, iar din IP-ul LAN conexiunea e refuzată. |
| C4 | `dashboard/app.py:100` | Mică | R7 | `st.write(reason)` interpretează Markdown din fișierele de evenimente, deci se pot injecta linkuri sau imagini. | `st.text(reason)` sau Markdown escapat. ✅ **Rezolvat:** `st.text(reason)`. Tabelele, tooltip-urile și harta nu interpretau oricum Markdown. |
| C5 | `copernicus/cop_verify.py:88-94`, `:108-133` | Medie | R5 | În modul cache (`downloads/*.meta.json`, neprotejat) și fără verificarea lanțului, un certificat autosemnat cu CN-ul corect și o urmă falsă dau `ok`. | Fixarea cheii publice a certificatului Trace (fingerprint salvat la `meta` online) sau verificarea lanțului până la CA. Din cache: cel mult `warning`. ✅ **Rezolvat:** cheia publică a certificatului e fixată (`TRACE_KEY_PINS`, SHA-256 peste SPKI, în cod, nu în cache). O cheie nefixată sau metadatele din cache dau cel mult `warning`. Verificat: certificat autosemnat cu CN corect → `warning`; cache → `warning`. Certificatul actual expiră pe 30.12.2026. |
| C6 | `copernicus/cop_verify.py:179` | Mică | R5 | `trace_blake3 == False` nu adaugă o problemă. Hash-ul arhivei diferă de cel semnat, dar e prins doar indirect. | `if not checks["trace_blake3"]: problems.append("arhiva diferă de suma din urma semnată")`. ✅ **Rezolvat:** `trace_blake3` fals adaugă „arhiva difera de suma din urma semnata” (→ `alert`). |
| C7 | `copernicus/cop_verify.py:261-262` | Mică | R5 | Redirectul care păstrează tokenul Bearer verifică doar `host.endswith("dataspace.copernicus.eu")`, fără punct, și nu verifică schema `https`. | `urlparse(url).scheme == "https"` și `host == "dataspace.copernicus.eu" or host.endswith(".dataspace.copernicus.eu")`. ✅ **Rezolvat:** redirect doar pe `https` și doar pe `dataspace.copernicus.eu` sau `*.dataspace.copernicus.eu`. Locația relativă e rezolvată cu `urljoin`. |
| C8 | `copernicus/cop_verify.py:100` | Info | – | semgrep `insecure-hash-algorithm-md5`. MD5 e folosit doar ca a doua comparație cu catalogul. BLAKE3 și urma semnată sunt verificarea principală. | Acceptat (fals pozitiv în context). Opțional, `hashlib.md5(usedforsecurity=False)` ca să tacă regula. ✅ **Rezolvat:** `hashlib.md5(usedforsecurity=False)`. semgrep dă acum 0 rezultate. |
| C9 | `galileo/run_osnma.py:135-136` | Medie | R4 | Fluxul galmon vine prin TCP necriptat, de la un IP fix al unui terț. Poate fi oprit sau întârziat, deci poate deveni `unknown` sau vechi. OSNMA nu detectează retransmiterea semnalului. | În pitch și README: „mecanism, nu detecție locală” (există deja). Împreună cu C1, sursa tăcută devine `unknown`. ✅ Documentat (README GAL). Împreună cu C1, galileo devine `unknown` după 2 min de tăcere. |
| C10 | `galileo/setup.sh:7` | Mică | R8 | OSNMAlib e clonat după tag-ul `v3.2.5`, iar un tag se poate muta. | Verifică SHA-ul commit-ului după clonare (`git -C vendor/OSNMA rev-parse HEAD`). ✅ **Rezolvat:** `galileo/setup.sh` compară `git rev-parse HEAD` cu `OSNMA_COMMIT=25aa61de…` (confirmat cu `git ls-remote` pentru `refs/tags/v3.2.5`) și se oprește dacă diferă. |
| C11 | `*/requirements.txt` (toate) | Medie | R8 | Toate dependențele sunt `>=`, fără lockfile sau hash-uri. `pip-audit` nu a rulat. | `uv pip compile --generate-hashes`, plus `pip-audit` înainte de demo (`scan.sh` îl rulează dacă e instalat). ✅ **Rezolvat pentru `coleg`:** `requirements.in` e specificația, iar `requirements.txt` e generat cu `uv pip compile --generate-hashes`, pe versiunile deja instalate, în cams, copernicus, dashboard și galileo. Instalarea se face cu `--require-hashes`. `bridge/` (reidu) a rămas nefixat. `pip-audit` nu e instalat, deci nu a rulat. |

> **28 nov. 2026:** interfața Streamlit (`dashboard/app.py`) a fost scoasă. C3 se aplică acum lui `dashboard/server.py`, care ascultă doar pe `127.0.0.1` și respinge cererile cu `Host` străin. C4 se aplică paginii din `dashboard/web/`, unde tot textul din evenimente trece prin `esc()`, cu CSP `script-src 'self'`.

## Fără proprietar de cod (proces, pentru amândoi)

| # | Ce | Sev. | Propunere |
| --- | --- | --- | --- |
| P1 | Predarea kitului cu cheia în flash (vezi F1) | Mare | Pas în lista de final: ștergere, cheie nouă, deconectare de pe platformă. |
| P2 | Conturi CDSE, ADS, Verhaert, GitHub, Discord (R9) | Medie | MFA. După hackathon: parola CDSE schimbată și cheia ADS revocată. |
| P3 | Nimic nu oprește automat un commit cu secrete (R10) | Mică | Echipa rulează `./security/scan.sh` înainte de push. |
