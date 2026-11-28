# TrueSignal: Business Design Playbook, completat

Sâmbătă, 28 noiembrie 2026. Aplicăm „Business Design Playbook”-ul Verhaert pentru hackathoanele CASSINI (37 de pagini, 6 pași) pe
TrueSignal. Fiecare tabel din playbook are aici varianta lui completată.

**Cum citești cifrele**
- O cifră cu link vine din sursă. Majoritatea sunt deja în [`strategy.md`](strategy.md) și [`research/market.md`](research/market.md).
- **[ipoteză]**: presupunerea sau calculul nostru, cu raționamentul lui. Nu e fapt.
- **[ipoteză de lucru]**: un parametru intern (de exemplu costul unui om) pus doar ca să meargă calculul. Echipa îl înlocuiește cu cifra ei.
- **[scor al echipei]**: o notă dată de noi, fără interviuri. Se revizuiește după [`validation-kit.md`](validation-kit.md).

Versiunea în engleză, condensată: [`business-design.en.md`](business-design.en.md). Propunerea de pitch: [`pitch-proposal.md`](pitch-proposal.md).

## 0. Pe scurt

| Pas din playbook | Rezultatul pentru TrueSignal |
| --- | --- |
| 1. Echipa | 2 oameni față de 3–5 recomandați. Rolurile CEO, CTO, CMO, CDO și CBO sunt acoperite prin cumul; CBO e golul real. |
| 2. Clientul | **Două use case-uri (28.11, după a doua discuție cu mentorul; detaliul în [`use-cases.md`](use-cases.md)):** (1) **energia**: parcul eolian sau fotovoltaic cu monitorizarea de la distanță bruiată sau falsificată; (2) **furtul de marfă pe mare, de la navă la navă (STS)** (varianta finală, 28.11, seara: un vrachier cu grâu din Constanța, AIS oprit apoi fals, bruiaj GNSS la bord, transbordare cu o navă-macara; calibrat pe cazurile de „grain laundering” din Marea Neagră, 2022–2024). **Portul** e locul de unde pleacă marfa (terminalele ca locuri fixe). Apărarea vine după un studiu de caz civil. Telecom/timing rămâne în afara primilor 3 ani. |
| 3. Problema | Scorul cel mai mare îl au două probleme legate: „nu știu dacă locul meu e bruiat acum” și „trebuie să dovedesc la NIS2 ce am verificat și când”. **Focusul, la sfatul unui mentor: un singur vector de atac, bruiajul GNSS.** Falsificarea timpului apare ca a doua amenințare, văzută de aceeași piesă (OSNMA); retransmiterea (replay) vine după. |
| 4. Produsul | **Repoziționat (28.11, seara):** produsul e o **rețea de senzori GNSS la locurile clienților**: un receptor cu autentificare Galileo OSNMA și monitorizare de interferență, plus cutia de teren Kineis unde nu e rețea sau ca a doua cale. Peste ele, stratul nostru de analiză. Clientul află în sub un minut [țintă] că GNSS-ul de la el e bruiat sau falsificat, ce sisteme îi sunt afectate și ce face, cu raportul NIS2 și dovezile atașate. **Datele publice** (ADS-B, OSNMA prin galmon, Copernicus, GFW) sunt nivelul gratuit, contextul regional și dovada de concept de azi. Senzorii **nu există încă**. |
| 5. Business | **Un produs, două linii de venit:** abonament lunar pe loc (energie) și plată pe voiaj (marfă, plătită de proprietarul sau comerciantul mărfii); plus nivel gratuit pe date publice și integrare. Scor 37/70 la cele 7 întrebări (costurile de schimbare și protecția cresc prin senzori și efectul de rețea; încasarea și costurile scad). Prognoza pe 3 ani ajunge la 14 locuri, 60 de voiaje și circa 180.000 € pe an în 2029; pragul de rentabilitate e la circa 19–20 de locuri plătite [ipoteză]. |
| 6. Pitch | **Pitch-ul de folosit: [`pitch.md`](pitch.md)** (3 minute, 6 slide-uri, al lui `reidu`): cârligul e cazul BSI din 2022; parcul eolian, apoi grâul furat pe mare de la navă la navă; demo-ul e pagina `/story`, pe date simulate (`?case=wind` și `?case=cargo`, câte 4 pași). [`pitch-proposal.md`](pitch-proposal.md) e varianta lungă, păstrată pentru Q&A. |
| Propuneri | **De aprobat de echipă** (review-ul din 28.11, seara): reîncadrarea use case-ului 2, canalul de asigurare, planul de scalare cu cererea de finanțare, validarea până duminică: [secțiunea PROPUNERI](#propuneri-de-aprobat-de-echipă-review-ul-din-2811-seara). |
| Goluri | Echipa e mică. Nu am vorbit încă cu niciun client. Senzorul nu e construit. Prețul e o valoare de calcul, nu un preț validat. Licențele: GFW și galmon cer acord sau înlocuire ([`licensing.md`](licensing.md)). |

---

## Pasul 1: Idee și echipă

### 1.1 Rolurile (playbook, p. 4)

| Rol din playbook | Ce acoperă | Cine, azi | Acoperire |
| --- | --- | --- | --- |
| CEO: leadership, management, business development | pitch-ul, relația cu mentorii și clienții, decizii | `reidu` | parțial |
| CTO: dezvoltarea tehnică a produsului și serviciului (EO) | Galileo, Copernicus, CAMS, EGNOS, corelarea, securitatea | `coleg` | da |
| CTO hardware (în afara playbook-ului, dar nevoie reală) | firmware, satelit IoT Kineis, cutia de teren | `reidu` | da |
| CMO: marketing, prețuri, vânzări | segmentarea, prețul, pagina TAIKAI | `reidu` (cumul) | slab |
| CDO: UI, UX, creativ | dashboard-ul, pagina Watch, fișa verdictului | `coleg` (cumul) | da, pentru demo |
| CBO: modelul de business, value engineering | modelul de venit, prognoza, achizițiile publice | nimeni dedicat | **gol** |

**Golul onest.** Playbook-ul cere „o echipă de 3–5 membri” (p. 5). Noi suntem 2. Comunicatul preluat de presă vorbește de echipe de
3–8, iar regulamentul EUSPA admite persoane sau echipe, fără minim. Calitatea echipei e o treime
din notă. Cum o spunem: „Doi oameni au construit și rulează cinci verificări, corelarea și raportul NIS2. Următorul om pe care îl
căutăm e un CBO care cunoaște achizițiile din porturi și energie.”

### 1.2 Mentorii (playbook, p. 6)

| Rol de mentor | Ce îi cerem | Cine |
| --- | --- | --- |
| Chief mentor (business în piața EO, echipă) | segmentul ales, mărimea echipei | *de completat azi* |
| Product mentor | lista MVP, ce intră în pilot | *de completat* |
| Design mentor (UX) | dacă dispecerul înțelege verdictul în 10 s | *de completat* |
| Marketing mentor | prețul pe loc, cine semnează | *de completat* |
| IP lawyer | licențele datelor (GFW e CC BY-NC 4.0, deci necomercial), ce putem proteja | *de completat* |
| Investor | prognoza, pragul de rentabilitate | *de completat* |
| EO expert (Copernicus) | proveniența imaginilor, Traceability | *de completat* |

Mentorilor le cerem doar păreri tehnice, nu parteneriate.

### 1.3 Obiectivele echipei (playbook, p. 7)

1. Duminică, 29 noiembrie, 15:00: predare completă pe TAIKAI, cu demo-ul care rulează cap-coadă.
2. Azi: cel puțin 5 conversații de validare cu mentori și oameni din industrie ([`validation-kit.md`](validation-kit.md)).
3. Decembrie 2026: 10 interviuri cu operatori din port și energie, cu cel puțin 2 propuneri de pilot.
4. Ianuarie 2027: aplicarea la seria de primăvară a CASSINI Business Accelerator, care cere tracțiune ([CASSINI Accelerator](https://www.cassini.eu/accelerator/)).
5. Primul semestru din 2027: un pilot pe un terminal și unul pe un parc eolian, cu receptor GNSS cu OSNMA pe loc.
6. 2027: al treilea membru, cu profil de business (CBO).
7. Visul: stratul european de încredere pentru datele din spațiu pe care se bazează infrastructura critică de pe coastă.

---

## Pasul 2: Clientul

### 2.1 Fișe de client tip (playbook, p. 10)

Personaje ipotetice, construite din research. **Nu sunt persoane reale și nu au fost intervievate.** Vârsta și genul din șablon le lăsăm
deoparte: nu schimbă decizia de cumpărare.

#### Fișa A: șeful de securitate sau OT al unui operator de terminal din Constanța (cumpărătorul principal)

| Câmp | Conținut |
| --- | --- |
| Rol | Head of Security / CISO cu responsabilitate OT la un terminal de containere, petrol, vrac sau cereale |
| Caracteristici | Firma e întreprindere mare din transport, deci entitate esențială NIS2 ([OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 5). Operatorii mari au venituri de 200–560 mil. lei ([USM](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/)). Raportează conducerii și, la unii, grupului internațional. |
| Obiective | Trecerea auditului NIS2; raportarea la timp (24 h, 72 h, o lună); niciun incident care oprește operarea |
| Nevoi | Un jurnal cu ce s-a verificat, când și cu ce rezultat (art. 11 alin. 4: „jurnalizarea și asigurarea trasabilității”); o alertă clară, cu pași de urmat; puține alarme false |
| Frustrări | Uneltele IT și OT presupun că poziția și timpul GNSS sunt corecte. Receptorul spune „totul e în regulă” (Novorossiysk 2017). Pe AIS, navele apar pe uscat sau în cerc ([Spire](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/)). Rapoartele de incident se scriu de mână [ipoteză]. |
| Cine îl influențează | DNSC și auditorul; directorul de operațiuni al terminalului; securitatea grupului; asigurătorul [ipoteză] |
| Alte aplicații folosite | SIEM, monitorizare OT (de tipul Nozomi), datele VTS, sistemul de operare al terminalului [ipoteză] |
| Ce ar cere [ipoteză] | export spre SIEM; ciorna raportului NIS2 în română; un singur ecran pentru dispecer |

#### Fișa B: managerul de operațiuni al unui parc eolian din Dobrogea sau al unei instalații offshore

| Câmp | Conținut |
| --- | --- |
| Rol | Operations / Asset Manager la un parc eolian sau fotovoltaic din Dobrogea, sau la o instalație offshore (de tipul Neptun Deep, Midia) |
| Caracteristici | Locuri izolate, uneori fără GSM. Parcul de referință: Fântânele-Cogealac, 600 MW, 240 de turbine ([Wikipedia](https://en.wikipedia.org/wiki/F%C3%A2nt%C3%A2nele-Cogealac_Wind_Farm)). Neptun Deep e la 160 km în larg ([OMV](https://www.omv.com/en/media/press-releases/2025/250325-omv-petrom-and-romgaz-spud-the-first-gas-production-well-of-neptun-deep-project)). |
| Obiective | Disponibilitatea locului; monitorizarea de la distanță care nu cade; reacție rapidă la defecte |
| Nevoi | Să știe dacă datele de pe teren sunt autentice și plauzibile; telemetrie pe altă cale când rețeaua principală cade |
| Frustrări | Viasat KA-SAT, 2022: 5.800 de turbine Enercon fără monitorizare de la distanță ([Viasat](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/)). Polonia, decembrie 2025: peste 30 de parcuri eoliene și solare atacate ([CERT Polska](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/)). |
| Cine îl influențează | operatorul de transport (Transelectrica); grupul proprietar; contractorul de mentenanță sau producătorul turbinelor [ipoteză] |
| Alte aplicații folosite | SCADA, portalurile producătorului de turbine [ipoteză] |
| Ce ar cere [ipoteză] | integrare cu SCADA; alertă pe telefon; cutie de teren care se montează fără lucrări |

#### Fișa C: ofițerul de operațiuni maritime al Poliției de Frontieră sau al unei structuri de apărare (al doilea client, uz dublu)

| Câmp | Conținut |
| --- | --- |
| Rol | ofițer de operațiuni sau de logistică într-o structură care protejează coasta sau susține mobilitatea aliată prin port |
| Caracteristici | Statul cumpără deja poziție autentificată: Poliția de Frontieră a testat în Marea Neagră, cu Frontex și EUSPA, receptoare OSNMA și le cere acum în nave noi ([EUSPA, 28 mai 2026](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning)). |
| Obiective | o imagine maritimă de încredere; continuitatea operațiunilor când GNSS e bruiat |
| Nevoi | verificarea încrucișată a poziției, cum recomandă IMCA ([IN 1730](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)); date care nu pleacă din rețeaua lor |
| Frustrări | interferența apare „aproape săptămânal” (gen. Gheorghiță Vlad, [Newsweek România](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania)) |
| Cine îl influențează | MAI sau MApN, achizițiile publice, Frontex, EUSPA |
| Alte aplicații folosite | receptoare OSNMA, VTS, radar |
| Ce ar cere [ipoteză] | instalare locală, fără cloud; export în format deschis (de exemplu CAP 1.2); integrare cu receptoarele lor; mai târziu PRS |

**Cine ce face la client** (din [strategy.md](strategy.md), secțiunea 2): cumpărătorul e responsabilul NIS2 sau CISO, utilizatorul e
dispecerul, susținătorul e directorul de operațiuni al locului izolat.

### 2.2 Alegerea segmentului (playbook, p. 11)

Note de la 1 (slab) la 5 (bun) [scor al echipei]. Numărul de locuri e intervalul din [strategy.md](strategy.md), secțiunea 6, el
însuși ipoteză.

| Criteriu | S1: energie (parcuri eoliene și fotovoltaice, stații; offshore mai târziu) | S2: furtul de marfă pe mare, de la navă la navă (plătește proprietarul sau comerciantul mărfii; asigurătorul de marfă e canalul; navlositorul influențează; autoritățile ca utilizatori) | S3: terminale portuare (Constanța, Dunărea): locul unde se întâlnesc | S4: apărare și uz dublu |
| --- | --- | --- | --- | --- |
| **Valoarea pieței: mărime** | 40–80 de locuri în Dobrogea (parcuri 30–60, stații 10–20) [ipoteză, din strategie] | tiparul e documentat: în Marea Neagră, 2022–2024, cereale mutate cu AIS oprit și transbordate pe mare de la navă la navă ([Windward, prin gCaptain](https://gcaptain.com/windward-flags-dark-activity-and-ship-to-ship-transfers-to-launder-ukrainian-grain), [Lloyd's List](https://www.lloydslist.com/LL1141291/Russia-accused-of-shipping-stolen-Ukrainian-grain-via-Crimea)); prin Constanța au trecut 18,5 Mt de cereale în ian.–oct. 2026 ([Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)). Valoarea furturilor și numărul de voiaje expuse: **necunoscute** | 20–45 de locuri [ipoteză, din strategie] | necunoscut; puține locuri, cu buget |
| Creștere | regenerabile noi în Constanța și Tulcea | exportul de cereale prin Constanța crește (+17,1% în 2026 până în octombrie, aceeași sursă); acuzațiile din 2022–2024 vin mai ales de la Ucraina, fără o hotărâre finală găsită | trafic în creștere în 2026 | cerere nouă după 2022 |
| Notă valoare | 4 | 3 | 3 | 3 |
| **Accesul la piață** | NIS2 (anexa I, 1(a)), CER; contractori de mentenanță ca și canal [ipoteză]; precedent oficial (BSI 2022) | concurența urmărește navele din afară: Windward, Kpler și Spire analizează AIS-ul și navele fără AIS; diferența noastră e poziția autentificată (OSNMA) și dovada semnată de la bord, nu încă o hartă de nave; asigurătorul de marfă e canalul: recomandă sau dă o reducere (modelul NorthStandard) [ipoteză]; navlositorul influențează; autoritățile (Poliția de Frontieră, căpitănia) ca utilizatori | NIS2 (anexa I, 2(c)); un singur port | achiziții publice lungi; Techcelerator, apoi DIANA |
| Notă acces | 4 | 3 | 4 | 2 |
| **Expertiza noastră** | **demo-ul există** (exercițiul Dobrogea); cutia Kineis | **demo-ul STS e construit** (`/story?case=cargo`, loc `cargo-1`, date simulate); cutia semnată rulează pe kitul Kineis real; Sentinel-1 prin GFW (`maritime/`) | demo pe terminalul Constanța (bruiaj) | aceeași platformă; fără contacte de vânzare |
| Notă expertiză | 4 | 4 | 3 | 2 |
| **Total (din 15)** | **12** | **10** | **10** | **7** |

**Decizia (28.11, după a doua discuție cu mentorul).** Pitch-ul e construit pe **două use case-uri**: **S1, energia**, primul pe linia de
venit, fiindcă demo-ul rulează, obligația NIS2 există și precedentul e oficial; **S2, furtul de marfă pe mare, de la navă la navă** (varianta finală,
28.11, seara; [`use-cases.md`](use-cases.md), §3), a doua linie de venit, cu același produs montat pe capacele magaziilor; plătește
proprietarul sau comerciantul mărfii, asigurătorul de marfă e canalul, navlositorul influențează decizia, iar autoritățile sunt utilizatori. **S3, terminalele**: portul e locul de unde pleacă
marfa, iar terminalul e un loc fix, cu abonament. **S4** după un studiu de caz civil. Telecom/timing iese din tabel: acolo sunt deja furnizori de timp specializați.
Versiunea anterioară (terminalele întâi) rămâne o alternativă dacă interviurile arată un acces mai bun în port.

**Fișa D [ipoteză, exemplu]: comerciantul de cereale sau armatorul.** Ana, responsabilă de logistică la un comerciant care exportă grâu
din Constanța pe un vrachier navlosit (handysize, ~30.000 t). Obiective: marfa ajunge întreagă; dacă lipsește, să știe unde, când și cine.
Frustrări: AIS-ul poate fi oprit (documentat în cazurile 2022–2024) sau falsificat (documentat la petrol, în afara Mării Negre; la noi e
o ipoteză); tracker-ul obișnuit doar „pierde semnalul”; fără TrueSignal, o lipsă de ~3.000 t (~10% din încărcătură) [ipoteză] apare abia
la descărcare; nu trece drept eroare de măsură (draft survey-ul explică doar câteva procente), dar fără dovadă disputa durează luni și
nimeni nu poate arăta unde a dispărut marfa; riscul de a fi asociată cu marfă furată sau sub sancțiuni. Influențatori: navlositorul,
clubul P&I al armatorului, autoritățile (Poliția de Frontieră, căpitănia). Plătește: proprietarul sau comerciantul mărfii [ipoteză]; asigurătorul
de marfă e canalul. Prețul: pe voiaj (5.4).

### 2.3 Temele pentru segmentul ales (playbook, p. 12)

1. Lista operatorilor din port de la APM Constanța (nu o avem).
2. Cine semnează un abonament de securitate la un terminal: CISO, directorul de operațiuni sau grupul?
3. Cum își fac azi jurnalul NIS2 și rapoartele de incident.
4. Ce date GNSS folosesc efectiv: macarale, AIS, timp pentru rețea.
5. Ce buget de securitate OT există și pe ce perioadă se planifică.
6. Primele 5 interviuri, cu [`validation-kit.md`](validation-kit.md).

---

## Pasul 3: Problema

### 3.1 Scorul problemelor (playbook, p. 15)

Scala 1–5 [scor al echipei]. **Important**: eșecul are consecințe grave? **Tangible**: se vede durerea? **Unsatisfied**: problema e
nerezolvată? **Lucrative**: sunt mulți și ar plăti?

| # | Problema clientului | Important | Tangible | Unsatisfied | Lucrative | Total | De ce |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Trebuie să dovedesc la NIS2 și CER ce am verificat, când, și să raportez în 24 h / 72 h | 4 | 5 | 3 | 5 | **17** | termen și amendă în lege (până la 10 mil. € sau 2%, [OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 60); există consultanță, dar nu pentru datele din spațiu |
| 2 | Nu știu dacă locul meu e bruiat acum, cât de grav și ce fac | 5 | 3 | 4 | 4 | **16** | bruiajul GPS a atins 124.235 de nave în T3 2026, iar Marea Neagră a avut 30% din bruiajul observat de Windward ([Windward](https://windward.ai/blog/gps-jamming-in-contested-waters-demands-an-all-source-operational-picture/)); „activ și constant” în apele românești (gen. Petrescu, 2023, [RFE/RL](https://www.rferl.org/a/russia-gps-jamming-black-sea-romania-bulgaria-ukraine/32655397.html)); receptorul nu anunță pe nimeni |
| 3 | Mai multe surse se degradează împreună și nimeni nu le pune cap la cap | 4 | 2 | 5 | 3 | **14** | IMCA cere verificare încrucișată; fiecare echipă (IT, OT, navigație) își vede doar sistemul ei |
| 4 | Telemetria locului izolat tace sau e falsificată | 4 | 4 | 3 | 3 | **14** | Viasat 2022, Polonia 2025 |
| 5 | Senzorul de pe teren e acoperit sau mutat, deși mesajul e autentic | 3 | 3 | 4 | 2 | **12** | „senzorul a trimis, deci e adevărat” |
| 6 | Nave fără AIS lângă port | 3 | 3 | 2 | 3 | **11** | Windward, Spire și GFW o fac deja |
| 7 | O imagine din satelit e modificată pe drum | 2 | 2 | 4 | 2 | **10** | n-am găsit niciun caz documentat cu Copernicus ([incidents.md](research/incidents.md), „Ce nu putem spune”) |
| 8 | Marfa în vrac e furată pe mare, de la navă la navă, cu AIS oprit sau fals și bruiaj GNSS | 4 | 3 | 4 | 4 | **15** | tiparul documentat în Marea Neagră, 2022–2024 (Windward, Lloyd's List); lipsa pare o eroare de cântărire; urmărirea AIS din afară nu dă o dovadă de la bord (actualizat 28.11, seara) |

**Concluzia.** Problemele 1 și 2 sunt aceeași poveste văzută de doi oameni: dispecerul vrea să știe dacă poate avea încredere în
date, iar CISO vrea să dovedească asta la audit. Pitch-ul începe cu problema 2 (cârligul) și se închide cu problema 1 (cine
plătește). Imaginile Copernicus (problema 7) rămân o verificare din produs, nu un argument de vânzare.

**Focusul (28.11, la sfatul unui mentor).** Din problema 2 alegem **un singur vector de atac: bruiajul GNSS**. E cel mai frecvent și
cel mai bine documentat la Marea Neagră, iar martorii lui (avioanele, navele) există deja fără hardware al nostru. Falsificarea
timpului (spoofing) apare ca **a doua amenințare, văzută de aceeași piesă**: OSNMA arată că timpul nu mai e autentic (așa e
povestea parcului eolian: întâi bruiajul, apoi ceasul tras). Retransmiterea (meaconing, replay) vine după: OSNMA singur nu o prinde. Problemele 4, 5 și 7 rămân în produs, în plan secund: le
acoperă același motor, iar două dintre ele sunt scenarii Challenge #1 (monitorizarea Copernicus, exercițiul de criză).

### 3.2 Dovezi online (playbook, p. 14, „primul moment al adevărului”)

| Ce cere playbook-ul | Ce am găsit | Unde |
| --- | --- | --- |
| Problema există | Windward T3 2026; EASA pune FIR București printre primele 6 regiuni cu bruiaj și spoofing (25.11.2026); interferența „aproape săptămânal” (gen. Vlad); circa 15 nave lovite în largul României și Bulgariei în 6 săptămâni (noiembrie 2026) | [strategy.md](strategy.md), secțiunea 1; [incidents.md](research/incidents.md) |
| Cineva cumpără deja | Poliția de Frontieră cere OSNMA în nave noi | [EUSPA](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning) |
| **Asigurătorii plătesc deja** | NorthStandard dă membrilor, din 23.09.2026, 15% reducere la PntGuard, un produs de detecție a bruiajului și falsificării, în programul de prevenire a daunelor | [Maritime Executive](https://maritime-executive.com/corporate/northstandard-partners-with-pntguard-to-help-members-combat-gnss-jamming-and-spoofing) [citit; comunicat al companiei] |
| **Costul riscului în Marea Neagră** | din 16.09.2026, piața de la Londra listează toată Marea Neagră ca zonă de risc de război; primele adaugă „sute de mii de dolari” pe un voiaj de 7 zile; pe 23.10.2026, nava Khoryv s-a scufundat la circa 13 mile marine de Constanța (cauza: neconfirmată independent) | [gCaptain/Reuters](https://gcaptain.com/londons-marine-insurers-widen-black-sea-high-risk-zone-as-shipping-attacks-surge/), [Insurance Business](https://www.insurancebusinessmag.com/uk/news/marine/its-worse-than-the-second-world-war--but-not-everywhere-596604.aspx) [citite] |
| **Furtul de cereale pe mare (STS)** | 2022–2024: cereale mutate cu AIS oprit și transbordate pe mare, uneori cu nave-macara; Lloyd's List: cel puțin 10 vrachiere și nave de marfă, toate cu AIS oprit; acuzațiile vin mai ales de la Ucraina, fără o hotărâre finală găsită | [Windward, prin gCaptain](https://gcaptain.com/windward-flags-dark-activity-and-ship-to-ship-transfers-to-launder-ukrainian-grain), [Lloyd's List](https://www.lloydslist.com/LL1141291/Russia-accused-of-shipping-stolen-Ukrainian-grain-via-Crimea), [WSJ, prin Fox Business](https://foxbusiness.com/markets/ships-linked-russias-biggest-grain-exporter-moved-stolen-ukrainian-cargo), [AP/FRONTLINE, prin PBS](https://www.pbs.org/wgbh/frontline/article/russia-smuggling-ukraine-grain-putin-war) (din [`use-cases.md`](use-cases.md), §3.1) |
| **Expunere locală** | o dronă navală cu explozibil a fost distrusă lângă platforma Neptun Deep pe 20.08.2026; lucrările au continuat (același eveniment ca în [incidents.md](research/incidents.md), 6.1) | [AGERPRES](https://agerpres.ro/english/2026/08/20/marine-drone-destroyed-in-area-of-neptun-deep-platform---defmin-miruta--1586456) |
| Industria cere metoda | IMCA IN 1730: mai multe receptoare GNSS nu înseamnă redundanță; verificare cu surse independente | [IMCA](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/) |
| Concurența | receptoare, monitoare de interferență, analiză AIS, monitorizare OT. N-am găsit un produs care combină sursele într-un verdict pe loc („negăsit”, nu „inexistent”) | [market.md](research/market.md), secțiunea 4; [why-not-standard.md](research/why-not-standard.md) |
| Popularitatea cuvintelor cheie (Google Trends, Keyword Planner) | **nefăcut**. De rulat după hackathon | — |
| Patente, baze de startup-uri, Copernicus/Galileo Masters (**căutare web, 28.11 seara, ~10 min; nu o interogare direct în Google Patents sau Espacenet**) | **Masters:** n-am găsit un câștigător Copernicus sau Galileo Masters cu monitorizare de bruiaj sau OSNMA pe loc; cel mai apropiat, un premiu special DLR 2020 pentru o idee anti-dronă ([DLR](https://www.dlr.de/en/latest/news/2020/04/20201209_the-dlr-galileo-masters-has-a-winner)). **Patente:** niciun brevet găsit pe combinația „autentificare OSNMA + bruiaj + alertă pe loc”; cel mai aproape, Thales [US 9,423,501 B2](https://patentimages.storage.googleapis.com/cd/44/29/3835795674a500/US9423501.pdf): o stație de referință care verifică semnalul securizat și „existența surselor de bruiaj și falsificare” **[doar în căutare, necitit în întregime]**. **Concurenți noi, finanțați de ESA NAVISP:** Dimetor (receptoare GNSS pe turnuri de telefonie, detectează bruiajul și falsificarea) și onocoy (monitorizare colaborativă cu AI) ([ESA](https://www.esa.int/Applications/Satellite_navigation/No_signal_left_behind_new_ways_to_detect_jamming_and_spoofing) **[doar în căutare]**); GMV pentru Comisia Europeană (monitorizare avansată de interferență, [GMV](https://www.gmv.com/en/communication/news/gmv-support-european-commission-developing-advanced-gnss-interference-monitoring) **[doar în căutare]**). Concluzia: „negăsit”, nu „inexistent”; de repetat direct în Google Patents (termeni: „navigation message authentication”, „jamming”, „monitoring station”) | căutare web, 28.11 |

### 3.3 Concurența, pe scurt

Detaliile sunt la pasul 4.3. Ideea: receptoarele cu OSNMA verifică un semnal, monitoarele de interferență arată unde e bruiaj, analiza
AIS arată flota, monitorizarea OT presupune că semnalele din spațiu sunt corecte. **Noi verificăm locul.**

---

## Pasul 4: Produsul

### 4.00 Poziționarea: de ce nu ajung sursele publice

**Întrebarea:** ce l-ar opri pe un operator să deschidă singur cele 3–4 surse publice? **Răspunsul cinstit: nimic.** Agregarea surselor
publice nu e un produs pentru care plătește cineva. De aceea:

| Strat | Ce e | Pentru cine | Stare la 28.11 |
| --- | --- | --- | --- |
| **Produsul: senzorul pe loc** | receptor GNSS cu autentificare Galileo OSNMA și monitorizare de interferență (indicator de bruiaj, AGC, spectru); unde nu e rețea, sau ca a doua cale când rețeaua principală e atacată, cutia de teren cu Kineis (mesaje semnate prin satelit) | locurile plătitoare | **neconstruit**; cutia Kineis: cod și simulator |
| **Stratul de analiză** | corelarea datelor de pe teren cu datele publice și spațiale, verdictul pe loc, sistemele afectate, planul, cronologia semnată, raportul NIS2 | toți | motorul rulează azi pe date publice (`dashboard/verdict.py`, `report/nis2.py`) |
| **Nivelul gratuit** | contextul regional din date publice: ADS-B, OSNMA prin galmon, Copernicus, GFW | oricine; e canalul de achiziție | rulează azi; licențele GFW și galmon nu permit uz comercial fără acord ([`licensing.md`](licensing.md)) |

**Fraza:** „Azi, pe date publice, prototipul arată motorul: corelare, verdict, răspuns, raport. Produsul e rețeaua de senzori la clienți.”

**De ce plătește clientul (diferențierea):**
1. **Date pe care nu le are nimeni, cu efect de rețea.** Fiecare senzor nou îmbunătățește harta regională pentru toți clienții.
2. **Falsificarea se vede doar local, cu autentificare.** O hartă publică nu vede un falsificator care țintește un singur terminal;
   OSNMA la receptorul de pe loc arată că datele de navigație nu sunt autentice (nu prinde însă singur retransmiterea: [technical.md](research/technical.md)).
3. **Legătura cu sistemele clientului:** ce depinde de GNSS la el (AIS, macarale, ceasuri) și pe ce trece fiecare.
4. **O cronologie semnată**, ca dovadă pentru autoritate (DNSC) și asigurător.

**„Sub un minut” e o țintă, nu o măsurătoare.** Indicatorii de interferență ai receptorului reacționează repede [de măsurat în pilot];
OSNMA verifică un tag după cel puțin 30 s și are nevoie de 130–300 s la prima autentificare (`galileo/README.md`).

### 4.01 Al doilea segment: energia (timp și date)

„La port problema e poziția, la energie timpul și datele; același motor.” **Actualizat după a doua discuție cu mentorul: energia e primul use case** (demo-ul rulează, NIS2, precedentul BSI); detaliul în [`use-cases.md`](use-cases.md).

| Tema | Ce spun sursele | Ce face TrueSignal | Stare |
| --- | --- | --- | --- |
| **Timpul** | NIST: aplicațiile de sincrofazori cer „on the order of 1 µs and better” (IEEE C37.118-2011, TVE sub 1%); releele de protecție, „tens of microsecond to one millisecond”; înregistrarea secvenței de evenimente, de la 50 µs la ms. Releele „rely on GNSS synchronization”, iar „the increasing prevalence of jamming and the potential for spoofing” îi face pe experți să caute alternative. Testele DHS: „all receivers tested are vulnerable to jamming” ([NIST SP 1500-08, *Timing Challenges in the Smart Grid*, ianuarie 2017](https://doi.org/10.6028/NIST.SP.1500-08), PDF citit local). CISA cere organizațiilor să-și cunoască sursa de timp și recomandă „at least two or more traceable time sources” ([CISA, *Time Guidance for Network Operators, CIOs, and CISOs*](https://www.cisa.gov/sites/default/files/2023-02/time_guidance_network_operators_cios_cisos_508.pdf)). EASA spune că bruiajul și falsificarea afectează și sistemele de la sol care iau timpul din GNSS ([EASA SIB 2022-02R4](https://ad.easa.europa.eu/blob/EASA_SIB_2022_02R4.pdf/SIB_2022-02R4_1), citat în [technical.md](research/technical.md)) | bruiajul face ceasul să derive; timpul falsificat e acceptat în tăcere. Senzorul de pe loc compară timpul GNSS autentificat (OSNMA) cu ceasul local și semnalează interferența | neconstruit; ideea comparației 1PPS cu un ceas local vine din IMCA IN 1730 |
| **Datele falsificate** | Viasat 2022 și Polonia 2025 ([incidents.md](research/incidents.md)) | cutia de teren dă măsurători independente, semnate, pe o cale separată de SCADA; plauzibilitatea se verifică din spațiu: **CAMS** pentru radiația solară la fotovoltaic; **Sentinel-1 OCN** pentru vântul pe mare la eolianul offshore | Kineis și CAMS: construite (date simulate de senzor); OCN: neconstruit |
| **Sentinel-1 OCN (vântul pe mare)** | componenta OWI dă „an ocean surface wind vector (speed and direction)” dintr-o imagine SAR Level-1, pe o grilă „normally set to 1km”, cu mască de coastă și uscat ([ESA SentiWiki, S1 processing](https://sentiwiki.copernicus.eu/web/s1-processing), [S1 products](https://sentiwiki.copernicus.eu/web/s1-products)) | comparăm vântul raportat de turbinele offshore cu vântul văzut de Sentinel-1 | **neverificat:** precizia (m/s), înălțimea de referință (10 m), distanța măștii de coastă, revizita și disponibilitatea curentă în CDSE. Se aplică doar pe mare; parcurile din Dobrogea sunt pe uscat. N-am verificat dacă există un parc offshore în apele românești |
| **Offshore** | IMCA: mai multe sisteme de referință GNSS nu dau redundanță reală dacă semnalul e compromis; navele cu poziționare dinamică depind de GNSS ([IMCA IN 1730](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)) | senzorul pe platformă sau pe nava de mentenanță | neconstruit |

### 4.0 Bruiajul GNSS: ce vedem, ce nu vedem și ce urmează

| Întrebare | Răspunsul cinstit |
| --- | --- |
| Ce vedem | **efectele** bruiajului pe receptoare, din martori independenți: avioanele (ADS-B: NIC/NACp, date reale, live, pe o rază de până la 250 NM), navele (detectate de radarul Sentinel-1 fără AIS, prin GFW, cu 3–5 zile întârziere), Galileo OSNMA (la pilot, cu receptor pe loc; azi pe o înregistrare reală) și EGNOS (spune dacă sistemul e sănătos, deci dacă o cauză e locală; simulat până la EDAS). Plus Kp (NOAA), pentru o cauză naturală. |
| Cum confirmăm | corelarea: cel puțin 2 martori independenți degradați la același loc în 30 de minute dau un incident „probable GNSS interference”; 3 sau mai mulți dau încredere ridicată (`dashboard/verdict.py`). În exercițiu, toți 4 se degradează la terminal. |
| Ce benzi | doar **L1/E1**: avioanele folosesc în principal GPS L1, OSNMA e pe Galileo E1, EGNOS pe L1. L2, L5 și E5 nu le vedem. |
| Tipul (spot, sweep, barrage, pulsat) | **nu îl vedem**: nu ascultăm spectrul. |
| Locul sursei | **nu îl găsim**. |
| Bruiaj sau spoofing | un indiciu, din ADS-B: la bruiaj cad ambele valori de integritate; la spoofing integritatea pare bună pe o poziție greșită (Spire, [incidents.md](research/incidents.md), 2.2). Caracterizarea (zona, durata, intensitatea, indiciul) e adăugată acum de altă sesiune în `adsb/`; o spunem doar dacă rulează. |
| Ce urmează (roadmap) | (1) **un senzor la sol** pe loc: receptor cu monitorizare de interferență și OSNMA pe loc (care face deja falsificarea vizibilă) → tipul bruiajului și benzile; (2) **2–3 senzori** → localizarea sursei; (3) **detecția retransmiterii** (replay), pe care OSNMA singur nu o prinde, plus verificări de timp. |
| Limite | ADS-B nu vede la sol, iar deasupra mării, la est de Constanța, acoperirea adsb.lol e slabă; noaptea sunt puține avioane (`adsb/README.md`). Nu e „timp real”: minute. |

### 4.1 Propunerea de valoare: nevoi → promisiuni → funcții (playbook, p. 19)

Nevoile sunt ordonate după importanță [scor al echipei, de validat].

| Rang | Nevoia clientului (job to be done) | Valoarea critică | Promisiunea TrueSignal | Funcțiile care o livrează | Stare la 28.11 |
| --- | --- | --- | --- | --- | --- |
| 1 | „Vreau să știu dacă locul meu e bruiat acum și dacă pot avea încredere în datele lui.” | un singur răspuns, explicabil, în câteva minute | Un verdict pe loc: `ok`, `warning`, `alert` sau `unknown`, și un incident de bruiaj cu nivel de încredere. Lipsa datelor nu e niciodată `ok`. | martorii de la 4.0; verdictul ca stare cea mai gravă; limitele de vechime; corelarea | gata (`dashboard/verdict.py`); ADS-B real, OSNMA la loc doar în pilot |
| 2 | „Când ceva nu e în regulă, vreau să știu ce fac.” | pași clari în primele 15 minute | Un plan de răspuns lângă fiecare alertă | planul din `docs/response-plan.md`, afișat pe alertă | gata |
| 3 | „Trebuie să dovedesc la audit ce am verificat și să raportez la timp.” | dovezi, ore exacte | Fișa verdictului și ciorna raportului NIS2 (24 h, 72 h, o lună) | `/api/sheet`, `report/nis2.py`; câmpurile operatorului rămân marcate | gata, ca ciornă |
| 4 | „Nu vreau să depind de un singur semnal.” | surse independente | Un atacator trebuie să păcălească simultan Galileo, Copernicus și senzorul | OSNMA, proveniența Copernicus, Kineis semnat, CAMS; extra EGNOS, nave fără AIS, ADS-B | parțial: fără receptor în port; EGNOS simulat |
| 5 | „Locul meu nu are GSM.” | telemetrie care ajunge | Mesaj semnat prin satelit, protejat la repetare | payload Kineis de 23 de octeți, HMAC-SHA256, contor în EEPROM | cod și simulator; hardware-ul nu e testat prin satelit |
| 6 | „Nu vreau alarme false.” | încredere în alertă | Reguli explicabile, nu o cutie neagră; omul decide | motivul fiecărei stări, dovezile, „ce nu știm” pe fiecare sursă | gata |

### 4.2 Harta valoare–atribute (playbook, p. 18, sarcina 2)

| Valoare pentru client | Atribut sau funcție | Nivelul de performanță țintă | Verificarea de coerență |
| --- | --- | --- | --- |
| Încredere | verdict din surse independente, `unknown` ≠ `ok` | nicio sursă tăcută afișată ca verde | testele din `dashboard/test_verdict.py` |
| Viteză | timpul de la atac la alertă | OSNMA: cel puțin 30 s pe tag, 130–300 s la prima autentificare ([galileo/README.md](../galileo/README.md)) | **de măsurat** în exercițiu, pentru slide |
| Claritate | o fereastră de dispecer, stările se citesc și fără culoare | dispecerul înțelege în 10 s [ipoteză, de testat cu un mentor] | test de 5 secunde cu captura `html-drill-1440x900.png` |
| Dovadă | fișa verdictului, ciorna NIS2 | fiecare câmp are sursa: date, propunere sau operator | `report/test_nis2.py` |
| Funcționare fără rețea terestră | cutia de teren pe Kineis | un mesaj pe trecere de satelit | **netestat** prin satelit |
| Explicabilitate | motivul, dovezile, ce nu știm | fiecare alertă are un „de ce” | panoul de detalii |

### 4.3 USP-urile față de concurență (playbook, p. 18, sarcina 3)

Concurența e luată din [market.md](research/market.md), secțiunea 4. „Nu” înseamnă că n-am găsit funcția în materialele publice.

| Funcție | TrueSignal | Receptoare cu OSNMA (Septentrio, u-blox) | Monitorizare de interferență (GPSPatron, GMV, R&S; timp: Safran, VIAVI) | Analiză AIS și GNSS (Windward, Spire, HawkEye 360) | Monitorizare OT (Nozomi, Claroty, Dragos) |
| --- | --- | --- | --- | --- | --- |
| Verdict pe **loc**, din mai multe surse | **da** | nu (un semnal) | nu (doar GNSS) | nu (regional, flotă) | nu (IT/OT) |
| Autentificare Galileo OSNMA | da, prin receptorul locului (la pilot) | **da** | parțial (anti-spoofing propriu) | nu | nu |
| Proveniența imaginilor Copernicus | **da** | nu | nu | nu | nu |
| Telemetrie de teren semnată prin satelit | **da** | nu | nu | nu | nu |
| Plauzibilitatea senzorului față de CAMS | **da** | nu | nu | nu | nu |
| Plan de răspuns și ciornă NIS2 | **da** | nu | rapoarte | nu | da, pentru IT/OT |
| Lipsa datelor = `unknown` | **da** | — | — | — | — |
| Are nevoie de hardware propriu | cutie de teren + un receptor (cumpărat) | e hardware | da, senzori | nu | da, senzori |
| Preț public | nu încă | kit 1.195 € | la cerere | nepublic | Nozomi: 218.880 USD / an / 5.000 de active |

**Pe bruiaj, concret:** receptoarele și antenele anti-bruiaj protejează un singur aparat și nu anunță pe nimeni; senzorii de
interferență (GPSPatron, GMV, Rohde & Schwarz) văd emițătorul, dar cer hardware pe fiecare loc; analiza AIS și hărțile publice
(Windward, Spire, GPSJam, EASA) arată bruiajul regional. Noi dăm, din prima zi și fără hardware, un verdict de bruiaj **pe loc**,
confirmat din martori independenți, și îi integrăm pe ceilalți ca martori în pilot.

**După repoziționare (28.11, seara):** cel mai apropiat concurent devine furnizorul de senzori de interferență cu platformă cloud
(de exemplu GPSPatron, care vinde și ca serviciu, după [market.md](research/market.md), doar în căutare). Diferența noastră: în același
senzor, autentificarea Galileo **și** interferența; corelarea cu datele publice și spațiale; legătura cu sistemele clientului; răspunsul
și raportul NIS2; harta regională care se îmbunătățește cu fiecare loc. Datele publice singure nu sunt un USP: oricine le poate deschide.

**USP-urile pe care le susținem** (au valoare mare pentru client și sunt rare), cele patru de la 4.00, plus:
1. **Verdictul pe loc din surse independente**: senzorul nostru e primul martor, iar avioanele, navele și EGNOS confirmă. Exact ce cere IMCA.
2. **Dovada pentru NIS2 făcută din aceleași date.** Cumpărătorul primește o fișă cu ore și dovezi, nu o lumină colorată.
3. **„Necunoscut” nu e verde.** Pe 24 noiembrie 2026, OSNMA a fost oprit planificat. Un sistem care tratează lipsa dovezii ca
   „în regulă” ar fi arătat verde ([GSC NAGU](https://www.gsc-europa.eu/system-status/user-notifications-archived)).

**Ce nu e USP:** imaginile Copernicus singure, navele fără AIS (le fac deja alții), ADS-B (date publice).

**Argumentul de dovadă (USP pentru asigurător și armator).** Asociația ajustorilor de avarii (AAA) spune că o eșuare cauzată de
spoofing ar fi în mod normal acoperită de polița de corp, iar asigurătorul care vrea să aplice excluderea cyber trebuie să arate că
spoofing-ul a fost folosit „ca mijloc de a produce pagube”, ceea ce e „dificil” doar din faptul că a existat spoofing
([WPO, 08.08.2025](https://www.worldports.org/gps-spoofing-and-groundings-are-shipowners-still-covered-asks-the-aaa/) [citit; lucrarea
AAA necitită]). Nicio parte nu are azi date de încredere. **Jurnalul nostru semnat, pe o cale independentă, e exact dovada.** (Că AIS-ul
singur nu ajunge vine din Kpler și HFW, doar [căutare].)

**Concurenți și parteneri noi** ([research/buyers.md](research/buyers.md), 7):
- **PntGuard** (SGM Technology): poziție de rezervă pentru nave prin Iridium PNT și alertă la interferență, distribuit prin NorthStandard.
  **Precedent și concurent pe mare.** Nu face loc fix, timp pentru rețea sau jurnal semnat al mărfii [inferență din descriere].
- **GPSPatron**: senzori de interferență cu platformă cloud (vezi mai sus).
- **GMV Innovating Solutions România, RIPTIDE** (ESA NAVISP): demonstrator „Monitor & Protect” pentru Marea Neagră și Dunărea de Jos,
  TRL 6, prezentat pe 20.01.2026 ([ESA NAVISP](https://navisp.esa.int/news/article/final-presentation-riptide-phase-2) [citit]).
  **Partener posibil sau concurent local direct**: ei fac poziția pentru nave; noi locul fix, telemetria semnată și dovada. O discuție
  înainte de un pilot în port.

### 4.4 Lista MVP (playbook, p. 22)

**Critic** = valoare pe termen scurt pentru client. **Secundar** = bine de avut. **Obligatoriu tehnic** = fără el nu merge.

| # | Funcția | Importanța | În MVP-ul de pilot? | Stare la 28.11 |
| --- | --- | --- | --- | --- |
| 1 | Verdictul pe loc, cu `unknown` ≠ `ok` și limite de vechime | critic | **da** | gata |
| 2 | **Senzorul pe loc: receptor cu OSNMA și monitorizare de interferență** (indicator de bruiaj, AGC, spectru) | **critic: e produsul** | **da** | lipsește: azi OSNMA rulează pe galmon sau pe o înregistrare; modelul de receptor și ce expune sunt de ales și verificat pe fișa tehnică |
| 3 | Verificări de timp contra retransmiterii (OSNMA singur nu o prinde) | obligatoriu tehnic | **da** | neconstruit |
| 4 | Planul de răspuns pe alertă | critic | **da** | gata |
| 5 | Fișa verdictului și ciorna raportului NIS2/CER | critic | **da** | gata, ca ciornă |
| 6 | Corelarea între surse (incidente) | critic | **da** | gata |
| 7 | Cutia de teren Kineis, semnată și protejată la repetare | obligatoriu tehnic (doar S2) | **da**, la parcul eolian | cod și simulator; netestat prin satelit |
| 8 | Plauzibilitatea CAMS | secundar | da, la parcul eolian | gata pe date simulate de senzor |
| 9 | Proveniența Copernicus | secundar | da (e gata) | gata pe un produs real, dar nu de la Constanța |
| 10 | Conturi, acces pe roluri, găzduire la client | obligatoriu tehnic | **da** | lipsește: serverul ascultă doar pe 127.0.0.1 |
| 11 | EGNOS prin EDAS | secundar | nu, până la aprobarea EDAS | decodor gata, date simulate |
| 12 | Nave fără AIS (GFW) | secundar | nu în varianta comercială | gata; **licența GFW e CC BY-NC 4.0 (necomercial)**, deci la un client plătitor cere acordul GFW |
| 13 | Integritatea raportată de avioane (ADS-B) și Kp | **critic pentru bruiaj** | **da** | real (adsb.lol), live; în verdictul terminalului și în corelare; caracterizarea (zona, durata, intensitatea, bruiaj sau spoofing) se adaugă acum. ADS-B nu vede la sol |
| 13b | Senzor la sol: tipul bruiajului și benzile (receptor cu monitorizare de interferență sau SDR) | secundar în MVP, primul pas din roadmap | da, în pilot | neconstruit; modelul de receptor și ce expune (spectru, C/N0, AGC) sunt de verificat pe fișa tehnică |
| 13c | Localizarea sursei cu 2–3 senzori | secundar | nu | neconstruit |
| 14 | Export spre SIEM sau în format deschis (CAP 1.2) | secundar | nu | neconstruit |
| 15 | Poziția Doppler Kineis, independentă de GNSS | secundar | nu | neîntrebat încă pe Discord |
| 16 | Harta sistemelor clientului care depind de GNSS (ce afectează, pe ce trec) | critic | **da** | neconstruit; se face la instalare, cu clientul |
| 17 | Cronologia semnată a incidentului (dovadă pentru autoritate și asigurător) | critic | **da** | parțial: fișa verdictului și ciorna NIS2 există, nesemnate |
| 18 | Sentinel-1 OCN pentru vântul offshore | secundar | nu | neconstruit |

**MVP-ul de pilot = 1–7, 10, 13 și 13b.** Cel mai scurt drum spre valoare pentru bruiaj: ADS-B și corelarea (gata), plus un senzor
la sol pe loc (receptorul cu OSNMA de 1.195 € e un candidat, dacă expune indicatorii de interferență), conturi și găzduire.

### 4.5 Validarea (playbook, p. 21)

Test cards și scriptul de interviu: [`validation-kit.md`](validation-kit.md). Storyboard-ul are deja un echivalent rulabil: exercițiul
de criză (`drill/run_drill.sh`), în 8 pași.

---

## Pasul 5: Business

### 5.1 Modelul de venit („outsmart model”, playbook, p. 25)

Modelul e decis în [strategy.md](strategy.md), secțiunea 6. Inspirația din alte industrii:

| Element | Ce vindem | Model inspirat de | De ce se potrivește |
| --- | --- | --- | --- |
| **Nivel gratuit sau ieftin** | contextul regional pe date publice (ADS-B, OSNMA prin galmon, Copernicus) | „freemium” | aduce operatorii la noi; nu e sursă de venit. GFW și galmon nu pot intra comercial fără acord ([`licensing.md`](licensing.md)) |
| **Abonament lunar pe loc, cu senzor** (nucleul) | senzorul (receptor cu OSNMA și monitorizare de interferență, cutia Kineis unde trebuie), verdictul, sistemele afectate, planul, cronologia semnată, raportul NIS2 | monitorizarea OT vândută ca abonament pe active (Nozomi) | venit recurent; prețul crește cu numărul de locuri |
| **Senzorul** | hardware, vândut sau închiriat | „hardware la cost, serviciul aduce marja” | senzorul face posibil abonamentul și efectul de rețea; nu e sursa de profit |
| **Integrare** | legătura cu sistemele clientului (SIEM, SCADA, sistemul terminalului) | servicii de integrare | proiect plătit la început; crește costul de schimbare |
| **Marfă: pe voiaj** (a doua linie) | cutiile de pe capacele magaziilor (senzorul GNSS care vede bruiajul, OSNMA, Kineis, senzorul de trapă), alarma semnată la următoarea trecere a satelitului, corelarea „trapă deschisă + bruiaj + AIS fals”, ultima poziție autentificată, cronologia semnată, imaginea Sentinel-1 ca dovadă întârziată | serviciile de monitorizare a navelor vândute pe voiaj [ipoteză] | aceleași piese; plătește proprietarul sau comerciantul mărfii; asigurătorul de marfă e canalul; navlositorul influențează |
| Servicii | exerciții de criză, adaptarea planului de răspuns | firmele de consultanță în securitate | CER cere exerciții (Directiva 2022/2557, art. 13) |
| Un client nou = un profil de loc nou | aceleași verificări, alt loc și alte surse | platformele SaaS cu configurare pe client | costul marginal pe loc e mic după pilot [ipoteză] |

**Prețul.** Nu există reper public pentru monitorizarea GNSS pe loc. Folosim valorile de calcul din strategie, **nu prețuri**: 500,
1.000 și 2.000 € pe lună pe loc. Prognoza folosește 1.000 €.

### 5.2 Cele 7 întrebări (playbook, p. 26)

Scala 0–10 [scor al echipei].

| # | Întrebarea | Scor | Justificare | Cum creștem scorul |
| --- | --- | --- | --- | --- |
| 1 | Costurile de schimbare | 7 | Senzorul e montat pe loc, legat de sistemele clientului, planul e adaptat, iar cronologia semnată și istoricul pentru audit stau la noi. Dar încă nu avem niciun contract. | contracte anuale; istoricul de dovezi exportabil, dar util doar cu noi |
| 2 | Venit recurent | 8 | Abonamentul e lunar pe loc. Cutia și exercițiile sunt vânzări unice. | cutia închiriată, inclusă în abonament |
| 3 | Încasăm înainte să cheltuim | 2 | Cumpărăm senzorul și îl instalăm înainte de prima factură; pilotul e gratuit sau finanțat; achizițiile mari plătesc târziu. | plată anuală în avans; pilot plătit sau finanțat de un program |
| 4 | Structura de cost | 4 | Datele UE sunt gratuite și nu construim receptoare, dar fiecare loc cere acum hardware și instalare. Nu avem cifrele concurenților. | de măsurat după pilot |
| 5 | Alții fac munca | 6 | UE plătește Galileo OSNMA, Copernicus și CAMS; producătorii fac receptoarele; adsb.lol e o rețea publică. **Limita:** GFW și galmon nu pot intra comercial fără acord. | acorduri de date; receptoarele clientului devin surse |
| 6 | Scalabilitate | 5 | Software-ul e același, dar fiecare loc cere un senzor și o instalare. În schimb, fiecare senzor nou face harta mai bună pentru toți. | instalare fără vizită acolo unde clientul are deja receptor |
| 7 | Protecția față de concurență | 5 | Datele senzorilor sunt ale noastre și cresc cu fiecare loc (efect de rețea); legătura cu sistemele clientului și cronologia semnată se construiesc în timp. Componentele rămân publice, iar furnizorii de senzori sunt aproape. Rețeaua e încă zero. | studii de caz; format de dovezi acceptat de auditori; know-how de corelare |
| | **Total** | **37 / 70** | Față de varianta fără senzori (36/70): costurile de schimbare și protecția cresc; încasarea, costurile și scalabilitatea scad. Protecția vine doar după primele locuri. | |

### 5.3 Planul de go-to-market

| Când | Etapă | Ce facem | Metrica de trecere |
| --- | --- | --- | --- |
| 28–29.11.2026 | Hackathon | demo, pitch, primele conversații de validare | cel puțin 5 conversații notate ([`validation-kit.md`](validation-kit.md)) |
| Dec. 2026 | Descoperire | 10 interviuri cu CISO și operațiuni în port și energie; lista APM a operatorilor; acces la Techcelerator „Defender” dacă luăm premiul local ([cassini.eu](https://www.cassini.eu/hackathons/romania)) | 2 operatori care vor un pilot |
| Ian. 2027 | Finanțare | aplicarea la seria de primăvară a CASSINI Business Accelerator (voucher de 75.000 €, cere tracțiune) | aplicație depusă, cu interviurile și scrisorile de interes |
| T1–T2 2027 | Pilot | un parc eolian sau fotovoltaic (și, dacă se poate, un terminal), 3–6 luni; senzor și cutie Kineis pe loc; conturi și găzduire | alertele reale, ce s-a făcut după ele, dovezi pentru audit |
| T3–T4 2027 | Primii clienți | studiul de caz; abonament plătit la cel puțin un pilot | primul client plătitor |
| 2028 | Extindere | alte parcuri și stații din Dobrogea, terminale din Constanța; **pilotul de marfă** cu un comerciant de cereale sau un armator, cu un asigurător ca partener (10 voiaje); primii pași în Bulgaria | 6 locuri plătite [ipoteză] |
| 2028–2029 | Uz dublu | cu studiul de caz civil, următorul apel NATO DIANA („Operational Resilience in Contested Environments”, 100.000 € pe echipă; apelul 2027 s-a închis pe 3 iulie 2026) ([NATO DIANA](https://www.diana.nato.int/connect/nato-diana-unveils-six-new-challenges-to-tackle-evolving-defence-and-security-needs.html)) | aplicație depusă |

**Canalele, în ordine:** (1) vânzare directă la CISO și operațiuni; (2) **asigurătorii, ca și canal, nu ca prim cumpărător**: după un
pilot de marfă, propunem unui club P&I modelul NorthStandard–PntGuard (reducere pentru membri în programul de prevenire a daunelor);
niciun asigurător nu cere azi un astfel de produs; (3) auditori și integratori NIS2 [ipoteză]; (4) producătorii de receptoare și
trackere, ca parteneri [ipoteză]; (5) programele publice (Techcelerator, CASSINI, DIANA; ESA NAVISP, cu un partener român [inferență]).

**Clienții-pilot țintă** (din clasamentul din [research/buyers.md](research/buyers.md), 5–6; **ținte, nu clienți**; scorul e al echipei,
cu accesul pus dublu). **Lista spusă peste tot (pitch, TAIKAI): operatorii eolieni din Dobrogea (PPC, Hidroelectrica) și comercianții
de cereale care exportă prin Constanța.** OMV Petrom și Oil Terminal rămân ținte de rezervă, nu în pitch:

| # | Țintă | Scor /30 | Ce pilotăm | Primul pas concret |
| --- | --- | --- | --- | --- |
| 1 | **PPC**, Fântânele-Cogealac (600 MW) | 22 | use case 1: senzor și cutie Kineis la o stație; comparația SCADA–cutie | o pagină de propunere către PPC România, cu exercițiul din demo și cazurile 2022 și 2025; întâlnire cu responsabilul OT sau de active |
| 2 | **OMV Petrom**, Neptun Deep | 22 | cutie și senzor pe un loc izolat ales de ei; mai târziu navele de sprijin (IMCA IN 1730) | înscriere ca furnizor prin cererile de interes pentru Neptun Deep; cerem organizatorilor CASSINI o introducere |
| 3 | **Oil Terminal**, Constanța | 22 | loc fix în terminal: raportul NIS2 și jurnalul de predare a mărfii | scrisoare către directorat; întrebăm cum cumpără (achiziție sectorială) |
| 4 | **Comercianții de cereale care exportă prin Constanța** (de exemplu TTS și Cargill, prin Canopus Star; clienții Comvex) | 20 | use case 2: cutii semnate pe magaziile unui vrachier navlosit, 10 voiaje | întâlnire cu comerciantul (terminalul ca intrare); întrebăm cine poartă riscul lipsei la descărcare |
| 5 | **Hidroelectrica**, Crucea Nord (108 MW) | 20 | use case 1 la un operator de stat | întâlnire cu direcția de securitate; urmărim pe SEAP cum cumpără |

Partener, nu client: **NorthStandard** (după primul pilot de marfă). Rezervă: Constanța South Container Terminal (DP World), doar
dacă revine o variantă cu containere (nu în pitch). **Bugetele lor nu sunt publice**; nu le estimăm.

**Tracțiunea azi: zero clienți, zero interviuri.** Prima tracțiune posibilă e de azi: conversațiile notate în
[`validation-kit.md`](validation-kit.md).

### 5.4 Prognoza pe 3 ani [ipoteză]

**Ipotezele, cu raționamentul lor**

| # | Ipoteza | Valoarea | Sursa sau raționamentul |
| --- | --- | --- | --- |
| I1 | Prețul abonamentului pe loc | 1.000 € pe lună | valoarea de calcul din mijloc, din [strategy.md](strategy.md), secțiunea 6; sensibilitate la 500 și 2.000 € |
| I2 | Durata pilotului | 3–6 luni, gratuit sau finanțat | [strategy.md](strategy.md), secțiunea 6 |
| I3 | Conversia pilot → client plătitor | 50% | pilotul se face doar cu un operator care a confirmat problema în interviu. Neconfirmat |
| I4 | Conversia întâlnire → pilot | 20% | ciclu lung de achiziție la operatorii mari ([strategy.md](strategy.md), „Riscuri”). Neconfirmat |
| I5 | Locuri pe client | 1,5 în medie | un operator de terminal are de obicei un loc; un operator de energie poate avea mai multe parcuri. Neconfirmat |
| I6 | Senzorul (și cutia Kineis, unde trebuie) | vândut la cost; nu aduce marjă în prognoză | ca să nu umflăm venitul. Costul cunoscut: un kit de receptor cu OSNMA, cel puțin 1.195 € ([Septentrio](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna)); un receptor cu monitorizare de interferență și spectru poate costa mai mult [neverificat]; Kineis e plătit, fără preț public |
| I7 | Clienții care pleacă | 0 în primii 3 ani | contractele sunt anuale, iar baza e mică. Optimist |
| I8 | Exercițiile de criză | 0 € în prognoză | n-avem un preț. Sunt un plus posibil |
| I9 | Costul complet al unui om | 4.000 € pe lună [ipoteză de lucru] | **fără sursă**; parametru intern, de înlocuit de echipă |
| I10 | Găzduire, date, deplasări, juridic | 10.000 € (2027), 20.000 € (2028), 30.000 € (2029) [ipoteză de lucru] | include licențele de date (GFW comercial, conectivitatea Kineis), necunoscute azi |
| I11 | Hardware pentru piloți | circa 1.200 € pe pilot, **limită de jos** | receptorul de 1.195 €; antena, montajul, cutia Kineis și conectivitatea: necunoscute |
| I12 | Nivelul gratuit | 0 € venit; sursa întâlnirilor din pâlnie | „întâlnirile” din tabel includ operatorii veniți din nivelul gratuit. Neconfirmat |
| I13 | Integrarea | 0 € în prognoză | n-avem un preț. Un plus posibil |
| C1 | Prețul pe voiaj (marfă pe mare) | **1.000 €** pe voiaj [valoare de calcul, fără reper public]; sensibilitate 500 și 2.000 € | **ipoteză**; un voiaj duce ~30.000 t; de validat cu un comerciant, un asigurător de marfă și un navlositor. Valoarea lipsei de ~3.000 t (~0,6–0,7 mil. € la 200–230 €/t) e **de verificat**: nu o folosim în pitch |
| C2 | Volumul de marfă | 2028: un client pilot, 10 voiaje; 2029: 2 clienți, 60 de voiaje | fără sursă; începe după energie: piloții de energie au deja obligația NIS2 |
| C3 | Costul unei cutii mobile | 500 € [ipoteză de lucru, fără sursă]; circa 5 cutii pe navă (una pe magazie); 20 de cutii în 2028, 100 în 2029, refolosite între voiaje | prețurile trackerelor și ale conectivității Kinéis nu sunt publice |

**Pâlnia și locurile**

| An | Întâlniri | Piloți (I4) | Clienți noi (I3) | Clienți la final de an | Locuri la final de an (I5) | Locuri plătite în medie, pe an | Locuri în România, din 66–141 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2027 | 10 | 2 | 1 | 1 | 1 | 0,5 (din iulie) | 1–2% |
| 2028 | 30 | 6 | 3 | 4 | 6 | 3,5 | 4–9% |
| 2029 | 50 | 10 | 5 | 9 | 14 | 10 | 10–21% |

**Venituri și costuri (€)**

| | 2027 | 2028 | 2029 |
| --- | --- | --- | --- |
| Venit din abonamente (locuri în medie × 12.000 €) | 6.000 | 42.000 | 120.000 |
| Venit din marfă (voiaje × 1.000 €, C1–C2) | 0 | 10.000 | 60.000 |
| **Venit total** | **6.000** | **52.000** | **180.000** |
| Abonamente la 500 € / lună (sensibilitate, fără marfă) | 3.000 | 21.000 | 60.000 |
| Abonamente la 2.000 € / lună (sensibilitate, fără marfă) | 12.000 | 84.000 | 240.000 |
| Oameni (I9) | 2 → 96.000 | 3 → 144.000 | 4 → 192.000 |
| Hardware piloți (I11) | 2.400 | 7.200 | 12.000 |
| Găzduire, date, deplasări, juridic (I10) | 10.000 | 20.000 | 30.000 |
| Cutii mobile pentru marfă (C3) | 0 | 10.000 | 50.000 |
| **Costuri totale** | **108.400** | **181.200** | **284.000** |
| **Rezultat** | **−102.400** | **−129.200** | **−104.000** |
| Finanțări posibile, **necâștigate** | CASSINI Accelerator 75.000 € (cere tracțiune); premiul local 2.000 € | următorul apel DIANA, 100.000 € | apeluri EUSPA sau Horizon, în consorțiu |

**Indicatorii**
- **Pragul de rentabilitate:** la costurile din 2029 (circa 23.700 € pe lună, cu cutiile de marfă) și cu marfa la nivelul din 2029
  (circa 5.000 € pe lună), trebuie circa **19 locuri plătite la 1.000 €**; fără marfă și fără cutii, circa 20, sau circa 10 la 2.000 €.
  Linia de marfă ajută doar când venitul ei depășește costul cutiilor: cutiile unei nave (circa 5 × 500 €) se plătesc după circa 3 voiaje
  la 1.000 €, fără conectivitate. Asta e 14–30% din cele 66–141 de locuri estimate în România. Bulgaria nu e numărată.
- **Cifra pe care o validăm întâi:** prețul (I1). La 500 €, pragul urcă la circa 40 de locuri; modelul trebuie atunci regândit.
- **A doua cifră:** conversia întâlnire → pilot (I4). Interviurile din decembrie o măsoară direct.
- **Comparația cu strategia:** scenariul „Prudent” din strategie (30 de locuri, 180.000 € pe an la 500 € pe lună) e după 2029 în
  această prognoză. Prognoza e deci mai prudentă decât strategia.

Formula, ca echipa să schimbe cifrele: `venit = locuri_medii × preț × 12`; `prag = costuri_lunare / preț`.

---

## Pasul 6: Pitch

Pe scurt aici; totul e în [`pitch-proposal.md`](pitch-proposal.md).

| Instrument din playbook | Aplicarea |
| --- | --- |
| Cei 5 P | **Problem:** dispecerul nu știe dacă poziția, imaginea și senzorul sunt adevărate. **Promise:** un verdict pe loc și ce faci după. **Proof:** demo-ul live, sursele reale, conversațiile de azi. **Profit:** abonament pe loc, piață de început de circa 100 de locuri. **Passion:** doi oameni, cinci verificări construite într-un weekend. |
| 10/20/30 | 10 slide-uri; durata pitch-ului **nu e scrisă nicăieri**: nici în Participant Playbook-ul ediției a 12-a, nici în regulamentul EUSPA (verificat pe 28.11). Presupunem 5 minute plus întrebări; font de cel puțin 30. |
| Structura poveștii | spine, hook, buy-in, main bones, call to action: în [`pitch-proposal.md`](pitch-proposal.md), secțiunea 1 |
| CAST | audiența: evaluatorii și stilul lor de decizie |
| Repetițiile | planul din [`pitch-proposal.md`](pitch-proposal.md), secțiunea 7 |

### Criteriile oficiale de jurizare și răspunsul nostru

Din regulamentul EUSPA, § 4.5 (PDF-ul acoperă formal edițiile 7–10; de confirmat pentru ediția a 12-a). Trei criterii egale, 0–5 fiecare,
maximum 15. La egalitate decide relevanța, apoi inovația. Predarea și textele pentru TAIKAI: [`taikai-submission.md`](taikai-submission.md).

| Criteriu | Ce din acest document îi răspunde | Ce lipsește |
| --- | --- | --- |
| Relevanța **prototipului și a ideii de business** pentru temă și provocare | pasul 3 (problema, cu dovezi din Marea Neagră), pasul 4 (verificările, 4 din cele 5 scenarii Challenge #1), pasul 5 (modelul, piața, drumul spre piață) | scenariul „imagini Copernicus pentru pagube fizice” nu e construit; nu localizăm sursa bruiajului; legătura cu Ucraina (tema ediției) trebuie spusă explicit: Constanța e principalul port maritim pentru mărfurile ucrainene din 2022 ([trade.gov](https://www.trade.gov/country-commercial-guides/romania-port-infrastructure)) |
| Inovația și valoarea pentru utilizatori și clienți | pasul 4 (propunerea de valoare, USP-urile, MVP) | dovada valorii de la utilizatori: zero interviuri până acum ([`validation-kit.md`](validation-kit.md)); timpul măsurat de la atac la alertă |
| Calitatea echipei | pasul 1 (roluri, mentori, obiective) | 2 oameni (regulamentul nu cere un minim); numele, rolurile și bio-urile reale; coordonatorul numit pe TAIKAI |

---

## PROPUNERI, de aprobat de echipă (review-ul din 28.11, seara)

**Nimic din secțiunea asta nu e decis.** Sunt decizii de strategie; echipa (`reidu` și `coleg`) le aprobă sau le respinge. Până atunci,
restul documentului rămâne valabil.

### P1. Reîncadrarea use case-ului 2: „dovada voiajului curat” întâi, „furtul în curs” al doilea

- **Problema găsită.** Cazurile documentate din 2022–2024 sunt cereale (furate din Ucraina, după acuzații) mutate de transportatori
  complici, nu marfă furată de pe nava navlosită a unui comerciant plătitor. Pierderea Anei nu e documentată (vezi rândul S2 din 2.2:
  „necunoscute”).
- **Propunerea.** Valoarea principală: **dovada semnată că nava navlosită NU a făcut un transfer ascuns** de la navă la navă, pentru
  comerciant, asigurătorul de marfă sau banca care finanțează marfa. Riscul e deja numit în fișa D („asociată cu marfă furată sau sub
  sancțiuni”), iar ghidurile de sancțiuni cer verificarea istoricului AIS și a transferurilor STS (avizul global maritim OFAC, Departamentul
  de Stat și Garda de Coastă SUA, 14.05.2020, [PDF](https://ofac.treasury.gov/system/files/126/05142020_global_advisory_v1.pdf)
  **[de verificat: găsit prin căutare, necitit]**). „Furtul în curs” rămâne al doilea beneficiu.
- **Pe scenă (pentru `reidu`):** „the same tricks used to launder grain taken from Ukraine: AIS off, ship to ship at night”.
- **Q&A nou, „Cine montează cutia?”:** „The cargo owner, not the crew. The independent surveyor seals it on the hatch cover at loading,
  like a cargo seal. If it's removed or covered, it goes silent or reports light, and a silent box is itself an alarm.”
- **Scor.** Rândul STS e acum în [`research/use-case-options.md`](research/use-case-options.md), fișa (i): 21/30 ca furt, 23/30 reîncadrat.

### P2. Canalul de asigurare, corect

- **Problema găsită.** NorthStandard e un club P&I (acoperă răspunderea armatorului), iar PntGuard e poziție de rezervă contra bruiajului
  (siguranța navigației). Pierderea de marfă o plătește întâi asigurătorul de marfă, nu clubul P&I. Fraza „insurers already pay to reduce
  this risk” (`pitch.md`, slide-ul 5) întinde sursa.
- **Formularea propusă (slide-ul 5):** „Marine insurers already pay members to adopt jamming detection: NorthStandard, 15% off, since
  September 2026. After a pilot, we'll offer the same loss-prevention discount model to cargo underwriters and P&I clubs.”
- **În 5.3, canalul (2):** asigurătorii de marfă pentru linia de marfă; cluburile P&I pentru siguranța navei și dovada la daune
  (argumentul AAA). GCube pentru energie rămâne **[căutare]**.
- **Q&A nou:** „P&I covers the shipowner, cargo insurance covers the cargo owner; we talk to both.”

### P3. Planul de scalare pe faze și cererea de finanțare

Toate prețurile sunt **[ipoteză]**. Cifrele de cost și de rezultat sunt cele din 5.4.

| Fază | Când | Ce facem | Ce construim | Finanțare | Metrica de ieșire |
| --- | --- | --- | --- | --- | --- |
| **0. Interviuri și LOI** | dec. 2026 – feb. 2027 | 10 interviuri: PPC, Hidroelectrica și încă 2 operatori eolieni sau solari (OT); 2–3 comercianți de cereale prin Constanța (prin Comvex, Canopus Star); 2 asigurători de marfă sau responsabili de prevenire a daunelor P&I; 1 contractor de mentenanță pentru turbine | nimic nou; demo-ul de azi | premiul local; Techcelerator „Defender”; aplicația la CASSINI Business Accelerator la mijlocul lui ianuarie | **2 scrisori de intenție (LOI)** |
| **1. Doi piloți** | T2–T4 2027 | o stație eoliană (taxă de pilot 3–5k €, acoperă hardware-ul [ipoteză]) și un comerciant de cereale, 5–10 voiaje | integrarea receptorului (indicatorul de bruiaj și C/N0); mesajul v2 care semnează poziția; cronologia semnată pentru vânt; conturi și găzduire; detecția proprie Sentinel-1 pe CDSE (în locul GFW, licență necomercială) | voucherul Accelerator (75.000 €, dacă îl luăm); taxele de pilot | latența măsurată atac → alertă; rata de alarme false; un studiu de caz; o conversie plătită |
| **2. România și Bulgaria** | 2028 | 6–15 locuri, prin parteneri care ajung la multe locuri odată (contractori de mentenanță, auditori NIS2) și reducerea de la asigurător | trepte de preț: **500 €** doar software, pe receptorul OSNMA al clientului (crește și scorul la scalabilitate); **1.000 €** cu senzorul nostru; **2.000 €** cu cutia Kineis; marfa **1.000 € pe voiaj** | primele venituri; următorul apel NATO DIANA | locuri plătite; venit recurent |
| **3. Alte regiuni UE** | 2029 → | regiunile UE cu interferență documentată (citim EASA înainte să numim vreuna); parteneriate cu producătorii de receptoare | — | DIANA; apeluri EUSPA sau Horizon, în consorțiu | pragul de rentabilitate (~19–20 de locuri, 5.4) |

**Cererea (o frază pentru pitch):** „~340k € ca să ajungem la pragul de rentabilitate până în 2030: acceleratorul, DIANA și primele
venituri.” Raționamentul: pierderile cumulate din 5.4 sunt 102,4k + 129,2k + 104k = **335,6k €** [ipoteză]; finanțările din tabel sunt
**necâștigate**. Pe slide-ul financiar: costul lângă venit, nu doar venitul.

### P4. Validarea, până duminică la 13:30

| Ce | Cum | Cine | Până la |
| --- | --- | --- | --- |
| 3–5 conversații scurte (5–10 min) | cu mentori sau oameni din industrie de la hackathon; scriptul și cardurile din [`validation-kit.md`](validation-kit.md) (cardurile 1 și 3) | ambii | duminică 13:00 |
| Două întrebări în plus, la fiecare | (1) reacția la treptele de preț 500 / 1.000 / 2.000 € pe lună; (2) „Which use case would you buy, the wind farm or the grain ship?” | ambii | idem |
| Un citat de fiecare om | notat cuvânt cu cuvânt, fără nume dacă nu și-a dat acordul | cine a vorbit | idem |
| Rezultatul în pitch și TAIKAI | „This weekend we spoke with N people; X said …” pe slide-ul 6 din `pitch.md` (decizia lui `reidu`) și în locul marcat din rezumatul TAIKAI (`taikai-submission.md`, „Business model”) | `reidu` | duminică 13:30 |
| Căutarea de patente și Masters | **făcută ca o căutare web** (28.11 seara, 3.2); de repetat direct în Google Patents dacă rămâne timp | oricine | — |

Criteriul de reușită: cel puțin 3 conversații notate. Dacă nu ajungem la ele, nu inventăm un număr: spunem „we start interviews in
December”.

---

## Golurile, spuse onest

| Gol | Ce înseamnă | Ce facem |
| --- | --- | --- |
| Echipa are 2 oameni, playbook-ul cere 3–5 | CMO și CBO sunt acoperiți prin cumul sau deloc | o spunem în pitch; căutăm un CBO |
| Niciun interviu cu clienți | toate fișele, scorurile și prețurile sunt ipoteze | [`validation-kit.md`](validation-kit.md), azi |
| **Senzorul (produsul) nu e construit** | azi motorul rulează doar pe date publice; OSNMA pe galmon sau pe o înregistrare | „Produsul e rețeaua de senzori; azi arătăm motorul” — nu pretindem că avem senzori. Primul lucru din pilot |
| „Sub un minut” nemăsurat | e o țintă | o măsurăm în pilot |
| ADS-B nu vede la sol | avioanele zboară pe rute și la altitudine; noaptea sunt puține; deasupra mării, la est, acoperirea e slabă | spunem „bruiajul care ajunge în spațiul aerian din jurul portului”, nu „bruiajul din port” |
| Nu vedem tipul bruiajului, benzile în afară de L1/E1 și locul sursei | nu ascultăm spectrul | senzorul la sol din pilot, apoi 2–3 senzori pentru localizare |
| EGNOS e simulat | accesul EDAS e cerut, neaprobat | spus pe ecran |
| Imaginea Copernicus din demo nu e de la Constanța | tile-ul T16DDJ ține locul imaginii portului | spus pe ecran |
| Licența GFW e necomercială | navele fără AIS nu pot intra așa într-un abonament plătit | acord cu GFW sau altă sursă |
| Protecție slabă (scor 5/10, și doar după ce senzorii sunt instalați) | oricine poate combina aceleași surse publice; rețeaua de senzori e azi zero | viteză, studii de caz, relații locale |
| Bugetele clienților-țintă nu sunt publice | nu știm cât pot plăti | nu le estimăm; prețul se validează în interviuri |
| Prognoza nu are nicio cifră validată | e un model, nu un plan financiar | prețul și conversia se validează primele |
