# EGNOS: integritatea semnalului GPS augmentat (extra)

Citește mesajele EGNOS de 250 de biți (format EMS), le decodează (MT0, MT1, MT2–5, MT6) și scrie câte un
eveniment `egnos` pe minut în `data/events/egnos.jsonl`, după contract (`contracts/README.md`).

> **Stare (27 nov 2026):** decodorul (`sbas.py`) și monitorul (`monitor.py`) sunt gata și testate. Lipsește doar
> accesul EDAS, cerut și încă neaprobat.
>
> **Ce rulează acum: date SIMULATE**, în formatul real (linii EMS cu mesaje de 250 de biți și CRC-24Q corect),
> marcate `"simulated": true`. Nu avem încă cont EDAS, iar arhiva EMS publică a ESA nu mai există
> (verificat pe 27 nov 2026, vezi „Surse de date”). Decodorul citește la fel fișierele EMS reale de pe
> EDAS FTP, imediat ce vine contul.

## Pornire

```bash
cd egnos
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python --require-hashes -r requirements.txt

# caz normal și caz cu integritatea pierdută (8 minute de mesaje, 2 GEO: PRN 121 și 136)
.venv/bin/python simulate.py --scenario normal --out sim/normal.ems
.venv/bin/python simulate.py --scenario lost   --out sim/lost.ems
.venv/bin/python monitor.py --ems sim/normal.ems --site constanta-terminal --out sim/egnos_normal.jsonl --replace
.venv/bin/python monitor.py --ems sim/lost.ems   --site constanta-terminal --out sim/egnos_lost.jsonl   --replace

# în fluxul dashboard-ului (fără --out scrie în data/events/egnos.jsonl, prin adăugare)
.venv/bin/python monitor.py --ems sim/lost.ems --site constanta-terminal

.venv/bin/python -m unittest -v test_egnos   # teste: CRC, decodare, ok/alert/unknown
```

Rezultat rulat pe 27 nov 2026: `normal` dă `ok=8`; `lost` dă `ok=3, alert=5` (minutul 4: MT0 de la PRN 136;
minutele 5–8: UDREI 15 pe G10, G16, G18, G26, adică sateliții cu PRN par vizibili din Constanța).

Opțiuni utile: `--geo 121,136` (doar GEO-urile operaționale), `--site`, `--lat/--lon`,
`--tle auto|cache|none`, `--elev-mask 10`, `--interval 60`, `--udrei-timeout 12`, `--min-usable 4`.
Fișierele de intrare pot fi `.ems`, `.ems.gz`, `.ems.bz2` sau `-` (stdin).

Locul: `--lat/--lon`, altfel coordonatele lui `--site` (aceleași ca în `dashboard/verdict.py`), altfel
`DEVICE_LAT`/`DEVICE_LON` din `.env`. Cu loc cunoscut, sateliții „relevanți” sunt sateliții GPS de deasupra
orizontului (≥ 10°), calculați cu SGP4 din elementele orbitale publice CelesTrak (`gps-ops`, păstrate o zi
în `cache/`). Fără loc sau fără elemente orbitale, relevanți sunt toți sateliții GPS din mască.

## Ce înseamnă fiecare status

