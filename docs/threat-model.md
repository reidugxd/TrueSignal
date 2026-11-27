# Model de amenințări: TrueSignal

Actualizat: vineri, 27 noiembrie 2026 (sarcina SEC). Codul analizat e cel din `main` la commit-ul `a87d775`.

Cadre folosite. Toate ID-urile de mai jos au fost citite pe site-uri pe 27.11.2026, nu sunt scrise din memorie.
- **SPARTA v4.0.1** (Aerospace Corp.). Tehnicile sunt la `https://sparta.aerospace.org/technique/<ID>/` (subtehnicile: `.../technique/EX-0014/03/` pentru EX-0014.03), contramăsurile la `https://sparta.aerospace.org/countermeasures/<CM>`.
- **SPACE-SHIELD** (ESA, paginile tehnicilor arată „Version 2.0/2.1”). Tehnicile sunt la `https://spaceshield.esa.int/techniques/<T>/`, atenuările la `https://spaceshield.esa.int/mitigations/<M>`.
- SPACE-SHIELD **nu are** o tehnică pentru falsificarea GNSS/PNT și nici pentru o stație de sol falsă. Acolo folosim doar SPARTA.

## 1. Sistemul și granițele de încredere

```text
 [placa Grove + KIM1] --RF--> [sateliți Kineis] --> [platforma Verhaert/AllThingsTalk, MQTT]
   cheie HMAC în flash          (terți)              RAW_DATA copiat de mână / MQTT
   contor în EEPROM                                          |
                                                             v
 [galmon 86.82.68.237:10000, TCP] --> galileo/run_osnma.py --> data/events/*.jsonl --> dashboard (Streamlit)
 [CDSE catalog + Trace, HTTPS]    --> copernicus/cop_verify.py ------^                     ^
 [CAMS ADS, HTTPS]                --> cams/check.py (citește kineis.jsonl) -----------------|
                                      bridge/decoder.py ----------------------------------- |
                                      (cheie din .env, stare în data/bridge-state.json)
```

Granițele de încredere:
1. **Placa:** e în mâna noastră, dar kitul se predă organizatorilor la final.
2. **Legătura radio și platforma Kineis/Verhaert:** nu le controlăm. De aceea mesajul e semnat cap la cap.
3. **Surse externe** (galmon, CDSE, CAMS ADS): sunt terți, cu niveluri diferite de autentificare.
4. **Mac-ul de demo:** `.env`, starea decodorului și fișierele de evenimente. Tot ce e pe Mac e de încredere și **nu e semnat**.
5. **GitHub:** repo privat.

## 2. Rezumat

| # | Risc | Severitate | Stare |
| --- | --- | --- | --- |
| R1 | Cheia HMAC poate fi citită din flash-ul plăcii | **Mare** | acceptat pentru demo; cheia trebuie schimbată la predarea kitului |
| R2 | Ștergerea EEPROM sau a stării decodorului: totul e respins, iar resetarea redeschide repetarea | **Mare** | parțial acoperit |
| R3 | O sursă care tace rămâne pe ultimul status | **Mare** | **acoperit** în dashboard: limite implicite pe sursă, `time` din viitor respins (C1, C2) |
| R4 | Galileo: galmon arată mecanismul, nu e detecție locală; retransmiterea nu e prinsă | **Mare** (ca afirmație în pitch) | documentat, nu e acoperit tehnic |
| R5 | Copernicus: certificatul din Trace nu e verificat până la o rădăcină; cache-ul offline se poate falsifica | Medie | acoperit: cheia fixată, cache cel mult `warning` (C5–C7) |
| R6 | HMAC trunchiat la 64 de biți | Mică | acceptat |
| R7 | Evenimentele locale nu sunt semnate; dashboard-ul ascultă pe toate interfețele | Medie | parțial: dashboard doar pe `127.0.0.1`, `reason` ca text (C3, C4); evenimentele tot nesemnate |
| R8 | Dependențe nefixate, cod de terți luat fără hash | Medie | parțial: hash-uri în cams, copernicus, dashboard, galileo; SHA OSNMAlib verificat (C10, C11); deschis: `bridge/`, biblioteca KIM (F7), `pip-audit` |
| R9 | Conturi: CDSE, ADS, Verhaert, GitHub, Discord | Medie | parțial acoperit |
| R10 | `.env` și `secrets.h` doar local, inclusiv în istoric | Mică (verificat) | **acoperit**: scanările dau 0 secrete |
| R11 | CAMS ca referință externă: plauzibil nu înseamnă autentic | Mică | documentat |
| R12 | Bruiaj, interceptare și payload necriptat pe Kineis | Mică | acceptat |

