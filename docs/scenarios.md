# TrueSignal: ce poate merge prost, explicat simplu

Pentru cine e: directorul unui terminal din port, șeful unui parc eolian, dispecerul de tură, comandantul unei unități.
Nu trebuie să știți cum funcționează sateliții. Trebuie să știți **ce s-a întâmplat, cât de grav e și ce faceți acum**.

Fiecare situație are aceeași structură:

1. **Pe scurt**: ce înseamnă, cu o comparație de zi cu zi.
2. **Cum arată în realitate**: un caz real, cu sursa.
3. **Ce poate merge prost**: consecințele, de la cea mai gravă la cea mai mică.
4. **Ce vede operatorul în TrueSignal**: culoarea, sursa, ce scrie pe ecran.
5. **Ce face în primele 15 minute**: pașii, legați de [planul de răspuns](response-plan.md).
6. **Pentru apărare**: aceeași situație într-un context militar.
7. **Pentru specialiști**: detaliul tehnic și modulul din repo.

Versiunea în engleză: [scenarios.en.md](scenarios.en.md). Textele scurte pentru dashboard: [plain-language.json](plain-language.json).
Rezumatul de o pagină pentru pitch: [one-pager-risks.md](one-pager-risks.md).

## Cum citiți acest document

**Culorile din TrueSignal.** Fiecare sursă de date are o stare. Starea locului (terminalul din Constanța sau parcul
eolian din Dobrogea) e cea mai gravă dintre stările surselor lui.

| Culoare | Starea | Ce înseamnă |
| --- | --- | --- |
| verde | **ok** | verificarea s-a făcut și a ieșit bine |
| galben | **avertizare** | verificarea e incompletă sau îndoielnică; folosiți datele cu prudență |
| roșu | **alertă** | verificarea a eșuat; nu folosiți datele acelei surse pentru decizii |
| gri | **necunoscut** | nu am putut verifica: date lipsă sau prea vechi. **Gri nu înseamnă verde** |

**Ce face TrueSignal azi și ce face la un pilot.** Azi, la hackathon, nu avem un receptor de navigație în port. Verificarea
Galileo rulează pe date reale primite de la un receptor din altă parte (rețeaua publică galmon) sau pe o înregistrare.
EGNOS și telemetria din teren rulează pe date simulate. La un pilot, receptorul ar sta la locul monitorizat. Fiecare
situație spune ce se vede azi și ce s-ar vedea la pilot.

**Cum citiți sursele.** Un link simplu înseamnă că pagina a fost deschisă și citită.
**[doar în căutare]**: informația vine din rezumatul unui motor de căutare; pagina nu a fost deschisă.
**[o singură sursă]**: am găsit-o într-o singură sursă. **[inferență]**: concluzia noastră, nu a sursei.
**[exemplu ilustrativ]**: o situație imaginată ca să explicăm, nu un incident real.

**Decizia rămâne la om.** TrueSignal spune ce s-a verificat și ce nu. Nu oprește atacuri, nu localizează un emițător și
nu detectează drone.

## Cuprins