| status | când |
| --- | --- |
| `alert` | un GEO evaluat a emis **MT0** („Don't use”) în ultimul minut, sau un satelit GPS relevant are **UDREI 15** („Do Not Use”) |
| `warning` | un satelit relevant e **„Not Monitored”** (UDREI 14 sau lipsă din mască), nu are UDREI proaspăt (> 12 s), sunt sub 4 sateliți utilizabili sau peste 10% din mesaje au CRC greșit |
| `unknown` | niciun mesaj, toate mesajele cu CRC greșit, lipsește masca PRN (MT1) sau niciun UDREI proaspăt pentru sateliții relevanți |
| `ok` | toți sateliții GPS relevanți au UDREI 0–13, primit în ultimele 12 s, de la toate GEO-urile evaluate |

Un eveniment acoperă toate GEO-urile din intrare și are starea cea mai gravă dintre ele. Starea fiecăruia e
în `details.geo_status`, iar detaliile în `details.geos`: `relevant`, `usable`, `not_monitored`, `dont_use`,
`udrei_missing`, `mt_counts`, `crc_fail`, `iodp`. Fără date nu iese niciodată `ok`.

`details.reason_en` are același motiv ca `reason`, în engleză, construit din aceleași valori (pentru dashboard-ul în engleză); `reason` rămâne în română.

Regulile vin din standard: după MT0 receptorul aruncă tot ce vine pe acel PRN (monitorul uită și UDREI-urile
primite până atunci). UDREI din MT2–5 se leagă de mască prin IODP, iar MT6 se aplică ultimei măști primite.

## Ce s-a verificat (surse oficiale)

**Cum ajung mesajele fără receptor**, din [EDAS Service Definition Document, ediția 3.0 (2024)](https://edas-maritime.gsc-europa.eu/sites/default/files/documents/egnos_edas_sdd_in_force.pdf):

- EDAS e **gratuit**, doar pentru scopuri care nu țin de siguranța vieții, și cere **cont**. Contul se cere cu
  formularul de pe [EDAS & Maritime User Support](https://edas-maritime.gsc-europa.eu/). Helpdeskul verifică
  datele, operatorul aprobă și abia apoi trimite configurația și datele de acces. SDD-ul nu dă un termen de
  aprobare. Accesul e pentru utilizatori din UE și din Norvegia, Elveția și Islanda (§7.1).
- Serviciile EDAS:
  - **SL0 (ASN.1)**, **SL2 (RTCM 3.1)** și **Data Filtering**: cer clientul EDAS, care folosește un protocol nepublic.
  - **SISNeT**: mesajele GEO prin internet. Protocolul ESA e public, dar ghidul de acces EDAS vine abia după înregistrare.
  - **Ntrip**: RTCM 2.1, 2.3 și 3.1, cu corecții DGNSS/RTK, nu mesajele de integritate.
  - **FTP**: arhivă. Mesajele EGNOS sunt în formatele **EMS** (1 Hz, fișiere orare) și RINEX-B, păstrate 2 ani.
    Și aici structura folderelor e descrisă doar în ghidul de după înregistrare (§5.3–5.5).
- **Arhiva EMS publică a ESA** (`ems.estec.esa.int`, `egnos-pro.esa.int`), trimisă de
  [GSC](https://www.gsc-europa.eu/ems-from-esa-estec-0) ca „gratuită prin FTP”: domeniile **nu mai există**
  (DNS NXDOMAIN, 27 nov 2026). Nu am găsit altă arhivă publică de mesaje EGNOS.
- Formatul liniei EMS L1, `PRN YY MM DD HH MM SS MT <64 cifre hexa>`, e verificat în cititorul EMS din
  Wireshark ([`wiretap/ems.c`](https://github.com/wireshark/wireshark/blob/master/wiretap/ems.c)), scris după
  EMS User Interface Document, ediția 2.

**Mesajele care arată pierderea integrității**, din EDAS SDD 3.0 (tabelul 6),
[EGNOS OS SDD 3.0 (2024), documentul în vigoare](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)
(versiunea citită inițial a fost [OS SDD 2.2](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_v2_2_1.pdf);
conținutul folosit aici, MT0 și UDREI, e același și în 3.0, tabelul 4),
[Navipedia, formatul mesajului EGNOS](https://gssc.esa.int/navipedia/index.php/The_EGNOS_SBAS_Message_Format_Explained)
și dissectorul Wireshark
[`packet-sbas_l1.c`](https://github.com/wireshark/wireshark/blob/master/epan/dissectors/packet-sbas_l1.c)
(ICAO Annex 10, tabelele B-25 și B-67):

- **MT0** („Don't use”, modul de test SBAS): toate corecțiile și datele de integritate de pe acel PRN se aruncă.
- **UDREI** din MT2–5 (13 sateliți pe mesaj) și din MT6 (51 de sateliți):
  - 0–13: satelit utilizabil;
  - **14 „Not Monitored”**: lipsește din mască sau nu are corecții;
  - **15 „Do Not Use”**: alarmă, de exemplu o inconsistență sau o corecție rapidă peste 256 m.
  - Timpul de expirare al UDREI e de 12 s în modul PA. Cu IODF = 3 în MT2–5, mesajul e o alarmă.
- CRC-24Q peste biții 0–225, preambulul 0x53, 0x9A, 0xC6. Testul verifică CRC-ul pe tabelul din Wireshark.

**Starea serviciului pentru România și Marea Neagră:** ESMAS acoperă apele de coastă ale statelor UE, deci și
litoralul românesc (EDAS SDD 3.0, §3.2.2). Starea în timp real e publicată pe
[EGNOS realtime](https://egnos.gsc-europa.eu/egnos-system/realtime) și pe pagina EDAS realtime de după
autentificare. Nu am preluat-o automat, pentru că nu are un API documentat.

**Zona de serviciu și Marea Neagră:**

- Zona de serviciu EGNOS (MT27) e 20°–70° N și 40° V–40° E
  ([OS SDD 3.0, definiții](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)).
  Constanța (≈ 28,6° E) e în interior. Marea Neagră merge până la circa 41,5° E, deci **coasta de est (Georgia)
  e în afara zonei**.
- [Service Notice #29](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-29.pdf), încă în
  vigoare: stația RIMS de la Haifa e oprită din 18 octombrie 2023, iar performanța poate fi degradată în
  sud-estul zonei. Nu am găsit o hartă care să arate cât e afectată Marea Neagră.
- ESMAS acoperă doar apele de coastă ale statelor UE (și Islanda, Norvegia, Elveția): litoralul României și al
  Bulgariei, nu toată Marea Neagră.
- Nu am măsurat performanța în Marea Neagră; ce e mai sus vine din documentele oficiale.

**GEO-urile:** după [service notice 33](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-33.pdf),
operaționale sunt PRN 121 (Eutelsat 5WB) și PRN 136 (SES-5), iar PRN 123 (ASTRA 5B) e pe platforma de test
din septembrie 2025. Nu am confirmat starea din noiembrie 2026. Un GEO de test poate emite MT0 în mod normal, deci
**implicit PRN 123 nu intră în verdict** (`TEST_GEOS` în `monitor.py`): e evaluat și raportat în
`details.test_geos_excluded`, dar statusul vine doar din celelalte GEO-uri. `--include-test-geo` îl readuce în
verdict. Cu `--geo` explicit se evaluează exact GEO-urile date. Pentru date reale, dați `--geo` cu GEO-urile
operaționale de pe pagina realtime.

**ESMAS** (EGNOS Safety of Life assisted service for Maritime users), din EDAS SDD 3.0, §3.2.2:

- e disponibil din **13 martie 2024**, pentru intrările în porturi, apropierea de porturi și apele de coastă
  ale statelor UE (IMO A.1046);
- spune dacă și cât se pot folosi corecțiile difuzate. Modelul de integritate SBAS din aviație nu e valabil
  pe mare, din cauza reflexiilor, blocajelor și interferențelor din port;
- calculul poziției și al încrederii în ea revine receptorului, combinat cu alți senzori;
- corecțiile pot fi retransmise prin balize IALA sau AIS (IALA G1129).

Are SDD-ul lui ([ESMAS SDD](https://edas-maritime.gsc-europa.eu/documents/egnos-safety-life-assisted-service-maritime-users-esmas)),
pe care nu l-am citit în detaliu. Monitorul nu implementează reguli specifice ESMAS.

## Limitele

- **EGNOS v2 augmentează doar GPS L1.** Nu acoperă Galileo (vine cu EGNOS v3, DFMC L1/L5), GLONASS sau L5.
  Pentru Galileo avem OSNMA, sursa `galileo`.
- **Zona de serviciu se oprește la 40° E.** Estul Mării Negre e în afara ei, iar sud-estul zonei poate fi
  degradat (Service Notice #29, stația Haifa oprită). Vezi „Starea serviciului”.
- EGNOS nu spune nimic despre **semnalul de la fața locului**: nu vede bruiajul, spoofingul sau reflexiile
  din port, care sunt erori locale (OS SDD). Mesajele nu sunt nici autentificate: SBAS L1 nu are semnătură,
  iar CRC-ul prinde doar erorile de transmisie.
- Datele EDAS vin pe internet, nu de la GEO-ul văzut de nava sau terminalul din port.
- Vizibilitatea e calculată din orbite (SGP4, fără mișcarea polului), nu măsurată. E suficientă pentru o mască
  de elevație, nu pentru navigație.
- Nu decodăm corecțiile lente (MT24, MT25), ionosfera (MT18, MT26), degradarea (MT7, MT10) și nici nu
  calculăm nivelurile de protecție (HPL/VPL). Pe acestea se bazează disponibilitatea APV/LPV.
- **Netestat cu date reale:** toate rulările sunt pe date simulate. Nici programul mesajelor simulate și nici
  scenariul `lost` nu sunt modele ale unui incident real.

## Trecerea la date reale

1. Contul de pe `egnos.gsc-europa.eu` nu ajunge. EDAS cere un cont separat pe `edas-maritime.gsc-europa.eu` și o
   cerere pe `/edas/edas-account-generation`, aprobată manual. Datele de acces se pun în `.env` din rădăcină:
   `EDAS_USERNAME`, `EDAS_PASSWORD` și, dacă pachetul SISNeT le cere, `EDAS_SISNET_HOST` și `EDAS_SISNET_PORT`.
   Nu intră în git și nu se afișează. `.venv/bin/python edas.py` arată doar dacă sunt setate.
   Documentația pentru utilizatori înregistrați (pachetul SISNeT, manualul clientului) stă în `egnos/docs/`,
   care e în `egnos/.gitignore`.
2. Fișierele EMS orare se descarcă de pe EDAS FTP, după FTP User Information Package (pachetul de după
   înregistrare). Apoi:
   `.venv/bin/python monitor.py --ems <fisiere>.ems --geo 121,136 --site constanta-terminal --data-source "EDAS FTP EMS"`.
   Evenimentele nu mai au `simulated`.
3. Pentru timp real: clientul SISNeT EDAS, după SISNeT User Information Package. Liniile primite se trec
   în format EMS și intră în `monitor.py --ems -` prin stdin. Încă nu e scris: nu am protocolul de acces EDAS.

## Cum s-ar folosi într-un port

Pentru Portul Constanța, piloți, VTS și operatorii terminalelor:

- un `alert` EGNOS înseamnă că poziția GPS augmentată nu e de încredere: la MT0, pe acel GEO; la UDREI 15, pe
  sateliții afectați. Pentru manevre de precizie (acostare, macarale automatizate, dragare), procedura trece
  la mijloacele independente: radar, AIS, repere vizuale, DGNSS de la balize sau Galileo autentificat;
- în dashboard, alerta apare lângă OSNMA (`galileo`). Dacă ambele sunt verzi, problema e locală (bruiaj,
  spoofing), nu de sistem: aceeași idee ca în restul TrueSignal;
- ESMAS e cadrul oficial pentru apropierea de port. Un receptor maritim compatibil ESMAS ar înlocui
  monitorul nostru bazat pe EDAS, care rămâne o unealtă de supraveghere, nu de navigație: EDAS e
  „non-safety critical”.

## Fișiere

- `sbas.py`: CRC-24Q, decodarea MT0, MT1, MT2–5 și MT6, citirea și scrierea liniilor EMS L1
- `monitor.py`: starea pe GEO, evaluarea pe ferestre și evenimentele `egnos`
- `visibility.py`: sateliții GPS vizibili la un loc (CelesTrak și SGP4)
- `simulate.py`: mesajele simulate în format EMS, scenariile `normal` și `lost`
- `test_egnos.py`: testele
- `edas.py`: verifică dacă datele de acces EDAS sunt în `.env` (fără să le afișeze)
- `requirements.in` și `requirements.txt`, cu hash-uri
- `sim/`, `cache/` și `docs/` (documentația EDAS) nu intră în git