Problemele concrete din cod, cu fișier și linie, sunt în [`security/findings.md`](../security/findings.md). Rezultatele scanărilor sunt în [`security/README.md`](../security/README.md).

## 3. Riscuri

### R1. Cheia HMAC în flash-ul plăcii

- **Scenariu:** cine are placa fizic, inclusiv organizatorii după predarea kitului, citește flash-ul. ATmega328P e livrat fără biți de blocare, iar bootloader-ul Arduino permite citirea flash-ului doar prin USB (`avrdude -U flash:r`), fără programator. `TS_HMAC_KEY` e `static const` fără `PROGMEM`, deci stă și în SRAM. Cheia e aceeași pentru placă și decodor, nu e derivată per dispozitiv.
- **Impact:** atacatorul poate semna orice mesaj cu un contor mai mare decât ultimul. Decodorul îl acceptă ca `ok`. Compromiterea nu se poate detecta din HMAC.
- **Ce acoperim deja:** cheia e generată aleator, pe 32 de octeți (`bridge/make_key.py`), și nu intră în git. Limita e scrisă în `firmware/README.md`. CAMS poate prinde valori de lumină neplauzibile, dar nu și unele bine alese.
- **Ce rămâne:** cheia nu e protejată fizic, nu se schimbă și nu e unică per dispozitiv.
- **Recomandăm:**
  1. **Înainte de predarea kitului:** se încarcă un sketch gol (sau `avrdude -e`), se generează o cheie nouă în `.env` și se notează în pitch că vechea cheie e compromisă.
  2. După hackathon: cheie per dispozitiv, derivată din cheia principală și ID-ul KIM1; biți de blocare (LB mode 3, BLB0 mode 3, cu programator ISP) sau un element securizat (de exemplu ATECC608).
  3. Verificare independentă de loc: poziția Doppler Kineis, dacă platforma o oferă (întrebarea e deja în HANDOFF, FW).
- **SPARTA:** RD-0003.02 Cryptographic Keys; EX-0015 Side-Channel Attack; EXF-0002 Side-Channel Exfiltration; EX-0014.03 Sensor Data. Contramăsuri: CM0030 Crypto Key Management, CM0028 Tamper Protection, CM0037 Disable Physical Ports, CM0053 Physical Security Controls.
- **SPACE-SHIELD:** T2009.001 Steal cryptographic keys; T2030.002 Physical compromise. Atenuări: M2058 Physical protection and isolation of root keys, M2060 (protecția cheilor și managementul lor), M2021 Physical security.

### R2. Contorul din EEPROM și starea decodorului