1. [Bruiajul semnalului de navigație](#1-bruiajul-semnalului-de-navigație)
2. [Falsificarea poziției (datele și semnalul)](#2-falsificarea-poziției-datele-și-semnalul)
3. [Retransmiterea semnalului real, cu întârziere](#3-retransmiterea-semnalului-real-cu-întârziere)
4. [EGNOS spune „nu folosiți satelitul X”](#4-egnos-spune-nu-folosiți-satelitul-x)
5. [Imaginea din satelit e modificată](#5-imaginea-din-satelit-e-modificată)
6. [Mesajul din teren e falsificat](#6-mesajul-din-teren-e-falsificat)
7. [Un mesaj vechi din teren e trimis din nou](#7-un-mesaj-vechi-din-teren-e-trimis-din-nou)
8. [Senzorul din teren e acoperit sau mutat](#8-senzorul-din-teren-e-acoperit-sau-mutat)
9. [O navă își oprește AIS-ul](#9-o-navă-își-oprește-ais-ul)
10. [Avioanele din zonă raportează navigație degradată](#10-avioanele-din-zonă-raportează-navigație-degradată)
11. [O sursă tace](#11-o-sursă-tace)
12. [Mai multe surse se degradează împreună](#12-mai-multe-surse-se-degradează-împreună)
13. [Sistemul greșește singur, fără atac](#13-sistemul-greșește-singur-fără-atac)
14. [Furtuna solară](#14-furtuna-solară)
15. [Glosar](#glosar)

---

## 1. Bruiajul semnalului de navigație

**Pe scurt.** Cineva emite zgomot radio peste semnalul sateliților, iar receptorul nu mai aude nimic. E ca într-o sală în
care cineva țipă peste vorbitor: nu auziți un mesaj fals, nu mai auziți nimic.

**Cum arată în realitate**
- În septembrie 2023, șeful Statului Major al Apărării a spus că Rusia bruiază „activ și constant” navigația navelor în
  apele teritoriale ale României ([RFE/RL, 26.10.2023](https://www.rferl.org/a/russia-gps-jamming-black-sea-romania-bulgaria-ukraine/32655397.html)).
- În mai 2025, generalul Gheorghiță Vlad, șeful Statului Major al Apărării, a spus că perturbările apar „în mare parte săptămânal”
  ([Newsweek România, 22.05.2025](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania)).
- În aprilie 2024, aeroportul Tartu (Estonia) a rămas o lună fără zboruri Finnair: apropierea se baza pe GPS, iar
  interferența o făcea inutilizabilă ([Finnair, 29.04.2024](https://www.finnair.com/en/flight-information/archived-travel-information/finnair-suspends-flights-between-helsinki-and-tartu-for-a-month-3383244)).
- În decembrie 2024, vrachierul Meghna Princess a ieșit din rută lângă Ust-Luga în timpul unui bruiaj și a lovit o stâncă
  ([Maritime Executive, 06.03.2025](https://maritime-executive.com/article/union-bangladeshi-bulker-grounded-off-ust-luga-and-was-stuck-for-weeks)) [o singură sursă].

**Ce poate merge prost** (de la cel mai grav)
1. **Oameni:** o navă care manevrează în radă sau o ambarcațiune de serviciu spre un parc offshore își pierde poziția, cu risc de coliziune sau eșuare.
2. **Timp și bani:** manevrele de precizie (acostare, macarale, dragare) se opresc sau trec pe metode mai lente; nave la coadă.
3. **Ceasul:** echipamentele care iau ora din sateliți (rețeaua electrică, telecom) pot pierde sincronizarea dacă bruiajul ține mult.
4. **Obligații legale:** dacă incidentul e semnificativ, operatorul are 24 de ore pentru avertizarea timpurie NIS2 (vezi [planul](response-plan.md), „Raportarea incidentelor”).
5. **Reputație:** „portul în care nu poți naviga” e un mesaj greu de corectat.

**Ce vede operatorul în TrueSignal**
- **Galileo devine gri (necunoscut)**: nu mai sosesc date de verificat. Pe ecran scrie că nu există date verificate, nu „ok”.
- Dacă bruiajul atinge și avioanele din zonă, pagina **Urmărire** arată avioane cu navigație degradată (situația 10).
- **Azi:** nu vedem bruiajul din port, pentru că nu avem receptor acolo. **La pilot:** receptorul din port ar trece Galileo pe gri imediat.

**Ce face în primele 15 minute** ([plan: `unknown`](response-plan.md), apoi [plan: interferență GNSS](response-plan.md) dacă se adaugă altă sursă)
1. Tratați gri ca problemă, nu ca liniște. Bruiajul se vede întâi ca tăcere.
2. Verificați legătura: modulul pornit, rețeaua, serviciul extern.
3. Dacă nu e o problemă tehnică: nu mai luați decizii pe poziția și ora din sateliți. Treceți pe radar, VHF, pilotaj, repere vizuale, ceasul local.
4. Anunțați căpitănia (port) sau dispecerul energetic (parc). Notați ora de început.

**Pentru apărare** [exemplu ilustrativ]. O echipă care operează drone de supraveghere pe coastă pierde poziția dronelor.
Gri pe Galileo la locul echipei e semnalul să treacă pe zbor manual sau pe navigație inerțială și să nu mai planifice
misiuni pe hărți care presupun poziție precisă.

**Pentru specialiști.** Bruiajul îneacă semnalul E1, deci OSNMA nu mai primește tag-uri. `galileo/run_osnma.py` dă
`unknown` când nu are ce verifica; dashboard-ul trece sursa pe `unknown` și când nu mai vin evenimente (limita de vechime
`STALE_DEFAULT_MIN`, `dashboard/verdict.py`). Un receptor ar vedea C/N0 scăzut și AGC modificat; noi nu avem acces la
aceste mărimi fără receptor (`docs/research/technical.md` §1). Vezi și `docs/threat-model.md` R3.

---

## 2. Falsificarea poziției (datele și semnalul)

**Pe scurt.** Cineva nu mai acoperă semnalul, ci vă dă unul fals, care pare normal. E ca un indicator rutier mutat în
timpul nopții: drumul arată la fel, dar duce în altă parte. Sunt două variante:
- **datele false:** satelitul pare să spună altceva despre el însuși (de exemplu, unde se află);
- **semnalul fals:** un emițător de la sol imită sateliții, ca receptorul să calculeze o poziție greșită.

**Cum arată în realitate**
- **Marea Neagră, iunie 2017.** Peste 20 de nave lângă Novorossiysk primeau poziții pe uscat, la peste 25 de mile marine
  de locul real. Receptorul unei nave își considera totuși poziția „sigură în 100 m”
  ([MARAD 2017-005A](https://www.maritime.dot.gov/msci/2017-005a-black-sea-gps-interference), [MARAD 2017-006](https://www.maritime.dot.gov/msci/2017-006-global-gps-disruption)).
- **La est de Constanța, primăvara 2025.** Spire scrie că semnalele falsificate deasupra Mării Negre au ajuns aproape
  zilnic; pe AIS, navele apăreau pe uscat sau se învârteau în cerc
  ([Spire, 24.09.2025](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/)).
- **Golful Gdańsk, 2025.** Cercetătorii au măsurat la bordul unei nave o tehnică precisă: **se falsifică doar GPS și se bruiază
  celelalte sisteme**, ca receptorul să nu le poată compara ([Maritime Executive, 22.12.2025](https://maritime-executive.com/article/study-baltic-gps-disruption-comes-from-a-tactically-controlled-network)).
- **Datele false (testat, nu incident):** ESA a testat Galileo cu autentificare la campania norvegiană Jammertest. Receptoarele
  au deosebit mesajul autentic de cel modificat ([ESA, 24.02.2026](https://www.esa.int/Applications/Satellite_navigation/Galileo_vs._spoofing_ESA_tests_in_real-world_environments)).
  Nu am găsit un incident public în care s-au modificat doar datele de navigație.

**Ce poate merge prost** (de la cel mai grav)
1. **Oameni:** o navă care crede că e pe canal, dar e lângă dig. Spre deosebire de bruiaj, nimic nu sună: echipamentul spune că totul e în regulă.
2. **Bani și infrastructură:** o macara sau un utilaj automat așezat greșit; o navă de serviciu care ancorează peste un cablu.
3. **Ceasul:** un ceas de stație electrică „mutat” cu câteva microsecunde poate da măsurători greșite fără nicio alarmă (`docs/research/market.md` §2) [doar în căutare].
4. **Dovezi:** jurnalele cu poziții false devin probe greșite într-o anchetă.
5. **Obligații legale:** un incident cauzat de acțiuni răuvoitoare intră la avertizarea timpurie NIS2 în 24 de ore.

**Ce vede operatorul în TrueSignal**
- **Datele false de la Galileo: Galileo devine roșu (alertă).** Fișa arată sateliții care nu au trecut verificarea.
- **Semnalul fals doar pe GPS, cu Galileo bruiat (Gdańsk): Galileo devine gri (necunoscut), nu roșu.** TrueSignal spune „nu pot confirma”, nu „atac detectat”.
- **Semnalul fals doar pe GPS, cu Galileo nebruiat:** azi **nu îl vedem**; ar trebui comparate pozițiile GPS și Galileo, verificare propusă pentru pilot.
- **Azi:** alerta din exercițiu e jucată pe o înregistrare reală, cu datele unui satelit modificate. **La pilot:** același cod, pe receptorul din port.

**Ce face în primele 15 minute** ([plan: Galileo `alert`](response-plan.md))
1. Verificați pe ecran sateliții afectați și dacă alerta e a locului sau a întregii zone.
2. Nu mai folosiți poziția și ora din sateliți pentru decizii. Treceți pe radar, VHF, pilotaj, ceasul local.
3. Anunțați navele care manevrează (prin VHF) și dispecerul: navigația prin satelit e suspectă în zonă.
4. Notați ora de început și salvați fișa verdictului.

**Pentru apărare** [exemplu ilustrativ]. Un convoi logistic care încarcă echipament militar într-un terminal depinde de
poziția utilajelor și a navelor. Roșu pe Galileo la terminal înseamnă: poziția din satelit nu se folosește pentru
manevre, iar comanda e anunțată că zona e posibil vizată.

**Pentru specialiști.** OSNMA autentifică mesajul de navigație Galileo (efemeride, ceas, stare) prin lanțul TESLA. Un tag
eșuat, o cheie TESLA sau un DSM-KROOT neverificat dau `alert` în `galileo/run_osnma.py`, cu `details.sats_failed`.
Exercițiul joacă atacul cu `run_osnma.py sbf --tamper-svid 19` (marcat `simulated`). OSNMA nu autentifică măsurătorile de
distanță („Ranging: NO”, OSNMA SDD 1.0) și nu acoperă GPS. Comparația GPS–Galileo nu există în cod
(`docs/research/incidents.md` 1.3, 1.9; `docs/threat-model.md` R4).

---

## 3. Retransmiterea semnalului real, cu întârziere

**Pe scurt.** Cineva înregistrează semnalul adevărat al sateliților și îl redă puțin mai târziu, mai tare. E ca o
înregistrare veche pusă la telefon: vocea e chiar a persoanei, dar nu vorbește acum. Receptorul calculează o poziție sau o
oră greșită din date perfect autentice.

**Cum arată în realitate**
- Nu am găsit un incident public confirmat de retransmitere în Marea Neagră.
- **La un test real**, la Jammertest 2023 (Norvegia), un receptor cu autentificare Galileo a raportat navigația ca
  autentică în timpul retransmiterii ([InsideGNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)).
- Septentrio scrie că autentificarea Galileo poate fi păcălită de retransmitere
  ([Septentrio](https://www.septentrio.com/en/learn-more/insights/most-secure-gnss-receiver-results-jammertest-norway)) [doar în căutare].

**Ce poate merge prost** (de la cel mai grav)
1. **Oameni:** aceleași riscuri ca la falsificare (situația 2), dar mai greu de bănuit, pentru că datele chiar sunt autentice.
2. **Ceasul:** ora calculată e decalată. Echipamentele care se sincronizează pe ea pot deriva fără alarmă.
3. **Încredere falsă:** un sistem care se bazează doar pe autentificare arată verde.

**Ce vede operatorul în TrueSignal**
- **Azi, Galileo poate rămâne verde.** Spunem asta deschis: autentificarea Galileo nu prinde singură retransmiterea.
- Indicii indirecte, dacă apar: avioanele din zonă degradate (situația 10), EGNOS sau alte surse degradate în același timp (situația 12).
- **La pilot:** verificări suplimentare pe receptorul local: salturi de oră, puterea semnalului, poziția față de locul cunoscut (`docs/threat-model.md` R4). Nu sunt construite încă.

**Ce face în primele 15 minute**
Nu există o alertă dedicată azi. Dacă alte surse dau semne, urmați [planul de interferență GNSS](response-plan.md).
Dacă echipajele raportează poziții ciudate cu Galileo verde: tratați poziția din satelit ca suspectă și treceți pe
mijloace independente, ca la situația 2.

**Pentru apărare** [exemplu ilustrativ]. Retransmiterea e tehnica potrivită pentru a muta discret o dronă sau ceasul unui
sistem de comunicații. O unitate nu trebuie să considere „autentificat” egal cu „sigur”. Verdictul TrueSignal e o
verificare necesară, nu suficientă.

**Pentru specialiști.** OSNMA verifică conținutul mesajului, nu momentul sosirii. O retransmitere cu întârziere mai mică
decât fereastra TESLA (B < 15 s față de GST, Receiver Guidelines 1.3) trece de verificare. Detecția cere date de receptor
(C/N0, AGC, salturi de pseudodistanță, ceas extern). Vezi `docs/research/technical.md` §1–2, `docs/threat-model.md` R4.

---

## 4. EGNOS spune „nu folosiți satelitul X”

**Pe scurt.** EGNOS e un serviciu european care urmărește sateliții GPS și anunță când unul nu mai e de încredere. E ca
anunțul din gară: „nu urcați în trenul de la linia 3”. Când EGNOS spune „nu folosiți”, problema e la sistem, nu neapărat
la voi.

**Cum arată în realitate**
- **13–17 octombrie 2025:** toate serviciile EGNOS au fost întrerupte. Serviciul pentru aviație și cel maritim au revenit
  abia după circa patru zile ([EGNOS Service Notice #35](https://egnos.gsc-europa.eu/documents/egnos-service-notice-35-egnos-service-fully-recovered)).
- **10–12 mai 2024, SUA:** la o furtună solară puternică, echivalentul american al EGNOS și-a declarat singur
  indisponibilitatea pentru ghidajul vertical, în loc să dea date proaste ([FAA, DR 158](https://www.nstb.tc.faa.gov/Discrepancy%20Reports%20PDF/DR%20158%20Iono%20Activity%20May%2010%20-%2012%202024.pdf)).

**Ce poate merge prost** (de la cel mai grav)
1. **Oameni:** o manevră de precizie (acostare, apropiere) făcută pe o poziție GPS corectată de EGNOS, deși EGNOS spunea să nu fie folosită.
2. **Timp:** manevrele de precizie trec pe metode mai lente.
3. **Confuzie:** fără context, o problemă a sistemului european poate fi luată drept atac local, sau invers.

**Ce vede operatorul în TrueSignal**
- **EGNOS devine roșu (alertă)** când un satelit EGNOS spune „nu folosiți” sau când un satelit GPS vizibil din port e marcat „nu folosiți”.
- **Galben (avertizare)** când sateliții nu sunt urmăriți sau sunt prea puțini.
- **Gri (necunoscut)** când nu vin mesaje proaspete.
- Fișa arată care satelit și ce s-a spus. **Azi, datele EGNOS sunt simulate** (nu avem încă cont la serviciul de date EDAS).

**Ce face în primele 15 minute** ([plan: EGNOS `alert`](response-plan.md))
1. Citiți pe ecran ce a declanșat alerta: satelitul EGNOS sau anumiți sateliți GPS.
2. Nu mai folosiți corecțiile EGNOS pentru sateliții afectați.
3. Manevrele de precizie trec pe radar, AIS, repere vizuale sau Galileo autentificat.
4. Comparați cu Galileo: EGNOS roșu și Galileo verde arată o problemă de sistem; ambele verzi, dar cu poziții diferite, arată o problemă locală.

**Pentru apărare** [exemplu ilustrativ]. O bază aeriană de pe coastă care folosește apropieri ghidate prin satelit află din
TrueSignal, lângă celelalte surse, dacă problema e a sistemului european sau a zonei ei.

**Pentru specialiști.** `egnos/monitor.py` decodează MT0 (Don't use), MT1, MT2–5 și MT6 (UDREI 15 = Don't Use; 14 = Not
Monitored), cu CRC-24Q și vizibilitatea GPS la terminal. Nu citește corecțiile ionosferice (MT18, MT26). EGNOS v2
augmentează doar GPS L1, mesajele SBAS nu sunt autentificate, iar datele vin prin EDAS, nu din semnalul primit în port.
Zona de serviciu se oprește la 40° E. Simulator: `egnos/simulate.py`. Vezi `docs/research/technical.md` §3.

---

## 5. Imaginea din satelit e modificată

**Pe scurt.** Echipa folosește imagini Copernicus (Sentinel) ale portului sau ale coastei pentru rapoarte și decizii.
Cineva schimbă imaginea pe drum. E ca o fotografie retușată pusă într-un dosar: arată credibil, dar nu mai e originalul.
TrueSignal verifică sigiliul imaginii, nu ce se vede în ea.

**Cum arată în realitate**
- **Nu am găsit niciun caz documentat de imagine Copernicus falsificată.** Spunem asta deschis.
- **Martie 2026:** imagini din satelit false, făcute cu inteligență artificială, au circulat în războiul SUA–Israel–Iran, cu milioane de vizualizări ([AFP prin Dawn, 09.03.2026](https://www.dawn.com/news/1980066)).
- **Bucha, aprilie 2022:** imaginile din satelit cu proveniență verificabilă au fost dovada contra unei negări ([AFP prin Dawn, 06.04.2022](https://www.dawn.com/news/1683642)).

**Ce poate merge prost** (de la cel mai grav)
1. **Decizii greșite:** o evaluare a pagubelor, a unei pete de petrol sau a navelor din radă făcută pe o imagine schimbată.
2. **Dovezi respinse:** o imagine pe care nu o puteți apăra în fața unei autorități sau a unei instanțe.
3. **Obligații legale:** NIS2 cere jurnalizare și trasabilitate (OUG 155/2024, art. 11; `docs/research/market.md` §3.1).
4. **Reputație:** un raport public bazat pe o imagine falsă.

**Ce vede operatorul în TrueSignal**
- **Copernicus devine roșu (alertă)**: fișa arată ce fișier din produs s-a schimbat (de exemplu o bandă de culoare).
- **Galben (avertizare)** când verificarea s-a făcut doar pe date păstrate local sau cu un certificat necunoscut.
- **Azi:** verificarea e reală, pe un produs Sentinel-2 real. Modificarea e jucată pe o copie (marcată simulată).

**Ce face în primele 15 minute** ([plan: Copernicus `alert`](response-plan.md))
1. Nu folosiți imaginea în niciun raport sau decizie.
2. Notați fișierele modificate.
3. Descărcați din nou produsul din Copernicus și verificați-l.
4. Nu ștergeți copia modificată: păstrați-o ca probă.

**Pentru apărare** [exemplu ilustrativ]. O analiză a coastei înaintea unei operațiuni folosește doar imagini care trec
verificarea. O imagine fără proveniență nu intră în raport.

**Pentru specialiști.** `copernicus/cop_verify.py verify` compară sumele din catalogul CDSE și urma semnată Traceability
(RSA-SHA256, cheie fixată în `TRACE_KEY_PINS`). Lanțul certificatului nu e verificat până la o rădăcină. Un produs alterat
înainte de urma CREATE nu se vede. În septembrie 2025, CDSE a recalculat sumele pentru unele produse, deci o nepotrivire
nu e automat atac (`docs/research/why-not-standard.md` §3). Vezi `docs/threat-model.md` R5.

---

## 6. Mesajul din teren e falsificat

**Pe scurt.** La loc stă o cutie mică cu senzori, care trimite valori prin satelit (Kineis). Fiecare mesaj are o semnătură
secretă. Cineva trimite un mesaj cu valori inventate, dar nu știe semnătura. E ca o scrisoare cu semnătura falsificată:
conținutul pare normal, semnătura nu se potrivește.

**Cum arată în realitate**
- **24 februarie 2022, Viasat:** un atac asupra rețelei de la sol a unui operator de satelit a lăsat 5.800 de turbine
  Enercon fără monitorizare și control de la distanță ([Viasat](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/), [Power Technology](https://www.power-technology.com/news/enercon-turbine-disruption/)).
  Arată că rețeaua dintre teren și operator poate fi compromisă.
- **29 decembrie 2025, Polonia:** peste 30 de parcuri eoliene și solare atacate; echipamentele de comunicație ale stațiilor
  au fost distruse ([CERT Polska, 30.01.2026](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/)).
- Nu am găsit un caz public de mesaj falsificat pe o rețea IoT prin satelit.

**Ce poate merge prost** (de la cel mai grav)
1. **Decizii greșite:** valori false („totul e normal” sau „alarmă”) despre un loc izolat, unde nu ajungeți repede.
2. **Atacatorul învață:** încercări repetate pot însemna că cineva sondează sistemul.
3. **Timp:** o echipă trimisă degeaba sau, invers, netrimisă la timp.
4. **Obligații legale:** un incident pe un loc critic intră la raportarea NIS2 sau CER.

**Ce vede operatorul în TrueSignal**
- **Telemetria Kineis devine roșie (alertă)**: „semnătură greșită”. Valorile din mesaj nu sunt afișate ca reale.
- De la 5 eșecuri într-o oră, motivul spune „posibilă sondare sau cheie greșită”.
- **Azi:** decodorul e real, mesajele sunt simulate. Placa nu a trimis încă prin satelit.

**Ce face în primele 15 minute** ([plan: Kineis `alert`](response-plan.md))
1. Ignorați mesajele respinse. Valorile din ele nu sunt de încredere.
2. Citiți tipul: semnătură greșită (acum) sau mesaj repetat (situația 7).
3. Dacă eșecurile se repetă, trimiteți echipa de teren să verifice cutia și sigiliul.
4. Urmăriți locul pe celelalte surse (comparația cu cerul, vizita).

**Pentru apărare** [exemplu ilustrativ]. Senzorii de perimetru ai unei instalații izolate trimit prin satelit, pe o rețea
separată de cea principală. Un mesaj falsificat nu trece drept real, chiar dacă rețeaua dintre ei și comandă e compromisă.

**Pentru specialiști.** Payload de 23 de octeți: măsurători, contor (4 octeți), HMAC-SHA256 trunchiat la 8 octeți,
starea OSNMA, versiunea. `bridge/decoder.py` verifică HMAC în timp constant; `FAILURE_THRESHOLD` = 5 pe oră. Limită
majoră: cheia stă în flash-ul plăcii și poate fi citită de cine are placa (`docs/threat-model.md` R1, R6).

---

## 7. Un mesaj vechi din teren e trimis din nou

**Pe scurt.** Cineva păstrează un mesaj autentic, cu semnătura corectă, și îl trimite din nou mai târziu. E ca un mesaj
„Am ajuns, totul e bine” de ieri, trimis din nou azi: e scris chiar de persoana respectivă, dar nu spune nimic despre acum.

**Cum arată în realitate**
- Nu am găsit un caz public de mesaj repetat pe o rețea IoT prin satelit. Tehnica e listată în cadrele de securitate
  spațială (SPARTA EX-0001 Replay; `docs/threat-model.md` R2).
- Principiul e cunoscut din Stuxnet: operatorii vedeau valori „normale” înregistrate dinainte (situația 8)
  ([Foreign Policy](https://foreignpolicy.com/2013/11/19/stuxnets-secret-twin/)) [doar în căutare].

**Ce poate merge prost** (de la cel mai grav)
1. **Locul pare în regulă când nu e:** un mesaj „normal” repetat poate acoperi o intruziune sau o avarie.
2. **Timp:** dispecerul nu trimite echipa, pentru că „locul raportează”.
3. **Obligații legale:** ca la situația 6.

**Ce vede operatorul în TrueSignal**
- **Telemetria Kineis devine roșie (alertă)**: „mesaj repetat” (contorul nu e nou).
- Un duplicat identic, primit în 10 minute, e ignorat fără alarmă: rețeaua poate livra același mesaj de două ori.
- **Azi:** pe date simulate.

**Ce face în primele 15 minute** ([plan: Kineis `alert`](response-plan.md))
1. Ignorați mesajul repetat.
2. Verificați dacă au sosit mesaje noi, autentice, după el.
3. Dacă repetarea continuă și nu vin mesaje noi, tratați locul ca necunoscut și trimiteți echipa de teren.

**Pentru apărare** [exemplu ilustrativ]. Un adversar care a capturat mesajul „perimetru intact” al unui post izolat nu îl
poate refolosi.

**Pentru specialiști.** Contorul semnat e scris în EEPROM înainte de trimitere. Decodorul respinge contoarele mai mici
sau egale cu ultimul acceptat și nu avansează la mesaje respinse; `DUPLICATE_WINDOW_S` = 600. Limită: un mesaj reținut și
livrat mai târziu, înaintea unuia mai nou, e acceptat, pentru că payload-ul nu are oră semnată (`docs/threat-model.md` R2-E).

---

## 8. Senzorul din teren e acoperit sau mutat

**Pe scurt.** Mesajul e autentic și nou, dar ce măsoară senzorul e fals: cineva l-a acoperit, l-a mutat sau umblă la el.
E ca o cameră de supraveghere cu o poză lipită pe obiectiv: transmite perfect, dar arată altceva. TrueSignal compară
lumina măsurată cu cât soare ar trebui să fie acolo, după datele Copernicus CAMS.

**Cum arată în realitate**
- **Stuxnet, 2009–2010:** operatorii vedeau valori normale, înregistrate dinainte, în timp ce centrifugele erau atacate
  ([Foreign Policy](https://foreignpolicy.com/2013/11/19/stuxnets-secret-twin/)) [doar în căutare]. O semnătură nu ajută
  când valoarea e falsă înainte de a fi semnată.
- Nu am găsit un incident public cu un senzor de lumină acoperit.

**Ce poate merge prost** (de la cel mai grav)
1. **Intruziune ascunsă:** un senzor de perimetru neutralizat chiar înainte de o intrare.
2. **Decizii greșite:** valori false, dar cu semnătură corectă, sunt crezute.
3. **Timp și bani:** o vizită pe teren care putea fi evitată (nori), sau una amânată greșit.

**Ce vede operatorul în TrueSignal**
- **Plauzibilitatea CAMS devine roșie (alertă)**: senzor întunecat ziua, deși cerul ar trebui să fie luminos.
- **Galben (avertizare)**: lumină noaptea (sursă artificială, senzor mutat) sau lumină mult sub tiparul zilei (nori sau senzor parțial acoperit).
- Kineis poate rămâne verde în același timp. Asta e ideea: mesajul e autentic, conținutul e neplauzibil.
- **Azi:** comparația e reală, pe mesaje simulate.

**Ce face în primele 15 minute** ([plan: CAMS `alert`](response-plan.md))
1. Marcați senzorul ca suspect.
2. Verificați cu o cameră a locului sau programați o vizită.
3. Nu folosiți valorile senzorului în decizii până la verificare.

**Pentru apărare** [exemplu ilustrativ]. Un senzor acoperit la poarta unei instalații de pe coastă, în plină zi, apare ca
roșu, chiar dacă mesajele lui sunt semnate corect.

**Pentru specialiști.** `cams/check.py` compară lumina brută (0–255, necalibrată) cu radiația de cer senin (CAMS McClear
prin ADS, până la D-1; pvlib local pentru momentul curent), pe tipar: zi și noapte, corelație Spearman, raport față de
cer senin. Norii pot da `warning` fals. Plauzibil nu înseamnă autentic: cine are cheia și repetă tiparul unei zile reale
trece testul (`docs/threat-model.md` R11).

---

## 9. O navă își oprește AIS-ul

**Pe scurt.** Navele mari transmit public cine sunt și unde sunt (AIS). Radarul din satelit (Sentinel-1) vede navele și
fără AIS. O navă care apare pe radar, dar nu transmite, e ca o mașină care circulă noaptea fără faruri și fără numere: nu
e neapărat un infractor, dar trebuie verificată.

**Cum arată în realitate**
- **Sevastopol, 2022–2023:** Bellingcat a găsit cel puțin 179 de zile, în primul an al invaziei, în care nave stăteau la
  terminalul de cereale Avlita cu AIS-ul aparent oprit. A folosit imagini comerciale și radarul Sentinel-1
  ([Bellingcat, 11.05.2023](https://bellingcat.com/news/2023/05/11/grain-trail-tracking-russias-ghost-ships-with-satellite-imagery)).
- **Constanța, 17 noiembrie 2026 (măsurătoarea noastră, date reale Global Fishing Watch):** la o trecere Sentinel-1, 24 de
  nave detectate în zonă, 23 cu AIS, una fără.

**Ce poate merge prost** (de la cel mai grav)
1. **Securitate:** o navă care nu vrea să fie văzută lângă terminal, cabluri sau platforme.
2. **Navigație:** o navă invizibilă pe AIS e un risc de coliziune pentru celelalte.
3. **Alarme false:** AIS-ul poate fi oprit legal (nave militare sau de stat), din greșeală, sau nava e prea mică pentru AIS.

**Ce vede operatorul în TrueSignal**
- **„Nave fără AIS” devine galben (avertizare), niciodată roșu.** Datele vin cu 2–5 zile întârziere, iar o singură sursă nu susține o alertă.
- Pe hartă: puncte mov acolo unde radarul a văzut nave fără AIS.
- Azi, datele sunt reale (Global Fishing Watch); exercițiul folosește un exemplu simulat.

**Ce face în primele 15 minute** ([plan: nave fără AIS `warning`](response-plan.md))
1. Notați ora trecerii satelitului și pozițiile.
2. Întrebați VTS-ul sau căpitănia ce nave erau atunci acolo.
3. Verificați dacă detecția se repetă în același loc (poate fi un obiect fix).
4. Comparați cu celelalte surse ale terminalului din aceeași perioadă.

**Pentru apărare** [exemplu ilustrativ]. Pentru o unitate navală, o navă fără AIS lângă infrastructura subacvatică e
context pentru patrulare. Întârzierea de zile face din ea o unealtă de analiză, nu de reacție imediată.

**Pentru specialiști.** `maritime/gfw.py`: API-ul Global Fishing Watch 4Wings, dataset `public-global-sar-presence`,
detecții Sentinel-1 potrivite cu AIS (`matched=false` = fără AIS). Revizitare la 6–12 zile; SAR vede mai ales nave peste
15 m. Atribuire: „Powered by Global Fishing Watch”, CC BY-NC 4.0. Vezi `docs/research/why-not-standard.md` §6.

---

## 10. Avioanele din zonă raportează navigație degradată

**Pe scurt.** Fiecare avion de linie transmite, pe lângă poziție, cât de sigur e de ea (ADS-B). Când avioanele care trec
pe lângă port încep să spună „nu mai sunt sigur unde sunt”, e probabil interferență în zonă. Avioanele sunt ca niște
martori care trec des prin cartier și pot spune când ceva nu e în regulă.

**Cum arată în realitate**
- **EASA, noiembrie 2026:** regiunea de zbor București e pe locul 6 în ultimele 7 zile în lista regiunilor afectate de
  bruiaj și falsificare, pe baza datelor avioanelor, cu datele din 25.11.2026 ([EASA](https://www.easa.europa.eu/en/domains/air-operations/global-navigation-satellite-system-outages-and-alterations); lista se schimbă săptămânal).
- **Octombrie 2024:** datele de satelit ale avioanelor arată falsificare lângă Boboc (Buzău), Tulcea–Babadag și
  Galați–Reni ([Spire, 24.09.2025](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/)) [o singură sursă pentru cifre].
- **28 noiembrie 2026, 08:53 UTC (măsurătoarea noastră, date reale adsb.lol):** 2 din 24 de avioane din jurul Constanței
  aveau navigația degradată. Ziua precedentă, GPSJam arăta cele mai afectate zone pe mare, la 65–150 km sud-est de Constanța.

**Ce poate merge prost** (de la cel mai grav)
1. Interferența văzută din aer poate atinge și navele și echipamentele de la sol: aceleași riscuri ca la situațiile 1 și 2.
2. **Timp:** fără un semnal timpuriu, portul află abia când o navă raportează probleme.
3. **Alarme false:** unele avioane raportează mereu valori slabe (echipament vechi).

**Ce vede operatorul în TrueSignal**
- Pagina **Urmărire**: avioanele din jurul locului, cele degradate marcate pe hartă.
- **Galben**: câteva avioane degradate. **Roșu**: multe avioane degradate, cu cel puțin 10 avioane și 3 degradate. **Gri**: prea puține avioane (noaptea).
- La o furtună solară, motivul spune „cauză posibil naturală” (situația 14).
- **Limite:** avioanele zboară la altitudine, pe rute. **ADS-B nu vede la sol**: un bruiaj mic în port poate să nu atingă avioanele, iar un avion degradat la 200 km nu înseamnă bruiaj în port.
- **Azi:** sursa e în pagina Urmărire; intrarea ei în culoarea locului și în corelare nu e încă făcută.

**Ce face în primele 15 minute** (nu există încă o secțiune dedicată în [plan](response-plan.md); urmați „avertizare”, apoi „interferență GNSS”)
1. Uitați-vă unde sunt avioanele degradate: deasupra portului sau departe.
2. Verificați celelalte surse ale locului pentru aceeași perioadă.
3. Dacă sunt aproape și durează: anunțați căpitănia sau dispecerul energetic că zona e probabil afectată.
4. Dacă o altă sursă se degradează în paralel, treceți la situația 12.

**Pentru apărare** [exemplu ilustrativ]. Pentru o unitate care operează drone pe coastă, avioanele degradate pe marginea
mării sunt un avertisment timpuriu, înainte ca propriile drone să piardă poziția.

**Pentru specialiști.** `adsb/monitor.py` și `adsb/adsb.py` (adsb.lol `/v2/point`, rază implicită 150 NM). Degradat =
NIC < 7 sau NACp < 8 (minimele 14 CFR 91.227). Ponderea pe zonă, corectată ca la GPSJam: `(n_degradate − 1) / n_cu_integritate`;
`warning` > 2 %, `alert` > 10 % cu ≥ 10 avioane și ≥ 3 degradate; `unknown` sub 5 avioane cu integritate. Kp ≥ 5 (NOAA)
adaugă `possible_natural_cause`, nu scade starea. Falsificarea bine făcută păstrează NIC/NACp bune și nu se vede. Datele
ADS-B nu sunt autentificate. Atribuire: „ADS-B data: adsb.lol, ODbL 1.0”. Vezi `adsb/README.md`, „Limite”.

---

## 11. O sursă tace

**Pe scurt.** O sursă nu mai trimite nimic. Liniștea nu înseamnă că totul e bine. E ca paznicul care nu mai răspunde la
stație: poate i s-a descărcat bateria, poate s-a întâmplat ceva. TrueSignal arată atunci **gri (necunoscut)**, nu ultimul verde.

**Cum arată în realitate**
- **24 noiembrie 2026:** autentificarea Galileo a fost oprită planificat câteva ore ([GSC, notificări](https://www.gsc-europa.eu/system-status/user-notifications-archived)).
  Un sistem care ar trata lipsa verificării ca „ok” ar fi arătat verde.
- **Viasat, 2022:** 5.800 de turbine au continuat să producă, dar operatorul nu le mai vedea ([Power Technology](https://www.power-technology.com/news/enercon-turbine-disruption/)).
- **Polonia, decembrie 2025:** parcurile au produs în continuare, dar au pierdut legătura cu operatorul rețelei ([CERT Polska](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/)).

**Ce poate merge prost** (de la cel mai grav)
1. **Orbire:** operatorul crede că vede locul, dar se uită la date vechi.
2. **Atac ascuns:** bruiajul sau tăierea legăturii arată, la început, doar ca tăcere.
3. **Timp:** problema e descoperită abia la următoarea vizită.

**Ce vede operatorul în TrueSignal**
- **Sursa devine gri (necunoscut)** după o limită de timp pe sursă (de exemplu 2 minute la Galileo, 15 la telemetria din teren, 24 de ore la Copernicus).
- Locul nu poate fi verde cât timp o sursă a lui e gri.

**Ce face în primele 15 minute** ([plan: `unknown` prelungit](response-plan.md))
1. Tratați sursa tăcută ca problemă.
2. Verificați legătura: modulul, rețeaua, serviciul extern.
3. Pentru telemetria din teren: verificați orarul trecerilor satelitului înainte de a declara problema.
4. Dacă tăcerea se suprapune cu alte alerte, anunțați responsabilul de securitate.

**Pentru apărare** [exemplu ilustrativ]. Un post de observare care nu mai raportează nu e „liniștit”. E necunoscut până
la contact.

**Pentru specialiști.** Contract: date lipsă înseamnă `unknown`, niciodată `ok` (`contracts/README.md`). `STALE_DEFAULT_MIN` în
`dashboard/verdict.py`: galileo 2, kineis 15, cams 15, copernicus 1440, egnos 5, maritime 10080 minute. Ore din viitor
respinse (`MAX_FUTURE`). Pe teren, limita kineis trebuie reglată pe trecerile reale (`docs/threat-model.md` R3).

---

## 12. Mai multe surse se degradează împreună

**Pe scurt.** Fiecare semn, luat separat, poate avea o explicație banală. Când mai multe surse independente se strică în
aceeași jumătate de oră, la același loc, e altceva. E ca mai mulți martori care nu se cunosc și spun același lucru.

**Cum arată în realitate**
- **Novorossiysk, 2017:** fiecare receptor spunea că totul e în regulă. Comandantul a confirmat problema abia vorbind pe VHF
  cu trei nave și văzând pe radar ținte AIS fără ecou ([MARAD 2017-005A](https://www.maritime.dot.gov/msci/2017-005a-black-sea-gps-interference), [Inside GNSS](https://insidegnss.com/reports-of-mass-gps-spoofing-attack-in-the-black-sea-strengthen-calls-for-pnt-backup/)).
  Corelarea a fost făcută de om, la bord.
- **Golful Gdańsk, 2025:** falsificare pe un sistem și bruiaj pe celelalte, în același timp ([Maritime Executive](https://maritime-executive.com/article/study-baltic-gps-disruption-comes-from-a-tactically-controlled-network)).

**Ce poate merge prost** (de la cel mai grav)
1. **Atac coordonat nevăzut:** alerte mici, tratate separat de oameni diferiți, fără ca cineva să vadă imaginea întreagă.
2. **Reacție lentă:** fiecare echipă își rezolvă alerta, iar zona rămâne pe navigație nesigură.
3. **Obligații legale:** un incident semnificativ, probabil răuvoitor, cu termen de 24 de ore la NIS2 și CER.

**Ce vede operatorul în TrueSignal**
- Un **banner de incident**: „Interferență GNSS probabilă la [loc]” sau „Posibilă compromitere pe teren la [loc]”.
- **Încredere medie** la două surse, **ridicată** la trei. Banner-ul arată sursele, de când e degradată fiecare și planul.
- Două tipuri azi:
  - **interferență GNSS**: Galileo, EGNOS, navele fără AIS și avioanele (ADS-B);
  - **compromitere pe teren**: mesaj din teren respins și senzor neplauzibil la același loc.

**Ce face în primele 15 minute** ([plan: interferență GNSS](response-plan.md); la teren, [plan: Kineis](response-plan.md))
1. Deschideți **un singur incident**, cu ora primei surse degradate. Salvați fișa fiecărui loc afectat.
2. **Toate locurile din zonă** trec pe mijloace fără satelit, nu doar locul cu banner.
3. Anunțați autoritatea: VTS sau căpitănia (port), dispecerul energetic (parc). Spuneți zona, ora, sursele, încrederea.
4. Responsabilul de securitate pregătește avertizarea timpurie NIS2 (24 de ore).

**Pentru apărare** [exemplu ilustrativ]. Pentru protecția unei instalații de pe coastă, banner-ul e momentul în care
centrul de comandă trece pe proceduri de mediu contestat, în loc să trateze trei alarme mici separat.

**Pentru specialiști.** `correlate` în `dashboard/verdict.py`, `CORRELATION_RULES`: `gnss_interference` (galileo, egnos,
maritime, adsb; `maritime` intră ca sursă întârziată, cu ultima trecere degradată) și `field_compromise` (kineis, cams).
Fereastră implicită 30 de minute; ≥ 2 surse = `medium`, ≥ 3 = `high`. Verdictul locului nu se schimbă, banner-ul se
adaugă. Exercițiul verifică `gnss_interference` la Constanța cu încredere `high` (`drill/README.md`, pasul 4b).
`adsb` e deja în regulă (`verdict.py`, `CORRELATION_RULES`; la fel în `jamming-faq.md`).

---

## 13. Sistemul greșește singur, fără atac

**Pe scurt.** Uneori nu e niciun atacator. Sistemul de sateliți transmite o informație greșită, dar autentică. E ca un
ceas de gară care rămâne în urmă: nimeni nu l-a stricat, dar trenurile pleacă la ora greșită.

**Cum arată în realitate**
- **GPS, 26 ianuarie 2016:** o eroare la sol a decalat ora transmisă de mai mulți sateliți cu circa 13 microsecunde, timp
  de până la 12 ore ([GPS World, 24.02.2016](https://www.gpsworld.com/world-dodges-gps-bullet/)).
- **Galileo, 11–18 iulie 2019:** un defect la sol a degradat serviciul pe toți sateliții, circa o săptămână ([DLR, 19.07.2019](https://www.dlr.de/en/latest/news/2019/03/20190719_european-galileo-satellite-navigation-systems-resumes-initial-services)).

**Ce poate merge prost.** Alarme la echipamentele care depind de oră; pierderea serviciului zile întregi.

**Ce vede operatorul în TrueSignal**
- Dacă sistemul nu mai transmite date verificabile: **gri**, ca la situația 11.
- **O eroare autentică (cazul GPS 2016) nu o vedem azi.** Datele erau autentice, deci autentificarea nu ajută. Comparația orei GPS cu ora Galileo e o idee pentru pilot [inferență].

**Ce face în primele 15 minute.** Urmați planul sursei care s-a schimbat. Nu presupuneți automat un atac.

**Pentru apărare** [exemplu ilustrativ]. Distincția „defect” sau „atac” contează pentru escaladare. TrueSignal pune
dovada lângă fiecare stare, ca decizia să nu se ia pe o presupunere.

**Pentru specialiști.** OSNMA autentifică datele Galileo, nu corectitudinea lor. EGNOS urmărește erorile de distanță, nu
parametrii UTC (`docs/research/incidents.md` 3.1, 7.1).

---

## 14. Furtuna solară

**Pe scurt.** Soarele aruncă uneori particule care tulbură stratul de sus al atmosferei. Semnalele sateliților trec mai
greu, ca lumina prin ceață. Nu e un atac, dar efectul poate semăna.

**Cum arată în realitate**
- **10–12 mai 2024:** o furtună puternică a oprit ghidajul vertical al sistemului american echivalent cu EGNOS, peste
  15 ore la Albuquerque ([FAA, DR 158](https://www.nstb.tc.faa.gov/Discrepancy%20Reports%20PDF/DR%20158%20Iono%20Activity%20May%2010%20-%2012%202024.pdf)).

**Ce poate merge prost.** Precizie mai slabă, servicii de precizie indisponibile ore întregi. Riscul invers: o furtună
folosită drept scuză pentru o interferență reală.

**Ce vede operatorul în TrueSignal**
- La avioane (situația 10): motivul spune „cauză posibil naturală” când indicele de furtună (Kp) e 5 sau mai mare. **Starea nu scade**: o furtună nu ascunde o problemă.
- La EGNOS: sistemul își poate declara singur indisponibilitatea (roșu sau gri).

**Ce face în primele 15 minute.** Tratați starea la fel. Notați furtuna ca explicație posibilă, nu sigură. La latitudinea
Constanței, o furtună mică rar degradează navigația; contează furtunile mari.

**Pentru specialiști.** Kp planetar NOAA SWPC, interval de 3 ore; G1 = Kp 5. Kp e global și nu spune nimic despre ionosfera
locală (`adsb/README.md`).

---

## Glosar

| Termen | În cuvinte simple |
| --- | --- |
| **GNSS** | Numele comun pentru sistemele de sateliți care vă spun unde sunteți și cât e ceasul (GPS, Galileo și altele). |
| **Galileo** | Sistemul european de sateliți pentru poziție și oră, echivalentul european al GPS-ului. |
| **OSNMA** | Un sigiliu digital pe care Galileo îl pune pe mesajele lui, ca receptorul să știe că mesajul vine chiar de la Galileo. |
| **EGNOS** | Un serviciu european care urmărește sateliții GPS și anunță când unul nu e de încredere. |
| **Copernicus** | Programul european de observare a Pământului, cu sateliți care fotografiază și măsoară planeta. |
| **Sentinel** | Sateliții programului Copernicus: unii fac fotografii (Sentinel-2), alții văd prin nori cu radar (Sentinel-1). |
| **CAMS** | Serviciul Copernicus care spune, printre altele, câtă lumină de la soare ajunge într-un loc la o anumită oră. |
| **Kineis** | O rețea de sateliți mici prin care o cutie din teren trimite mesaje scurte, fără rețea de telefonie. |
| **AIS** | Sistemul prin care navele își anunță public numele, poziția și drumul. |
| **ADS-B** | Sistemul prin care avioanele își anunță poziția și cât de sigure sunt de ea. |
| **HMAC** | O semnătură secretă pe un mesaj: doar cine știe cheia o poate face, iar orice schimbare o strică. |
| **„necunoscut” (unknown)** | Starea gri: nu am putut verifica, deci nu spunem că e bine. |
| **NIS2** | Legea europeană (în România, OUG 155/2024) care obligă operatorii importanți să se protejeze și să raporteze incidentele cibernetice. |
| **CER** | Legea europeană (în România, Legea 294/2024) care obligă operatorii de infrastructură critică să reziste și să se refacă după incidente. |