- **Scenariu A (oprire):** EEPROM-ul e șters, de exemplu printr-un sketch care îl curăță sau o altă placă. Placa repornește de la contorul 1, iar decodorul respinge totul ca „repetat” până la `--reset-state`.
- **Scenariu B (repetare după resetare):** după `--reset-state`, `last_counter` devine -1. Orice mesaj vechi, capturat de la platformă, e acceptat o dată. Dacă atacatorul retransmite un mesaj vechi cu contor mare N, mesajele reale 1…N sunt apoi respinse.
- **Scenariu C (eșec deschis):** dacă `data/bridge-state.json` e corupt, decodorul afișează un avertisment și pornește de la zero (`bridge/decoder.py:81-82`). Efectul e același cu B, fără intervenția omului.
- **Scenariu D (alarme false):** același mesaj poate ajunge de două ori, dacă l-au auzit doi sateliți sau stații. Atunci e marcat `alert` „repetat”, deși e doar un duplicat. Neverificat pe platformă.
- **Scenariu E (întârziere):** un mesaj reținut și livrat mai târziu are un contor nou, deci e acceptat. Payload-ul nu are timp semnat, iar `time` e momentul primirii (sau câmpul nesemnat `time` din intrarea JSON).
- **Impact:** blocarea telemetriei (A) sau acceptarea de date vechi ca noi (B, C, E). CAMS compară apoi lumina cu un moment greșit.
- **Ce acoperim deja:** contorul e scris în EEPROM **înainte** de trimitere. Decodorul respinge contoarele mai mici sau egale și nu avansează la mesajele respinse. Testele acoperă repetarea și după repornirea decodorului.
- **Ce rămâne:** B, C, D și E de mai sus. Uzura EEPROM e de circa 100.000 de scrieri pe celulă, adică vreo 69 de zile la un mesaj pe minut. Ajunge pentru demo.
- **Recomandăm:** (1) starea coruptă să oprească decodorul, nu să-l reseteze; (2) după ștergerea EEPROM, **cheie nouă**, nu doar `--reset-state`, ca mesajele vechi să pice HMAC-ul; (3) un duplicat identic într-o fereastră scurtă (câteva minute) să fie ignorat ca duplicat, nu marcat `alert`; (4) verificare de ritm: contorul ar trebui să crească cu aproximativ (timp scurs / 60 s), iar o abatere mare dă `warning`.
- **SPARTA:** EX-0001 Replay; EXF-0001 Replay. Contramăsuri: CM0033 Relay Protection (cere explicit rezistența la retransmitere și la repetare), CM0031 Authentication.
- **SPACE-SHIELD:** T2019.005 Replay attacks. Atenuări: M2046 Anti-replay protection mechanisms, M2004 CCSDS SDLS Sequence numbers, M2023 Timestamp.

### R3. O sursă care tace rămâne pe ultimul status

- **Scenariu:** atacatorul bruiază legătura Kineis sau oprește modulul Galileo ori fluxul galmon. Ultimul eveniment rămâne `ok` și dashboard-ul îl arată verde la nesfârșit.
- **Verificat în cod:** opțiunea „Mark source unknown if last event is older than (min)” există, dar valoarea implicită e `0 = off` (`dashboard/app.py:48`). Deci **nu e activă implicit**. În plus, un eveniment cu `time` în viitor (de exemplu 2099) rămâne „ultimul” pentru totdeauna și nu devine niciodată vechi, pentru că vârsta lui e negativă (`dashboard/app.py:86`, `dashboard/events.py:104`).
- **Impact:** un atac de tip „tăcere” arată ca o stare bună, exact opusul a ce vrem să demonstrăm.
- **Ce acoperim deja:** regula din contract („date lipsă înseamnă `unknown`”) e respectată pentru o sursă **fără** evenimente.
- **Recomandăm:** limită de vechime implicită pe sursă, de exemplu galileo 2 min, kineis 2 × intervalul dintre treceri (sau 15 min pe serial), cams la fel ca kineis, copernicus 24 h. Evenimentele cu `time` mai mare decât acum + 5 min să fie respinse.
- **SPARTA:** EX-0016.01 Uplink Jamming, EX-0016.02 Downlink Jamming, DE-0002.02 Jam Link Signal. Contramăsuri: CM0034 Monitor Critical Telemetry Points, CM0090 Continuous Monitoring.
- **SPACE-SHIELD:** T2049 Spacecraft Jamming, T2050.001 Jamming from the ground. Atenuare: M2017 Monitoring.

### R4. Galileo: mecanism, nu detecție locală

- **Scenariu:** în pitch se poate înțelege că „detectăm falsificarea GNSS la infrastructură”. În realitate nu avem receptor. Fluxul galmon vine de la un receptor al altcuiva (TCP necriptat și neautentificat, IP fix `86.82.68.237:10000`, `galileo/run_osnma.py:135`), iar octetul OSNMA din payload e mereu 0 (`firmware/TrueSignal/TrueSignal.ino:136`). OSNMA autentifică **conținutul** mesajului de navigație. Nu prinde singur retransmiterea semnalului autentic cu întârziere (meaconing sau relay) și nici bruiajul.
- **Impact:** o afirmație exagerată. Tehnic, cine controlează drumul TCP poate opri sau întârzia fluxul, deci starea devine `unknown` sau rămâne veche (vezi R3). Nu poate falsifica tag-uri OSNMA valide fără cheile TESLA.
- **Ce acoperim deja:** `galileo/README.md` spune că e o demonstrație a mecanismului. OSNMAlib verifică lanțul TESLA și tag-urile. Starea `unknown` e folosită cât timp verificarea nu e completă.
- **Recomandăm:** în pitch, formularea „arătăm verificarea OSNMA pe date reale; la un amplasament, același cod rulează pe receptorul local”. Ca extensii: verificări de plauzibilitate a timpului (salturi de ceas, comparație cu NTP), a C/N0 și a poziției față de locul cunoscut, pentru a prinde retransmiterea.
- **SPARTA:** EX-0014.04 Position, Navigation, and Timing (PNT) Spoofing; EX-0014.01 Time Spoof; EX-0016.03 Position, Navigation, and Timing (PNT) Jamming; IA-0009 Trusted Relationship (galmon). Contramăsură: CM0048 Resilient Position, Navigation, and Timing.
- **SPACE-SHIELD:** nu are tehnică de spoofing GNSS. Atenuarea este M2012 Navigation Message Authentication (NMA).

### R5. Copernicus: lanțul de încredere

- **TLS:** `requests` verifică certificatul implicit (prin `certifi`) și nu există `verify=False` în repo. Încrederea în catalog și Trace vine deci din TLS spre `*.dataspace.copernicus.eu`.
- **Semnătura Trace:** se verifică semnătura RSA-SHA256, perioada de valabilitate și CN-ul `trace.dataspace.copernicus.eu`, dar **nu lanțul până la o rădăcină** (`copernicus/cop_verify.py:108-133`, limită scrisă și în README). Când rețeaua cade, metadatele vin din `copernicus/downloads/*.meta.json`, care nu e protejat (`copernicus/cop_verify.py:88-94`). Cine poate scrie în acel folder pune un certificat autosemnat cu același CN și o urmă falsă. Rezultatul e `ok` pentru o arhivă modificată.
- **O singură sursă de încredere:** catalogul și Trace sunt ambele CDSE. Un produs alterat înainte de urma CREATE nu se vede (limită scrisă în README).
- **Mărunte:** nepotrivirea dintre hash-ul din urma semnată și arhivă (`trace_blake3`) nu e tratată ca problemă separată (`copernicus/cop_verify.py:179`). E prinsă indirect, prin catalog și prin fișierele individuale. Redirectul păstrează tokenul Bearer, dar verifică doar sufixul numelui, fără punct, și nu verifică `https` (`copernicus/cop_verify.py:261-262`).
- **Impact:** mediu. Atacul cere acces local sau un MITM cu TLS valid.
- **Recomandăm:** fixarea cheii publice a certificatului Trace (fingerprint salvat la primul `meta` online) sau verificarea lanțului până la CA. În modul cache, starea să fie cel mult `warning`, cu motivul afișat. `trace_blake3 == False` să dea `alert`. La redirect: `scheme == "https"` și `host == "dataspace.copernicus.eu" or host.endswith(".dataspace.copernicus.eu")`.
- **SPARTA:** IMP-0010 Data Manipulation; IA-0009.02 Vendor. Contramăsuri: CM0021 Software Digital Signature, CM0031 Authentication.
- **SPACE-SHIELD:** T2054.002 Transmitted Data Manipulation; T2009.002 Forge Digital Certificates; T2039.001 External Entities interconnected to main mission. Atenuări: M2019 Data integrity schemes, M2040 Secure PKI implementation.

### R6. HMAC trunchiat la 8 octeți (64 de biți)

- **Scenariu:** atacatorul ghicește tag-ul pentru un mesaj ales.
- **Calcul:** fără cheie, fiecare încercare reușește cu probabilitatea 2⁻⁶⁴. Verificarea nu se poate face offline, pentru că fiecare încercare trebuie să treacă prin decodor. Prin Kineis trec cel mult câteva mesaje pe minut. Chiar și la un milion de încercări pe secundă, șansa de 50% ar cere circa 292.000 de ani. Cheia de 256 de biți nu se poate ghici. Comparația din decodor e în timp constant (`hmac.compare_digest`).
- **Ce rămâne:** nimic important pentru demo. Fiecare eșec dă `alert`, dar nu există o alarmă agregată pentru „multe eșecuri”.
- **Recomandăm:** acceptat. Opțional, un `warning` dacă apar mai mult de N eșecuri HMAC pe oră, ca semn de sondare sau de cheie greșită.
- **SPARTA:** EX-0014 Spoofing. Contramăsură: CM0031 Authentication.
- **SPACE-SHIELD:** atenuare M2019 Data integrity schemes. Nu există o tehnică pentru falsificarea unui MAC de telemetrie.

### R7. Evenimentele locale și dashboard-ul

- **Scenariu:** orice proces de pe Mac poate adăuga linii în `data/events/*.jsonl`, iar dashboard-ul le arată ca reale, fără semnătură. Câmpul `time` din intrarea JSON a decodorului nu e semnat. `dashboard/run.sh:10` nu setează `--server.address`, iar Streamlit ascultă implicit pe toate interfețele: pe Wi-Fi-ul hackathonului, oricine din rețea vede dashboard-ul, inclusiv locul dispozitivului. Textul `reason` e afișat cu `st.write`, care interpretează Markdown (`dashboard/app.py:100`), deci un eveniment poate injecta linkuri sau imagini.
- **Impact:** mediu. Atacul cere acces la Mac sau la rețea, iar dashboard-ul e doar pentru citire.
- **Recomandăm:** `--server.address 127.0.0.1` în `run.sh`; `st.text` sau Markdown escapat pentru `reason`; după demo, evenimente semnate sau un singur proces care scrie.
- **SPARTA:** IA-0007 Compromise Ground System; PER-0003 Ground System Presence. Contramăsură: CM0038 Segmentation.
- **SPACE-SHIELD:** T2030.001 Logical compromise. Atenuare: M2042 Secure Design and Implementation of Ground Segment for Space Systems.

### R8. Dependențe și cod de terți

- **Scenariu:** o versiune nouă, compromisă sau stricată, a unui pachet PyPI (toate sunt `>=`, fără lockfile și fără hash-uri). Biblioteca KIM1 e luată cu `curl` de pe ramura `main` a repo-ului organizatorilor, fără hash (`firmware/get_kim_library.sh:6-8`), deci intră direct în firmware. OSNMAlib e clonat după tag-ul `v3.2.5`, iar un tag se poate muta.
- **Ce acoperim deja:** semgrep pe codul nostru; gitleaks exclude `vendor/` (nu e codul nostru).
- **Ce rămâne:** nu am rulat `pip-audit` (nu e instalat); `scan.sh` îl rulează dacă există.
- **Recomandăm:** `uv pip compile --generate-hashes` pentru fiecare folder; commit-ul exact (SHA) pentru OSNMAlib și pentru biblioteca KIM, plus `shasum -a 256` verificat în `get_kim_library.sh`; `pip-audit` înainte de demo.
- **SPARTA:** IA-0001.01 Software Dependencies & Development Tools; IA-0001.02 Software Supply Chain. Contramăsuri: CM0012 Software Bill of Materials, CM0011 Vulnerability Scanning, CM0010 Update Software.
- **SPACE-SHIELD:** T1195.001 Compromise Software Dependencies and Development Tools; T1195.002 Compromise Software Supply Chain. Atenuări: M2050 Supply from trustworthy sources only, M2047 Vulnerability/malware scanning.

### R9. Conturi

- **Conturile:** CDSE (utilizator și parolă în `.env`, autentificare de tip password grant), ADS (`CDSAPI_KEY`), platforma Verhaert/AllThingsTalk (Ground-ul echipei), GitHub (repo privat și board), Discord.
- **Scenariu:** cine intră în contul Verhaert vede `RAW_DATA` (nu e secret), poate deconecta dispozitivul sau opri fluxul (vezi R3) și poate reinjecta mesaje vechi, pe care contorul le respinge. Nu poate falsifica mesaje fără cheie. Cine intră în GitHub vede codul și board-ul, dar nu și secretele. Instrucțiunile scrise pe board pot ajunge la agenți, iar regula 4 din `CLAUDE.md` și secțiunea 7 din HANDOFF le limitează.
- **Recomandăm:** MFA pe GitHub, CDSE și Discord; parole unice; după hackathon, schimbarea parolei CDSE și revocarea cheii ADS; deconectarea dispozitivului de pe platformă (pas deja în `firmware/README.md`).
- **SPARTA:** REC-0003.04 Valid Credentials; IA-0007 Compromise Ground System. Contramăsuri: CM0035 Protect Authenticators, CM0039 Least Privilege.
- **SPACE-SHIELD:** T2009 Valid Credentials; T2038 Compromise Account. Atenuare: M2041 Multi-factor authentication.

### R10. `.env` și `secrets.h` doar local

- **Verificat de `security/scan.sh`, fără citirea fișierelor:** `.env` și `firmware/TrueSignal/secrets.h` sunt ignorate de git (`.gitignore:2-3`), `.env` are permisiunile 600, niciun `.env`, `secrets.h`, `.pem` sau `.key` nu e urmărit sau nu a apărut vreodată în cele 7 commit-uri din istoric. `gitleaks git` și `gitleaks dir` găsesc 0 secrete.
- **Ce rămâne:** nimic nu oprește automat un commit greșit.
- **Recomandăm:** echipa rulează `./security/scan.sh` înainte de fiecare push. Opțional, un hook pre-commit cu gitleaks pe fișierele din stage.
- **SPARTA:** CM0001 Protect Sensitive Information, CM0035 Protect Authenticators.
- **SPACE-SHIELD:** T2009.001 Steal cryptographic keys. Atenuare: M2060.

### R11. CAMS ca referință externă

- **Scenariu:** CAMS spune doar dacă lumina e **plauzibilă**. Cine are cheia (R1) sau repetă tiparul unei zile reale trece testul. Senzorul nu e calibrat, deci norii dau `warning` fals. Datele ADS vin prin HTTPS cu cheie, iar cache-ul local (`cams/cache/`) nu e protejat.
- **Ce acoperim deja:** se folosesc doar evenimentele `kineis` cu `ok` sau `warning`, nu cele respinse (`cams/check.py:338`). Datele lipsă dau `unknown`. Limitele sunt în README.
- **Recomandăm:** în pitch, CAMS e prezentat ca a doua linie de apărare (date false la sursă, senzor acoperit), nu ca autentificare.
- **SPARTA:** EX-0014.03 Sensor Data; IA-0009 Trusted Relationship. Contramăsură: CM0032 On-board Intrusion Detection & Prevention.
- **SPACE-SHIELD:** T2039 Trusted Relationship; T2054 Data Manipulation.

### R12. Bruiaj, interceptare, payload necriptat

- Payload-ul Kineis e semnat, dar **nu e criptat**: oricine de pe drum vede temperatura, lumina și contorul. Valorile nu sunt sensibile, iar locul vine din `.env`, nu din mesaj. Bruiajul legăturii duce la R3.
- **Recomandăm:** acceptat pentru demo. Pentru date sensibile, AES-CCM sau ChaCha20-Poly1305 încap în 23 de octeți doar dacă se scurtează măsurătorile.
- **SPARTA:** REC-0005.01 Uplink Intercept Eavesdropping; EXF-0003.01 Uplink Exfiltration; EX-0016.01 Uplink Jamming. Contramăsuri: CM0002 COMSEC, CM0029 TRANSEC.
- **SPACE-SHIELD:** T2018 Data from link eavesdropping. Atenuare: M2068 Authenticated encryption.

## 4. Ce nu acoperă acest model

- Nimic nu a rulat pe hardware sau prin satelit: firmware-ul nu e compilat pentru AVR (`firmware/README.md`, Limite). Riscurile R1 și R2 sunt analizate pe cod, nu testate pe placă.
- Platforma Verhaert/AllThingsTalk și rețeaua Kineis nu au fost analizate (sunt ale terților, iar regula 7 nu permite scanarea lor).
- Dependențele nu au fost auditate pentru CVE (lipsește `pip-audit`).
- Codul din `galileo/vendor/` (OSNMAlib) și biblioteca KIM1 nu au fost scanate (cod de terți).
- Nu am făcut teste de penetrare ale dashboard-ului.
