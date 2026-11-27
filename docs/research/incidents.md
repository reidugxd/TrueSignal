# TrueSignal: incidente reale pentru pitch și pentru întrebări

Research făcut vineri, 27 noiembrie 2026. Fiecare incident are data, locul, ce s-a întâmplat, impactul, sursele și ce ar fi
făcut TrueSignal.

**Cum citești sursele**
- Un link simplu înseamnă că pagina a fost deschisă și citită.
- **[doar în căutare]**: informația vine din rezumatul motorului de căutare; pagina nu a fost deschisă. Tratează ca neverificată.
- **[o singură sursă]**: am găsit-o într-o singură sursă citită.
- **[inferență]**: concluzia noastră, nu a sursei.

**Cum citești evaluarea TrueSignal.** Cele cinci verificări sunt: (1) **Galileo OSNMA**, (2) **integritatea EGNOS**,
(3) **Copernicus** (sumele din catalog și urma semnată Traceability), (4) **Kineis** (HMAC și contor) și (5) **CAMS**
(plauzibilitatea senzorului). Verdictul pe loc ia starea cea mai gravă, iar lipsa datelor dă `unknown`, niciodată `ok`.
Evaluăm două stări:
- **Azi (hackathon):** OSNMA rulează pe fluxul galmon, nu pe un receptor la locul monitorizat. EGNOS rulează pe date simulate (fără cont EDAS). Kineis rulează pe simulator.
- **Pilot:** receptor GNSS cu OSNMA la loc, cont EDAS, cutia Kineis instalată.

Verdictele posibile: **detectat**, **parțial**, **nu ar fi ajutat**. Un „nu” explicat e mai util decât o exagerare.

---

## 1. Spoofing și bruiaj GNSS pe mare și în porturi

### 1.1 Marea Neagră, lângă Novorossiysk, iunie 2017: peste 20 de nave „mutate” pe uscat

- **Data și locul:** săptămâna din 19 iunie 2017, cu raportul din 22 iunie, 07:10 GMT. Poziția raportată: 44°15,7′N, 37°32,9′E, nord-estul Mării Negre, lângă Novorossiysk.
- **Ce s-a întâmplat:** comandantul unei nave a raportat la US Coast Guard NAVCEN că GPS-ul îi arăta poziția pe uscat, lângă aeroportul Gelendzhik. Nava se afla de fapt în derivă, la peste 25 de mile marine de acolo. Receptorul își considera totuși poziția „Safe within 100m”. Comandantul a confirmat pe VHF cu trei nave că problema era aceeași, iar pe radar apăreau ținte AIS fără ecou radar.
- **Impact:** peste 20 de nave afectate în aceeași zonă. Nu au fost raportate avarii. Autorul interferenței nu a fost confirmat oficial.
- **Surse:** [MARAD Alert 2017-005A](https://www.maritime.dot.gov/msci/2017-005a-black-sea-gps-interference), [MARAD Advisory 2017-006](https://www.maritime.dot.gov/msci/2017-006-global-gps-disruption) („more than 20 other vessels”), [Inside GNSS, 24.07.2017](https://insidegnss.com/reports-of-mass-gps-spoofing-attack-in-the-black-sea-strengthen-calls-for-pnt-backup/) (mesajele comandantului).
- **TrueSignal: parțial (doar în pilot).** Aici receptorul spunea că totul e în regulă, exact situația pe care o descriem în pitch. În 2017 OSNMA nu exista. Azi, un receptor OSNMA la loc ar vedea că datele Galileo lipsesc (bruiate) sau nu se autentifică, deci Galileo dă `unknown` sau `alert`, nu `ok` [inferență]. Cu galmon nu am fi văzut nimic: rețeaua nu e la Novorossiysk. TrueSignal monitorizează locuri fixe, nu nave, așa că ar avertiza portul, nu nava.

### 1.2 Rusia, Crimeea și Siria, 2016–2018: 9.883 de cazuri suspecte (C4ADS)

- **Data și locul:** februarie 2016 – noiembrie 2018, 10 locuri din Rusia, Crimeea și Siria, inclusiv coasta Mării Negre.
- **Ce s-a întâmplat:** analiza datelor AIS publice. C4ADS leagă o parte din spoofing de protecția VIP (deplasările șefului statului rus) și a unor obiective strategice. Pentru Marea Neagră indică un emițător probabil la un „palat” de pe coastă.
- **Impact:** **9.883 de cazuri suspecte**, care au afectat sistemele de navigație a **1.311 nave civile**.
- **Surse:** [C4ADS, „Above Us Only Stars”, 26.03.2019](https://c4ads.org/reports/above-us-only-stars/). Aceleași cifre apar în [GPS World](https://www.gpsworld.com/russia-practices-widespread-spoofing/) [doar în căutare].
- **TrueSignal: parțial (doar în pilot).** Arată că fenomenul e sistematic și vechi, nu o excepție. Un receptor OSNMA la un terminal de pe coastă ar marca Galileo `unknown` sau `alert` în ferestrele afectate. C4ADS a obținut asta din AIS, după fapt. Noi am avea dovada pentru locul nostru, în timp real [inferență].

### 1.3 Portul Shanghai, iulie 2018 – 2019: „cercurile” de spoofing

- **Data și locul:** din iulie 2018, cu un vârf în iulie 2019; râul Huangpu și Yangtze, Shanghai.
- **Ce s-a întâmplat:** pe AIS, navele săreau pe cercuri cu raza de 84–200 m, centrate lângă o uzină chimică. Todd Humphreys (UT Austin) a arătat că poziția falsă era un punct care se rotea pe cerc, cu o perioadă de 60–68 de secunde. Semnalul fals era aliniat cu semnalele reale, deci emițătorul era unul relativ sofisticat. Navele erau afectate pe o distanță de până la 20 km.
- **Impact:** mii de incidente, potrivit Inside GNSS. Autorul nu a fost identificat (stat, hoți de nisip sau altcineva).
- **Surse:** [Inside GNSS, 10.12.2019](https://insidegnss.com/sinister-spoofing-in-shanghai/). Articolul original [MIT Technology Review, 15.11.2019](https://www.technologyreview.com/2019/11/15/131940/ghost-ships-crop-circles-and-soft-gold-a-gps-mystery-in-shanghai/) a cerut o verificare de browser pe care nu am ocolit-o, deci e [doar în căutare].
- **TrueSignal: parțial (doar în pilot).** Spoofing-ul a vizat GPS. OSNMA autentifică doar Galileo. Dacă Galileo se autentifică, dar poziția GPS diferă de cea Galileo, atacul se vede abia printr-o comparație de poziții, pe care **nu o facem azi** [inferență]. Pentru pilot e o verificare evidentă.

### 1.4 Apele teritoriale românești, septembrie 2023: „bruiaj activ și constant”

- **Data și locul:** 28–29 septembrie 2023, declarație la Euro-Atlantic Resilience Forum, București. Locul vizat: apele teritoriale românești.
- **Ce s-a întâmplat:** generalul Daniel Petrescu, șeful Statului Major al Apărării, a spus că Rusia bruiază „activ și constant” GPS-ul navelor în apele teritoriale ale României și că asta crește riscul de coliziune.
- **Impact:** niciun incident concret descris public.
- **Surse:** [RFE/RL, 26.10.2023](https://www.rferl.org/a/russia-gps-jamming-black-sea-romania-bulgaria-ukraine/32655397.html), [RNT Foundation, 06.10.2023](https://rntfnd.org/2023/10/06/in-romanian-waters-russia-jamming-gps-turkish-ship-hits-mine/), care preia Romania Journal.
- **TrueSignal: parțial (doar în pilot).** Bruiajul înseamnă că lipsesc datele. La un terminal din Constanța cu receptor local, Galileo ar trece pe `unknown`, iar dispecerul ar vedea „nu am poziție verificată”, nu un verde fals [inferență].

### 1.5 Marea Neagră, la est de Constanța, primăvara 2025: spoofing aproape zilnic

- **Data și locul:** aprilie–mai 2025; navele de la est de Constanța și de la sud de Insula Șerpilor.
- **Ce s-a întâmplat:** Spire scrie că, în primăvara lui 2025, semnalele GNSS falsificate deasupra Mării Negre au ajuns aproape zilnic. Pe AIS, navele apăreau pe uscat, se învârteau în cerc sau ieșeau din rutele obișnuite. Raportul pomenește riscul pentru coridoarele de lângă Delta Dunării și platformele offshore românești.
- **Impact:** fără cifre pentru nave. În mai 2025, generalul Gheorghiță Vlad a spus că perturbările (spoofing și bruiaj) apar „în mare parte săptămânal”.
- **Surse:** [Spire, „GNSS interference report: Russia – Part 4 of 4: Black Sea & Romanian airspace”, publicat 24.09.2025](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/). Pagina s-a încărcat doar prin HTML-ul brut; data e din metadate. Declarația lui Vlad: [Newsweek România, 22.05.2025](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania).
- **TrueSignal: parțial (doar în pilot).** E exact zona clientului nostru: terminalul din Constanța și platformele. Galileo ar ieși din `ok` la loc. Azi, pe galmon, nu vedem nimic local și spunem asta.

### 1.6 Strâmtoarea Ormuz, iunie 2025: coliziunea Front Eagle – Adalynn în plin bruiaj

- **Data și locul:** 17 iunie 2025, Golful Oman, la circa 15 mile marine de Fujairah (EAU).
- **Ce s-a întâmplat:** petrolierul VLCC Front Eagle (2 milioane de barili) a lovit petrolierul Adalynn. Ambele au luat foc. Cu două zile înainte, datele de urmărire arătau Front Eagle pe uscat, în Iran. Din 13 iunie, circa 970 de nave pe zi au avut interferențe GPS în regiune (MICA), iar Windward a numărat aproape 1.000 de nave afectate din 12 iunie.
- **Impact:** incendii pe ambele nave, fără răniți. **Cauza oficială: „eroare de navigație”** (Frontline și JMIC), nu bruiajul.
- **Surse:** [GPS World, 18.06.2025](https://www.gpsworld.com/gnss-jamming-widespread-in-strait-of-hormuz-ships-collide/), [gCaptain, 20.06.2025](https://gcaptain.com/gps-jamming-in-strait-of-hormuz-raises-maritime-safety-concerns-after-tanker-collision/).
- **TrueSignal: nu ar fi ajutat direct.** Nava nu e un loc fix monitorizat, iar cauza nu e legată oficial de bruiaj. Cazul e bun ca dovadă a mediului, nu ca exemplu de detecție. Vezi „Ce nu putem spune”.

### 1.7 Marea Roșie, mai 2025: eșuarea portcontainerului MSC Antonia

- **Data și locul:** 10 mai 2025, Eliza Shoals, la sud de portul Jeddah.
- **Ce s-a întâmplat:** nava de 7.000 TEU, pe drumul de la Marsa Bashayer (Sudan) spre Jeddah, a deviat de la rută și a eșuat. Windward, MarineTraffic și Pole Star au găsit în AIS salturi de poziție specifice spoofing-ului. Cu o zi înainte, UKMTO a raportat interferențe la mai multe nave din Marea Roșie [doar în căutare].
- **Impact:** navă eșuată, fără răniți. **MSC nu a confirmat public spoofing-ul.**
- **Surse:** [Inside GNSS, 15.05.2025](https://insidegnss.com/msc-antonia-grounding-in-the-red-sea-attributed-to-suspected-gps-spoofing/). Un al doilea articol, [gCaptain despre Pole Star](https://gcaptain.com/pole-star-confirms-gps-interference-caused-msc-antonia-grounding/), e [doar în căutare].
- **TrueSignal: nu ar fi ajutat direct.** E vorba de o navă, nu de un loc fix. Cazul arată însă de ce un port are nevoie de o alertă de zonă, pe care pilotul și VTS-ul o pot transmite navelor [inferență].

### 1.8 Marea Baltică, Ust-Luga, decembrie 2024: vrachierul Meghna Princess

- **Data și locul:** 29 decembrie 2024, lângă portul rusesc Ust-Luga.
- **Ce s-a întâmplat:** potrivit presei din Bangladesh (care citează asociația ofițerilor de marină), nava a ieșit din rută în timpul unui episod de bruiaj GPS și a lovit o stâncă. Urma AIS publicată de Pole Star arată mutarea poziției pe uscat.
- **Impact:** corp și elice avariate, tancuri inundate. Nava a stat blocată săptămâni întregi și a plecat din nou abia pe 6 martie 2025.
- **Surse:** [Maritime Executive, 06.03.2025](https://maritime-executive.com/article/union-bangladeshi-bulker-grounded-off-ust-luga-and-was-stuck-for-weeks) [o singură sursă, care preia The Business Standard].
- **TrueSignal: nu ar fi ajutat direct.** Navă, ape rusești. E util pentru a arăta că bruiajul produce pagube fizice reale.

### 1.9 Marea Baltică, Golful Gdańsk, iunie–octombrie 2025: „spoofing pe GPS, bruiaj pe restul”

- **Data și locul:** iunie–octombrie 2025, nava de cercetare Imor, lângă coasta Poloniei și spre granița maritimă cu Kaliningrad.
- **Ce s-a întâmplat:** GPSPatron și Universitatea Maritimă din Gdynia au măsurat interferența la bordul unei nave. În iunie și iulie, poziția GNSS a lipsit circa 17% din timp în largul Gdańskului. Larg, departe de port, au apărut componente puternice de spoofing pe GPS și BeiDou. Cercetătorii descriu tehnica: **se falsifică doar GPS și se bruiază celelalte constelații**, ca receptorul să nu poată compara constelațiile între ele.
- **Impact:** nave din portul Gdynia apăreau în AIS în grupuri, pe poziții false.
- **Surse:** [Maritime Executive, 22.12.2025](https://maritime-executive.com/article/study-baltic-gps-disruption-comes-from-a-tactically-controlled-network).
- **TrueSignal: parțial (doar în pilot). E cel mai important caz pentru limitele noastre.** Dacă Galileo e bruiat, OSNMA nu are ce autentifica și **nu poate spune că GPS-ul e fals**. TrueSignal raportează atunci `unknown` pe Galileo, adică „nu pot confirma”, nu „atac detectat”. Asta e corect, pentru că nu dă verde, dar dovada atacului vine din lipsa Galileo, nu din OSNMA.

---

## 2. Aviație și spațiul aerian românesc

### 2.1 EASA: FIR București printre cele mai afectate regiuni (noiembrie 2026)

- **Data și locul:** SIB 2022-02R4 publicat pe 3 iulie 2026. Lista FIR-urilor e actualizată săptămânal; am citit-o pe 27.11.2026, cu datele din 25.11.2026.
- **Ce s-a întâmplat:** EASA listează FIR-urile afectate de bruiaj și spoofing, pe baza datelor ADS-B (NIC) și a rapoartelor. **LRBB București e pe locul 6 în ultimele 7 zile și pe locul 5 în ultimele 30 de zile, cu spoofing marcat**, după Ankara, Yangon, Lahore și Sofia.
- **Impact:** EASA spune că interferența poate duce la rerutări sau devieri.
- **Surse:** [EASA, GNSS Outages and Alterations](https://www.easa.europa.eu/en/domains/air-operations/global-navigation-satellite-system-outages-and-alterations) (pagina se schimbă săptămânal; **refaceți captura înainte de pitch**).
- **TrueSignal: nu ar fi ajutat direct** (nu facem aviație). E însă cea mai bună dovadă oficială și actuală că regiunea clientului nostru e afectată.

### 2.2 Spațiul aerian românesc, octombrie 2024: spoofing de la Boboc la Galați

- **Data și locul:** octombrie 2024, lângă Boboc (Buzău) și pe culoarul Buzău–Ploiești, apoi Tulcea–Babadag (8 și 19 octombrie) și Galați–Reni (26 octombrie).
- **Ce s-a întâmplat:** datele Spire din satelit (ADS-B) arată semnătura clasică a spoofing-ului: poziție degradată (NACp 0), dar integritate declarată bună (NIC 6–8). Avioanele aveau încredere într-o poziție greșită. Pozițiile false indicau spre Simferopol (Crimeea).
- **Impact:** indicii de spoofing la cel puțin 89 de aeronave lângă Boboc, 114 și 399 în celulele vecine.
- **Surse:** [Spire, Part 4, 24.09.2025](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/) [o singură sursă pentru cifre].
- **TrueSignal: nu ar fi ajutat direct** (aviație). Lecția se aplică însă și la noi: un receptor poate declara „integritate bună” pe o poziție falsă. De aceea nu ne bazăm pe ce spune receptorul despre el însuși.

### 2.3 Balonul InSpace lansat din Constanța, august 2024: spoofing măsurat la 11 km

- **Data și locul:** august 2024, lansare din Constanța, deasupra României.
- **Ce s-a întâmplat:** balonul a înregistrat bruiaj pe toate benzile GNSS (L1, L2, L5) și un spoofing clar la circa 11 km altitudine: poziția raportată a sărit spre Simferopol, deși balonul nu și-a schimbat traseul.
- **Impact:** după Spire, prima confirmare științifică a unui spoofing la mare altitudine în spațiul aerian NATO.
- **Surse:** [Spire, Part 4](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/) [o singură sursă; publicația InSpace nu am deschis-o].
- **TrueSignal: nu se aplică** (măsurătoare științifică). E însă un partener românesc posibil pentru date de interferență [inferență, necontactat].

### 2.4 România, 15 iulie – 15 august 2024: 231 de zboruri cu spoofing (OPSGROUP)

- **Data și locul:** 15.07–15.08.2024, culoarul Brașov–București–Constanța.
- **Ce s-a întâmplat:** un raport OPSGROUP, preluat de Gândul, numără 231 de zboruri afectate de spoofing în spațiul aerian românesc. Ministrul Transporturilor a spus că pierderea semnalului GPS nu afectează siguranța zborurilor, fiindcă există sistemele convenționale ROMATSA.
- **Impact:** 231 de zboruri, fără incidente de siguranță raportate.
- **Surse:** [Gândul, 24.10.2024](https://www.gandul.ro/actualitate/rusia-bruiaza-masiv-semnalul-gps-in-zona-marii-negre-90-din-semnalele-false-provin-din-crimeea-cum-ar-fi-afectat-traficul-aerian-20336491) [o singură sursă; raportul OPSGROUP nu l-am deschis].
- **TrueSignal: nu ar fi ajutat direct.** Cifra e utilă pentru context.

### 2.5 Dobrogea și Moldova, aprilie 2024: hărțile GPSJAM și tăcerea instituțiilor

- **Data și locul:** martie–aprilie 2024; Dobrogea aproape zilnic, plus Brăila, Galați, Vaslui, Iași, Bacău și Neamț în anumite zile.
- **Ce s-a întâmplat:** analiza Europei Libere pe datele GPSJAM și FlightRadar. ROMATSA nu a răspuns până la publicare. Directorii aeroporturilor din Iași și Constanța au spus că nu au primit sesizări.
- **Impact:** fără incidente raportate. Contextul european: peste 46.000 de zboruri cu probleme GPS în august 2023 – aprilie 2024, după o analiză The Sun și GPSJAM preluată de articol.
- **Surse:** [Europa Liberă România, 24.04.2024](https://romania.europalibera.org/a/harta-celor-mai-afectate-zone-din-romania-de-bruiajul-gps/32919006.html).
- **TrueSignal: nu ar fi ajutat direct.** Arată însă o problemă reală: lipsesc datele locale verificabile. Interferența se vede pe hărți, dar operatorii spun că nu au „nimic raportat”. TrueSignal produce exact dovada locală care lipsește [inferență].

### 2.6 Tartu (Estonia), aprilie 2024: Finnair suspendă zborurile

- **Data și locul:** 29 aprilie – 1 iunie 2024, aeroportul Tartu.
- **Ce s-a întâmplat:** procedura de apropiere de la Tartu se baza pe GPS. Interferența o făcea inutilizabilă, iar avioanele nu puteau ateriza. Finnair a suspendat zborurile o lună, până la introducerea unei proceduri fără GPS.
- **Impact:** zborurile zilnice Helsinki–Tartu anulate o lună.
- **Surse:** [Finnair, 29.04.2024](https://www.finnair.com/en/flight-information/archived-travel-information/finnair-suspends-flights-between-helsinki-and-tartu-for-a-month-3383244).
- **TrueSignal: nu ar fi ajutat direct.** E un exemplu bun de cost operațional concret și de soluția corectă: o procedură de rezervă fără GNSS. Planul nostru de răspuns face același lucru.

### 2.7 Plovdiv (Bulgaria), 31 august 2025: avionul Ursulei von der Leyen — un caz contestat

- **Data și locul:** 31 august 2025, apropierea de Plovdiv.
- **Ce s-a întâmplat:** echipajul a raportat o „problemă cu GPS” și a cerut o apropiere ILS. Comisia Europeană a confirmat bruiajul, iar autoritățile bulgare au spus inițial că suspectează Rusia. Analiza Flightradar24 arată că avionul a transmis NIC 8 și NACp 10 pe tot zborul, adică semnal bun, fără urme de bruiaj. Zborul s-a prelungit cu câteva minute, nu a stat o oră în așteptare. Pe 4 septembrie, vicepremierul bulgar a spus că nu există nicio dovadă de bruiaj. Câteva ore mai târziu, premierul a spus că bruiajul tot poate fi luat în calcul și a cerut verificări suplimentare.
- **Impact:** aterizare normală.
- **Surse:** [Flightradar24, actualizat 05.09.2025](https://www.flightradar24.com/blog/aviation-explainer-series/ursula-von-der-leyen-gps-jamming/). Știrile din 1 septembrie, de exemplu [Al Jazeera](https://www.aljazeera.com/news/2025/9/1/russia-suspected-of-jamming-navigation-on-eu-leaders-plane-above-bulgaria), sunt [doar în căutare].
- **TrueSignal: lecție de metodă.** Aici o afirmație a venit înaintea datelor. TrueSignal pune la fiecare alertă dovada (ce s-a verificat, ce nu știm), ca să nu repetăm greșeala. **Nu folosim cazul ca exemplu de atac** (vezi „Ce nu putem spune”).

### 2.8 Sofia, august–septembrie 2023: piloții raportează probleme GPS la apropiere

- **Data și locul:** 31 august și 1 septembrie 2023, apropierea de aeroportul Sofia.
- **Ce s-a întâmplat:** piloții au vorbit pe frecvența aeroportului despre probleme cu GPS-ul, iar datele GPSJAM le confirmă. Ministerul bulgar al Apărării a spus doar că bruiajul vine din „sisteme de război electronic”. BULATSA a spus că sunt incidente izolate, acoperite de radar.
- **Surse:** [RFE/RL, 26.10.2023](https://www.rferl.org/a/russia-gps-jamming-black-sea-romania-bulgaria-ukraine/32655397.html).
- **TrueSignal: nu ar fi ajutat direct.** E context regional pentru Bulgaria, care ar fi a doua piață.

---

## 3. Timpul GNSS și infrastructura critică

### 3.1 GPS, 26 ianuarie 2016: timpul UTC greșit cu 13 µs

- **Data și locul:** 26 ianuarie 2016, la nivel global. Meinberg a văzut problema de la circa 02:00 până la circa 12:00 UTC.
- **Ce s-a întâmplat:** la scoaterea din serviciu a satelitului SVN 23, un software de la sol a încărcat un parametru de corecție UTC greșit. Mai mulți sateliți GPS s-au declarat „sănătoși”, dar au transmis o corecție UTC greșită. Navigația a funcționat normal. Doar timpul UTC derivat era decalat cu circa 13 microsecunde.
- **Impact:** după Chronos, până la 12 ore de alarme la clienți din peste 50 de țări, de la 15 sateliți care transmiteau ora greșită. Un client a avut aproape 2.500 de alarme. Dana Goward (RNT Foundation) spune că sistemul ADS-B din aviație nu a funcționat corect 12 ore ([Inside GNSS](https://insidegnss.com/reports-of-mass-gps-spoofing-attack-in-the-black-sea-strengthen-calls-for-pnt-backup/)). Efectul asupra rețelelor DAB de radio e [doar în căutare]. US Air Force a confirmat că nu era vorba de bruiaj sau spoofing.
- **Surse:** [GPS World, 24.02.2016](https://www.gpsworld.com/world-dodges-gps-bullet/) (citează comunicatul USAF și raportul Chronos), [Meinberg, 28.01.2016](https://www.meinbergglobal.com/english/news/global-gps-time-anomaly-on-tue-jan-26th.htm).
- **TrueSignal: nu ar fi ajutat (azi).** Nimic nu era falsificat: semnalul era autentic, iar eroarea venea de la operator. OSNMA autentifică datele Galileo, nu corectitudinea GPS. EGNOS urmărește erorile de distanță, nu parametrii UTC. **Idee pentru pilot:** compararea timpului UTC din GPS cu cel din Galileo ar fi arătat diferența de 13 µs [inferență].

### 3.2 Trecerea săptămânii GPS, 6 aprilie 2019: rețeaua NYCWiN a orașului New York

- **Data și locul:** 6 aprilie 2019, New York.
- **Ce s-a întâmplat:** contorul de săptămâni GPS, pe 10 biți, a trecut de la 1023 la 0. Echipamente vechi, neactualizate, au interpretat greșit data. Rețeaua radio a orașului (NYCWiN, 500 de milioane de dolari) a căzut.
- **Impact:** orașul a pierdut legătura cu semafoarele din 12.389 de intersecții. Au fost afectate camerele de citire a numerelor de înmatriculare, camerele de trafic și sistemul de pontaj al angajaților. Raportul orașului dă restabilirea completă pe 17 aprilie.
- **Surse:** [Inside GNSS, 11.04.2019](https://insidegnss.com/gps-rollover-hamstrings-new-york-city-wireless-network-and-a-handful-of-other-systems/). [Evaluarea orașului New York](https://www.nyc.gov/assets/home/downloads/pdf/office-of-the-mayor/nycwin-incident-assessment.pdf) e [doar în căutare] (data de 17 aprilie vine de acolo).
- **TrueSignal: nu ar fi ajutat.** Defectul era în software-ul receptoarelor, nu în semnal. Cazul e util pentru întrebarea „ce se întâmplă când o sursă de timp minte fără să fie atacată”.

### 3.3 Galileo, iulie 2019: întreruperea de 6–7 zile

Detaliile sunt în secțiunea 7.1. Pentru timp: Galileo a anunțat degradarea serviciului pe toți sateliții, inclusiv serviciul de timp. Cauza a fost un defect al echipamentelor de la sol care generează timpul sistemului.

### 3.4 Marea Britanie: cât costă o întrerupere GNSS (London Economics pentru UK Space Agency, 2023)

- **Ce este:** studiu, nu incident. Scenariul: o întrerupere GNSS în toată Marea Britanie.
- **Cifre:** **7,644 miliarde de lire** pentru 7 zile și **1,424 miliarde** pentru 24 de ore. Beneficiul anual al GNSS: 13,622 miliarde de lire. Pentru porturi, studiul dă exemplul Dover: 334 de milioane de lire în mărfuri pe zi, peste 850 de camioane la coadă și aproape 4.000 de pasageri blocați într-o întrerupere de 24 de ore.
- **Surse:** [GOV.UK, rezumat, 18.10.2023](https://www.gov.uk/government/publications/report-the-economic-impact-on-the-uk-of-a-disruption-to-gnss/the-economic-impact-on-the-uk-of-a-disruption-to-gnss-executive-summary).
- **TrueSignal:** argument de business pentru porturi. Atenție: cifrele sunt pentru Marea Britanie. **Nu le transpunem pentru România** fără un calcul propriu.

### 3.5 GLONASS, 1 aprilie 2014 (pe scurt)

- Chronos compară eroarea GPS din 2016 cu întreruperea GLONASS din 1 aprilie 2014, la aceeași scară, și spune că impactul asupra timpului a fost mai mare în 2016. Sursa: [GPS World](https://www.gpsworld.com/world-dodges-gps-bullet/) [o singură sursă; detaliile GLONASS nu le-am verificat separat].

---

## 4. Atacuri asupra telemetriei din teren, SCADA și IoT prin satelit

### 4.1 Viasat KA-SAT, 24 februarie 2022: 5.800 de turbine Enercon fără monitorizare de la distanță

- **Data și locul:** 24 februarie 2022, de la circa 03:02 UTC, cu o oră înainte de invazia Ucrainei. Ucraina și mare parte din Europa.
- **Ce s-a întâmplat:** atacatorul a intrat prin rețeaua de la sol, printr-un VPN configurat greșit, a ajuns în segmentul de management KA-SAT și a scos din funcțiune modemurile unei partiții pentru consumatori. A urmat un atac de tip denial of service din modemuri aflate în Ucraina. După Viasat, satelitul și infrastructura de la sol nu au fost compromise direct. SentinelOne a găsit malware-ul AcidRain, iar Viasat a confirmat ulterior folosirea lui [doar în căutare].
- **Impact:** zeci de mii de modemuri scoase din rețea. Viasat a trimis zeci de mii de modemuri noi distribuitorilor. **Enercon: 5.800 de turbine, cu 11 GW în total, au pierdut monitorizarea și controlul de la distanță.** Turbinele au continuat să producă în mod automat. BSI nu se aștepta la efecte asupra stabilității rețelei.
- **Atribuire:** UE, Marea Britanie și SUA au atribuit atacul Rusiei pe 10 mai 2022 [doar în căutare: de exemplu [CNBC](https://www.cnbc.com/2022/05/10/russia-behind-cyberattack-against-satellite-internet-modems-in-ukraine.html); comunicatul Consiliului UE nu l-am deschis].
- **Surse:** [Viasat, raportul incidentului, 30.03.2022](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/), [Power Technology, 01.03.2022](https://www.power-technology.com/news/enercon-turbine-disruption/) (preia Handelsblatt), [SentinelOne, AcidRain](https://www.sentinelone.com/labs/acidrain-a-modem-wiper-rains-down-on-europe/) [doar în căutare].
- **TrueSignal: parțial.** (a) TrueSignal nu protejează legătura de control a turbinelor și nu ar fi oprit atacul. (b) O sursă care tace devine `unknown`, deci dispecerul vede imediat că a pierdut datele locului și nu rămâne pe ultimul „ok” (R3 din [modelul de amenințări](../threat-model.md)). (c) Kineis e o constelație și o rețea separată de KA-SAT. Cutia ar fi trimis în continuare câteva mesaje semnate pe zi, deci un **canal de rezervă independent**, cu debit foarte mic, nu de control [inferență].

### 4.2 Polonia, 29 decembrie 2025: peste 30 de parcuri eoliene și solare atacate

- **Data și locul:** 29 decembrie 2025, Polonia.
- **Ce s-a întâmplat:** un atac coordonat, pur distructiv, asupra a peste 30 de parcuri eoliene și fotovoltaice, a unei mari centrale de cogenerare (căldură pentru aproape jumătate de milion de clienți) și a unei firme din industrie. În parcuri, ținta au fost stațiile de racord la rețea: RTU-uri, HMI-uri, relee de protecție, modemuri. Atacatorul a stricat firmware-ul controlerelor și a rulat un wiper.
- **Impact:** RTU-urile distruse au tăiat comunicația cu operatorul de distribuție și controlul de la distanță. **Producția de energie a continuat.** La centrală, wiper-ul a fost oprit de EDR.
- **Atribuire:** CERT Polska găsește o suprapunere mare cu infrastructura grupului numit Static Tundra, Berserk Bear, Ghost Blizzard sau Dragonfly.
- **Surse:** [CERT Polska, 30.01.2026](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/). Detaliul despre parolele implicite și lipsa MFA e [doar în căutare] ([TechCrunch](https://techcrunch.com/2026/01/30/russian-hackers-breached-polish-power-grid-thanks-to-bad-security-report-says)).
- **TrueSignal: parțial (vizibilitate, nu prevenire).** Exact segmentul nostru: un parc din Dobrogea. TrueSignal nu e un sistem de detecție a intruziunilor OT. O cutie Kineis independentă ar fi spus însă, pe un canal separat, că locul e în viață, iar senzorul (lumina, comparată cu CAMS) e plauzibil. Dispecerul ar fi știut că a pierdut doar canalul, nu și locul [inferență].

### 4.3 Ucraina, 23 decembrie 2015: prima pană de curent produsă printr-un atac cibernetic

- **Data și locul:** 23 decembrie 2015, trei companii regionale de distribuție (oblenergo) din Ucraina.
- **Ce s-a întâmplat:** atacatorii au intrat de la distanță în rețelele companiilor (BlackEnergy a fost găsit în rețele, dar rolul lui a rămas neclar). Au deschis întrerupătoare din sistemele SCADA.
- **Impact:** **circa 225.000 de clienți fără curent.** Echipa interagenții SUA nu a putut examina direct dovezile tehnice. Guvernul SUA a atribuit atacul unor actori statali ruși (actualizare din 2021).
- **Surse:** [CISA, IR-ALERT-H-16-056-01](https://www.cisa.gov/news-events/ics-alerts/ir-alert-h-16-056-01). [Analiza E-ISAC și SANS](https://nsarchive.gwu.edu/sites/default/files/documents/3891751/SANS-and-Electricity-Information-Sharing-and.pdf) e [doar în căutare].
- **TrueSignal: nu ar fi ajutat.** Atacatorii au controlat chiar sistemele operatorului. O semnătură pe telemetrie nu oprește un atacator care stă în SCADA.

### 4.4 Kiev, 17 decembrie 2016: Industroyer

- **Data și locul:** 17 decembrie 2016, o stație electrică de lângă Kiev.
- **Ce s-a întâmplat:** malware-ul Industroyer (CrashOverride la Dragos) comandă direct întrerupătoarele, prin protocoalele industriale standard.
- **Impact:** o parte din Kiev a rămas fără curent circa o oră. În 2017, ESET scria că legătura dintre malware și pana de curent nu e încă confirmată. Ulterior, ESET și Dragos au adunat dovezi că malware-ul a fost implicat [doar în căutare].
- **Surse:** [ESET, 12.06.2017](https://www.welivesecurity.com/2017/06/12/industroyer-biggest-threat-industrial-control-systems-since-stuxnet/).
- **TrueSignal: nu ar fi ajutat.** Atac direct asupra comenzilor, nu asupra datelor din teren.

### 4.5 Bremanger (Norvegia), 7 aprilie 2025: un baraj controlat de la distanță

- **Data și locul:** 7 aprilie 2025, Bremanger, vestul Norvegiei.
- **Ce s-a întâmplat:** atacatorii au intrat în sistemul care comandă de la distanță o vană a barajului și au deschis-o complet. Serviciul de securitate PST a spus în august 2025 că în spate au fost hackeri pro-ruși și că atacul a fost o demonstrație de forță.
- **Impact:** circa 500 de litri pe secundă în plus, timp de patru ore, până la oprire. Fără răniți. Barajul e folosit pentru piscicultură, nu pentru energie [doar în căutare].
- **Surse:** [Security Affairs, 14.08.2025](https://securityaffairs.com/181143/hacktivism/norway-confirms-dam-intrusion-by-pro-russian-hackers.html).
- **TrueSignal: nu ar fi ajutat (azi).** Nu avem un senzor de debit sau de nivel. Un astfel de senzor, semnat și verificat față de o referință independentă, ar fi o extensie naturală, dar nu există acum [inferență].

### 4.6 Stuxnet, 2009–2010: operatorii au văzut valori „normale” înregistrate dinainte

- **Ce s-a întâmplat:** atacul asupra centrifugelor de la Natanz. Symantec descrie, pentru varianta 0.5, că malware-ul înregistra starea normală și o retransmitea operatorilor în timpul atacului. Ralph Langner descrie o buclă de 21 de secunde de valori înregistrate [ambele doar în căutare: [Foreign Policy, Langner, 2013](https://foreignpolicy.com/2013/11/19/stuxnets-secret-twin/) a deschis doar titlul; [Symantec](https://www.symantec.com/connect/blogs/stuxnet-05-disrupting-uranium-processing-natanz)].
- **TrueSignal: parțial, ca principiu.** Contorul nostru prinde un mesaj semnat trimis din nou. Stuxnet însă repeta valorile **înainte** de orice semnătură, în PLC, deci HMAC nu ajută. Ajută doar comparația cu o referință fizică independentă, cum facem cu CAMS pentru lumină. Pentru turația unei centrifuge, o astfel de referință nu există [inferență].

---

## 5. Imagini din satelit falsificate sau manipulate

### 5.1 Studiul „Deep fake geography”, aprilie 2021

- **Ce este:** Zhao și colaboratorii (Universitatea Washington), în *Cartography and Geographic Information Science*, 21.04.2021. Cercetătorii au generat imagini din satelit false ale orașului Tacoma, cu trăsături preluate din Seattle și Beijing, folosind o rețea neuronală. Apoi au căutat metode de detecție.
- **Cifre și context:** comunicatul UW spune că, în 2019, directorul NGA a sugerat că imaginile din satelit manipulate cu AI pot fi o amenințare serioasă la adresa securității naționale. Comparația pe 26 de indicatori, cu diferențe la 20 dintre ei, e [doar în căutare].
- **Surse:** [UW News, 21.04.2021](https://www.washington.edu/news/2021/04/21/a-growing-problem-of-deepfake-geography-how-ai-falsifies-satellite-images/).
- **TrueSignal: detectat, dacă imaginea pretinde că e un produs Copernicus.** O imagine generată nu are suma din catalogul CDSE și nici urma semnată Traceability, deci `verify` nu dă `ok`. **Limita:** verificăm proveniența, nu detectăm imaginea falsă după conținut. O imagine falsă care nu pretinde că vine din Copernicus nu trece deloc prin verificarea noastră.

### 5.2 MH17: imaginile din satelit prezentate de Ministerul Apărării al Rusiei, iulie 2014

- **Data și locul:** conferința de presă din 21 iulie 2014. Analiza Bellingcat: 31 mai 2015.
- **Ce s-a întâmplat:** Bellingcat arată că imaginile cu sisteme Buk ucrainene, datate 14 și 17 iulie, erau de fapt din iunie 2014 și că fuseseră editate (un lansator șters, altele adăugate).
- **Atenție:** datarea greșită e bine argumentată, cu comparații din Google Earth și o imagine DigitalGlobe din 17 iulie. Analiza pixelilor (error level analysis) a fost criticată de Neal Krawetz (FotoForensics), după un rezumat [doar în căutare].
- **Surse:** [Bellingcat, 31.05.2015](https://www.bellingcat.com/news/uk-and-europe/2015/05/31/mh17-forensic-analysis-of-satellite-images-released-by-the-russian-ministry-of-defence), [Bellingcat, 12.06.2015, imaginea din 17 iulie](https://www.bellingcat.com/news/2015/06/12/july-17-imagery-mod-comparison/) [doar în căutare].
- **TrueSignal: nu ar fi ajutat direct.** Imaginile erau comerciale sau militare, nu Copernicus, iar rezoluția Sentinel-2 (10 m) nu arată un lansator Buk. Lecția rămâne: **data și proveniența** unei imagini sunt la fel de importante ca pixelii.

### 5.3 Bucha, aprilie 2022: imagini reale, cu proveniență, contra unei negări

- **Data și locul:** imagini Maxar din 19 și 21 martie 2022, publicate pe 4–6 aprilie 2022; strada Iablunska, Bucha.
- **Ce s-a întâmplat:** Rusia a spus că trupurile au apărut după retragerea trupelor ei, pe 30 martie. Imaginile Maxar arătau trupurile pe stradă încă din martie, în aceleași poziții ca în filmările din 1–2 aprilie. Kremlinul a spus că imaginile ucrainene erau false.
- **Surse:** [AFP prin Dawn, 06.04.2022](https://www.dawn.com/news/1683642).
- **TrueSignal: cazul invers, util ca argument.** Aici imaginea cu proveniență verificabilă a fost dovada. Asta construim pentru produsele Copernicus: o imagine pe care o poți apăra când cineva spune că e falsă.

### 5.4 Războiul SUA–Israel–Iran, martie 2026: imagini din satelit false, făcute cu AI

- **Data și locul:** martie 2026, rețelele sociale.
- **Ce s-a întâmplat:** Tehran Times a publicat o imagine „înainte și după” cu o bază americană din Qatar „complet distrusă”. Era o versiune manipulată cu AI a unei imagini Google Earth cu o bază din Bahrain. AFP a găsit în alte imagini false filigranul SynthID. Tot AFP pomenește imagini false din satelit apărute în timpul războiului Rusia–Ucraina, al conflictului India–Pakistan din 2025 și al atacului de la aeroportul din Niamey (Niger), unde imaginile operatorului Vantor au arătat că pozele cu terminalul în flăcări erau false.
- **Impact:** milioane de vizualizări.
- **Surse:** [AFP prin Dawn, 09.03.2026](https://www.dawn.com/news/1980066).
- **TrueSignal: nu ar fi ajutat direct** (dezinformare pe rețele, imagini comerciale de înaltă rezoluție). Pentru un operator, regula rămâne: o imagine fără proveniență nu intră în raportul de incident.

### 5.5 India–Pakistan, mai 2025: imaginile cu baza Adampur

- **Ce s-a întâmplat:** după analistul Damien Symon, imaginile răspândite de partea pakistaneză erau din perioada dinaintea conflictului sau editate digital (cratere adăugate lângă un S-400). Una din martie 2025 arăta un MiG-29 în mentenanță, nu un Su-30 distrus.
- **Surse:** [India TV](https://www.indiatvnews.com/news/india/pakistan-adampur-air-base-strike-claim-debunked-by-satellite-images-check-expert-analysis-sukhoi-su-30mki-damien-symon-operation-sindoor-punjab-2025-06-08-993778) [doar în căutare; sursele găsite sunt aproape toate indiene, deci parte în conflict]. Confirmare neutră, generală: [AFP, 2026](https://www.dawn.com/news/1980066) („reports of fake satellite imagery” în conflictul India–Pakistan).
- **TrueSignal: nu ar fi ajutat direct.** **Nu îl folosim în pitch** decât ca mențiune, din cauza surselor.

---

## 6. Infrastructura românească de la Marea Neagră

### 6.1 Neptun Deep, 20 august 2026: dronă navală cu explozibil distrusă de F-16

- **Data și locul:** 20 august 2026. Detectată la 06:28 de o navă comercială, la câteva sute de metri de lucrările de la Neptun Alpha, în zona economică exclusivă, la circa 80 de mile marine est de Constanța.
- **Ce s-a întâmplat:** MApN a cerut preluarea comenzii la nivel NATO de către Armata Română. Două F-16 au decolat, iar unul a distrus drona cu tunul de bord. Ministrul Apărării a spus că drona avea explozibil și că partea ucraineană a confirmat oficial că nu e a ei. Inițial s-a vorbit de două drone, apoi de una singură [doar în căutare: [intellinews](https://www.intellinews.com/naval-drone-carrying-explosives-destroyed-near-romania-s-neptun-alpha-platform-462652/)].
- **Impact:** câteva sute de oameni lucrau pe platformă. OMV Petrom a spus că operațiunile nu au fost afectate [doar în căutare; vezi și [strategy.md](../strategy.md); [Maritime Executive](https://maritime-executive.com/article/romanian-forces-destroy-russian-drone-near-black-sea-gas-project)].
- **Surse:** [AGERPRES, 20.08.2026](https://agerpres.ro/english/2026/08/20/marine-drone-destroyed-in-area-of-neptun-deep-platform---defmin-miruta--1586456).
- **TrueSignal: nu ar fi ajutat la dronă.** Nu detectăm drone și nu spunem că o facem. Cazul arată însă miza: infrastructura offshore a României e o țintă reală. Pe o platformă, decizia se ia pe date (poziție, timp, imagini, senzori) care trebuie să fie de încredere exact în aceste momente [inferență].

### 6.2 Neptun Deep, 11 august 2026: două drone Gerbera în derivă

- **Data și locul:** 11 august 2026, circa 90 de mile marine de Constanța, zona Neptun Deep.
- **Ce s-a întâmplat:** o navă care lucra la platformă a observat două drone în derivă și alte resturi. Scafandrii Armatei le-au distrus prin detonare controlată. Partea ucraineană a confirmat că nu sunt ale ei. Gerbera e o dronă ieftină, folosită de armata rusă mai ales ca momeală.
- **Surse:** [Romania Insider, 12.08.2026](https://www.romania-insider.com/two-drifting-drones-destroyed-near-romanias-neptun-deep-aug-2026).
- **TrueSignal: nu ar fi ajutat.** Context.

### 6.3 Neptun Deep și Articolul 5, ianuarie 2026

- **Ce s-a întâmplat:** generalul Gheorghiță Vlad a spus că Neptun Deep, aflat în zona economică exclusivă, s-ar putea să nu fie acoperit de Articolul 5 NATO. Ministrul Energiei a spus că platforma e acoperită, dar conductele țin de mecanismele naționale [doar în căutare: [Capital](https://www.capital.ro/bogdan-ivan-platforma-neptun-deep-acoperita-de-articolul-5-al-nato-infrastructura-precum-conductele-e-responsabilitatea-romaniei.html)].
- **Surse:** [Romania Insider, 16.01.2026](https://www.romania-insider.com/romania-neptun-deep-nato-security-guarantee-2026) (doar începutul articolului e public).
- **TrueSignal:** argument pentru uz dublu și pentru reziliența asumată de operator (CER, NIS2). Când protecția aliată nu e automată, operatorul are nevoie de propriile dovezi [inferență].

### 6.4 MCM Black Sea, 8 iulie 2026: misiunea extinsă la infrastructura subacvatică

- **Ce s-a întâmplat:** la summitul NATO de la Ankara, România, Bulgaria și Turcia au extins misiunile grupului de deminare (MCM Black Sea TG) la protecția infrastructurii critice subacvatice. Grupul a fost creat pe 11 ianuarie 2024, e operațional din 1 iulie 2024 și avea atunci zece activări.
- **Surse:** [MApN, comunicatul nr. 138, 08.07.2026](https://english.mapn.ro/cpresa/6813_romania,-bulgaria-and-turkiye-expand-the-mcm-black-sea-tg-missions).
- **TrueSignal:** context. Statele protejează fizic infrastructura. Noi lucrăm pe stratul de date.

### 6.5 Minele în derivă: dragorul „Locotenent Dimitrie Nicolescu”, 8 septembrie 2022

- **Data și locul:** 8 septembrie 2022, circa 25 de mile marine de Constanța.
- **Ce s-a întâmplat:** dragorul a fost trimis să neutralizeze o mină în derivă. Pe vreme rea, scafandrii nu au putut interveni, iar mina a lovit nava și a explodat.
- **Impact:** o gaură mică la pupa, lângă linia de plutire. Fără răniți. Era a 28-a mină în derivă găsită în vestul Mării Negre de la invazie. În mai 2025, generalul Vlad vorbea de **122 de mine în derivă** descoperite de la începutul războiului.
- **Surse:** [Maritime Executive, 09.09.2022](https://maritime-executive.com/article/romanian-navy-minesweeper-hit-and-damaged-by-drifting-mine), [Newsweek România, 22.05.2025](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania).
- **TrueSignal: nu ar fi ajutat.** Context de risc fizic.

### 6.6 Sulina, 5 octombrie 2023: Kafkametler, un caz contestat

- **Data și locul:** 5 octombrie 2023, circa 11 mile marine nord de Sulina, la intrarea în Canalul Sulina.
- **Ce s-a întâmplat:** Reuters și Ambrey au raportat că nava turcească Kafkametler a lovit o mină și are avarii minore. A doua zi, autoritatea maritimă turcă a spus că explozia a avut loc la 15–20 m în spatele navei, fără contact cu o mină. Marina ucraineană, comandantul și armatorul au spus că nava nu are avarii.
- **Surse:** [RNT Foundation, 06.10.2023](https://rntfnd.org/2023/10/06/in-romanian-waters-russia-jamming-gps-turkish-ship-hits-mine/) (preia Reuters), [Maritime Executive, 06.10.2023](https://maritime-executive.com/article/turkey-and-ukraine-deny-reports-of-mine-strike-on-cargo-ship-off-romania).
- **TrueSignal: nu ar fi ajutat.** Vezi „Ce nu putem spune”.

### 6.7 Delta Dunării: fragmente de drone pe teritoriul României (2023–2025)

- **Date și locuri:** 6 septembrie 2023, Plauru (Tulcea), în fața portului Izmail; 11 noiembrie 2025, nordul județului Tulcea, la circa 5 km în interiorul graniței.
- **Ce s-a întâmplat:** după atacurile rusești asupra porturilor ucrainene de la Dunăre, s-au găsit fragmente de drone în România. În 2023, MApN a negat inițial, apoi a confirmat fragmentele. În 2025 s-a emis RO-Alert pentru nordul Tulcei, iar fragmentele au căzut într-o zonă locuită.
- **Surse:** [Washington Post prin Spokesman-Review, 06.09.2023](https://www.spokesman.com/stories/2023/sep/06/romania-finds-suspected-russian-drone-fragments-on/), [Euronews, 11.11.2025](https://www.euronews.com/2025/11/11/nato-member-romania-finds-drone-fragments-after-russian-strikes-on-ukrainian-ports).
- **TrueSignal: nu ar fi ajutat.** Context pentru porturile Dunării și Sulina. Spire leagă activitatea dronelor de episoadele de interferență GNSS din zonă ([Part 4](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/)).

### 6.8 Cabluri și conducte submarine românești: niciun incident documentat găsit

- Generalul Vlad pomenește public „amenințări legate de cablurile și conductele subacvatice” ([Newsweek România, 22.05.2025](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania)). Nu am găsit însă **niciun incident documentat** cu un cablu sau o conductă tăiată ori avariată în Marea Neagră în 2024–2026. Incidentele cunoscute sunt în Baltică (Nord Stream 2022, Balticconnector și EE-S1 2023, C-Lion1 2024), după un rezumat [doar în căutare]. Vezi „Ce nu putem spune”.

---

## 7. Integritatea EGNOS și Galileo

### 7.1 Galileo, 11–18 iulie 2019: întreruperea serviciului pe toată constelația

- **Data:** NAGU 2019025, emis pe 11.07.2019 la 14:45 UTC, cu începutul evenimentului la **11.07.2019, 01:00 UTC**: degradarea serviciului pe toți sateliții. Serviciile inițiale au fost restabilite pe **18 iulie 2019** (comunicatul DLR scrie greșit „2018”).
- **Ce s-a întâmplat:** după DLR, un defect al unor echipamente din centrele de control Galileo (Fucino și Oberpfaffenhofen), care generează timpul sistemului și calculează orbitele prezise. Din aceste date se construiesc mesajele de navigație. Serviciul de căutare și salvare a funcționat. Surse neoficiale indicau Precise Timing Facility. S-a format o comisie independentă de anchetă.
- **Surse:** [Inside GNSS, 13.07.2019](https://insidegnss.com/update-galileo-service-degraded-on-all-satellites-precise-timing-facility-problems-cited/) (textul NAGU), [DLR, 19.07.2019](https://www.dlr.de/en/latest/news/2019/03/20190719_european-galileo-satellite-navigation-systems-resumes-initial-services).
- **TrueSignal: parțial.** OSNMA nu era în serviciu în 2019. Un eveniment similar azi: mesaje Galileo nevalide sau lipsă înseamnă fără tag-uri verificate, deci `unknown`, nu `ok`. Cauza n-am vedea-o, dar n-am da verde. Receptoarele multi-constelație au trecut pe GPS, iar noi am spune că Galileo nu mai poate fi verificat [inferență].

### 7.2 EGNOS, 13–17 octombrie 2025: întreruperea tuturor serviciilor EGNOS

- **Data:** început **13.10.2025, 09:59 UTC**. Open Service restabilit pe 13.10 la 16:01 UTC. Safety of Life pentru aviație și serviciul maritim ESMAS, restabilite pe **17.10.2025 la 11:30 UTC**. **EDAS nu a fost întrerupt.**
- **Ce s-a întâmplat:** Service Notice 35 nu dă cauza. Recomandă repornirea receptorului dacă problemele continuă.
- **Impact:** circa patru zile fără Safety of Life și fără ESMAS (serviciul maritim).
- **Surse:** [EGNOS Service Notice #35, v4.0, 17.10.2025](https://egnos.gsc-europa.eu/documents/egnos-service-notice-35-egnos-service-fully-recovered) (textul PDF-ului e citit local).
- **TrueSignal: detectat (în pilot, cu cont EDAS; azi, simulat).** Datele vin prin EDAS, care a funcționat. O întrerupere EGNOS apare ca MT0 („Don't use”), adică `alert`, sau ca mesaje lipsă, adică `unknown`. Exact scenariul `lost` din `egnos/` [inferență: ce au transmis concret GEO-urile nu e în notă].

### 7.3 EGNOS, aprilie 2024 – iulie 2025: LPV-200 retras peste 60°N din cauza ionosferei

- **Ce s-a întâmplat:** din precauție, nivelul LPV-200 a fost declarat indisponibil peste 60°N. Stațiile de referință EGNOS au măsurat erori verticale peste pragul de 10 m: de exemplu 10,90 m la Tromsø, pe 29.10.2024, timp de 25 de secunde, și 10,60 m la Kirkenes, aceeași zi, timp de 137 de secunde. Serviciul a fost declarat complet recuperat pe 3 iulie 2025.
- **Surse:** [EGNOS Service Notice #32, v3.0, 03.07.2025](https://egnos.gsc-europa.eu/documents/egnos-service-notice-32-lpv-200-service-level-fully-recovered-above-60degn-latitude) (textul PDF-ului e citit local).
- **TrueSignal: nu ar fi detectat.** Modulul `egnos/` citește MT0, MT1, MT2–5 și MT6, nu corecțiile ionosferice (MT18, MT26). La latitudinea Constanței, problema nu s-ar fi aplicat. Bun ca răspuns onest la întrebarea „ce nu vedeți”.

### 7.4 Galileo OSNMA, octombrie–noiembrie 2026: întreruperi ale serviciului de autentificare

- **Date:** NAGU 2026045: **întrerupere scurtă, neplanificată, a OSNMA pe 6 octombrie 2026**, de la 06:39 UTC. NAGU 2026049: **întrerupere OSNMA planificată pe 24 noiembrie 2026**, de la 08:30 UTC, anunțată pe 20.11. NAGU 2026051: OSNMA din nou utilizabil din 24.11, 15:25 UTC. Tot în noiembrie, NAGU 2026048: satelitul GSAT0209, indisponibil neplanificat din 17.11.2026, 14:01 UTC, „până la noi ordine”.
- **Context:** OSNMA e declarat operațional din 24 iulie 2025 ([EUSPA, 05.09.2025](https://www.euspa.europa.eu/newsroom-events/news/testing-operations-galileo-osnma-service-now-available-users)).
- **Surse:** [GSC, notificări active](https://www.gsc-europa.eu/system-status/user-notifications), [GSC, notificări arhivate](https://www.gsc-europa.eu/system-status/user-notifications-archived) (citite pe 27.11.2026).
- **TrueSignal: detectat ca „nu pot verifica”.** Când OSNMA nu e transmis, nu există tag-uri, deci `unknown`. Dacă Galileo anunță „DON'T USE”, `galileo/run_osnma.py` dă `warning`. **Un sistem care ar trata lipsa autentificării ca „ok” ar fi dat verde pe 24 noiembrie, cu trei zile înainte de hackathon.** E cel mai concret argument pentru regula „lipsa datelor nu e `ok`”.

### 7.5 WAAS (SUA), 10–12 mai 2024: furtuna geomagnetică oprește ghidajul vertical

- **Ce s-a întâmplat:** analogul american al EGNOS. Detectorul de furtuni extreme WAAS s-a declanșat pe 10 mai, iar serviciile LP, LPV și LPV-200 s-au pierdut în SUA continentală și Alaska. La Albuquerque, LPV a fost indisponibil de pe 10 mai, 19:12 UTC, până pe 11 mai, 10:25 UTC. Kp a trecut de 9.
- **Surse:** [FAA, WAAS Technical Report DR 158, 15.05.2024](https://www.nstb.tc.faa.gov/Discrepancy%20Reports%20PDF/DR%20158%20Iono%20Activity%20May%2010%20-%2012%202024.pdf) (PDF citit local). Efectul aceleiași furtuni asupra EGNOS, cu integritate păstrată și erori ionosferice mai mari, apare într-o prezentare ESSP marcată „EU Proprietary Information”. **Nu o cităm.**
- **TrueSignal: lecție de proiectare.** Sistemul de integritate își declară singur indisponibilitatea, în loc să dea date proaste. Asta facem și noi cu `unknown`.

### 7.6 EGNOS: stații RIMS scoase din rețea (2023)

- După un rezumat, Service Notice 24 (martie 2023) anunță scoaterea stațiilor RIMS din Egipt, cu efect în sud-estul zonei de serviciu. Service Notice 29 (octombrie 2023) privește oprirea temporară a unor RIMS. O prezentare EUSPA din 2024 spune că lipsa stațiilor din Egipt și Israel a afectat performanța în sud-est (Cipru) [toate doar în căutare: [SN 24](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-24.pdf), [SN 29](https://egnos.gsc-europa.eu/node/11256); PDF-ul SN 29 descărcat nu a avut text extractibil].
- **TrueSignal:** context. Marginea de sud-est a zonei EGNOS e mai fragilă. Constanța nu e la margine, dar cazul trebuie verificat înainte de a fi folosit.

---

## Top 5 pentru pitch

Ales după: relevanță locală, reziliență și limite spuse onest,
comportament la defecte, hardware și teren.

1. **Novorossiysk, 2017: receptorul spunea „Safe within 100m” la 25 de mile marine distanță** (1.1)
   > „În 2017, la Novorossiysk, peste 20 de nave au primit poziții false, iar receptoarele afișau «sigur în 100 de metri». Problema nu e doar atacul. E că echipamentul spune că totul e în regulă.”
   Sursă: [MARAD 2017-006](https://www.maritime.dot.gov/msci/2017-006-global-gps-disruption), [Inside GNSS](https://insidegnss.com/reports-of-mass-gps-spoofing-attack-in-the-black-sea-strengthen-calls-for-pnt-backup/).

2. **FIR București, printre primele cinci-șase FIR-uri afectate în lista EASA din această săptămână** (2.1, 2.2, 1.5)
   > „Săptămâna aceasta, EASA pune regiunea de zbor București pe locul 6 în lista ei de regiuni afectate de bruiaj și spoofing GNSS. Șeful Statului Major spune că se întâmplă «în mare parte săptămânal». Asta e zona clienților noștri.”
   Sursă: [EASA](https://www.easa.europa.eu/en/domains/air-operations/global-navigation-satellite-system-outages-and-alterations) (refaceți captura duminică), [Newsweek România](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania).

3. **Viasat KA-SAT, 2022: 5.800 de turbine Enercon fără monitorizare** (4.1)
   > „Pe 24 februarie 2022, un atac asupra unei rețele de satelit a lăsat 5.800 de turbine eoliene din Germania fără monitorizare de la distanță. Turbinele au mers mai departe, dar operatorul nu mai știa ce se întâmplă. De aceea o sursă care tace e la noi «necunoscut», nu verde, iar cutia de teren trimite pe o altă constelație.”
   Sursă: [Viasat](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/), [Power Technology](https://www.power-technology.com/news/enercon-turbine-disruption/).

4. **Polonia, decembrie 2025: peste 30 de parcuri eoliene și solare atacate** (4.2)
   > „Acum 11 luni, în Polonia, peste 30 de parcuri eoliene și solare au pierdut legătura cu operatorul rețelei într-o singură dimineață. Curentul a continuat să fie produs, dar nimeni nu le mai putea vedea. Parcul nostru din Dobrogea e același tip de loc.”
   Sursă: [CERT Polska](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/).

5. **Chiar și sistemele UE au căderi: EGNOS (octombrie 2025) și OSNMA (6 octombrie și 24 noiembrie 2026)** (7.2, 7.4)
   > „În octombrie 2025, EGNOS a fost oprit patru zile pentru aviație și navigația maritimă. Pe 24 noiembrie, acum trei zile, autentificarea Galileo a fost oprită planificat. Un sistem care tratează lipsa dovezii ca «în regulă» ar fi arătat verde. TrueSignal arată «necunoscut».”
   Sursă: [EGNOS SN 35](https://egnos.gsc-europa.eu/documents/egnos-service-notice-35-egnos-service-fully-recovered), [GSC NAGU](https://www.gsc-europa.eu/system-status/user-notifications-archived).

**Rezervă, pentru întrebarea „de ce acum” sau pentru uz dublu:** drona cu explozibil de la Neptun Deep, din 20 august 2026 (6.1).
Spunem clar că nu detectăm drone: „Infrastructura offshore a României e deja țintă. Noi ne asigurăm că datele pe care se ia
decizia acolo sunt de încredere.” Sursă: [AGERPRES](https://agerpres.ro/english/2026/08/20/marine-drone-destroyed-in-area-of-neptun-deep-platform---defmin-miruta--1586456).

**Pentru întrebarea „ce nu vedeți”:** studiul din Golful Gdańsk (1.9). Falsificarea doar a GPS, cu bruierea Galileo, nu
poate fi „prinsă” de OSNMA. Noi raportăm atunci `unknown` pe Galileo, nu `alert`. La pilot, adăugăm comparația dintre
pozițiile GPS și Galileo.

---

## Ce nu putem spune

| Afirmația care circulă | De ce nu o spunem | Ce spunem în loc |
| --- | --- | --- |
| „Rusia a bruiat avionul Ursulei von der Leyen.” | Datele ADS-B arată semnal bun. Guvernul bulgar a spus pe 4.09.2025 că nu are dovezi, apoi premierul a lăsat întrebarea deschisă ([Flightradar24](https://www.flightradar24.com/blog/aviation-explainer-series/ursula-von-der-leyen-gps-jamming/)). | Nu folosim cazul. Cel mult ca exemplu de „afirmație înaintea datelor”. |
| „Coliziunea din Ormuz (Front Eagle – Adalynn) a fost cauzată de bruiaj.” | Cauza oficială e „eroare de navigație” ([GPS World](https://www.gpsworld.com/gnss-jamming-widespread-in-strait-of-hormuz-ships-collide/), [gCaptain](https://gcaptain.com/gps-jamming-in-strait-of-hormuz-raises-maritime-safety-concerns-after-tanker-collision/)). | „O coliziune într-o zonă cu circa 1.000 de nave bruiate pe zi; legătura nu e stabilită oficial.” |
| „MSC Antonia a eșuat din cauza spoofing-ului (confirmat).” | E concluzia firmelor de analiză. MSC nu a confirmat ([Inside GNSS](https://insidegnss.com/msc-antonia-grounding-in-the-red-sea-attributed-to-suspected-gps-spoofing/)). | „Spoofing suspectat de Windward și Pole Star.” |
| „Iranul a atras Stena Impero (2019) prin spoofing.” | Doar o analiză AIS și surse anonime. Nicio concluzie oficială ([RNT, care preia presa britanică](https://rntfnd.org/2019/07/24/mi-6-probe-if-seized-british-tanker-was-given-spoofed-iran-coordinates-by-russian-spies-the-register/); [Lloyd's List](https://www.lloydslist.com/LL1128820/Seized-UK-tanker-likely-spoofed-by-Iran) [doar în căutare]). | Nu folosim cazul. |
| „O navă a lovit o mină la Sulina (Kafkametler, 2023).” | Turcia, Ucraina și armatorul neagă contactul cu mina ([Maritime Executive](https://maritime-executive.com/article/turkey-and-ukraine-deny-reports-of-mine-strike-on-cargo-ship-off-romania)). | „122 de mine în derivă găsite de la începutul războiului” (gen. Vlad) și dragorul avariat în 2022. |
| „Atacul Viasat a vizat turbinele eoliene” sau „a afectat rețeaua electrică.” | Turbinele au fost pagube colaterale. Au produs în continuare, iar BSI nu se aștepta la efecte asupra rețelei ([Power Technology](https://www.power-technology.com/news/enercon-turbine-disruption/)). | „Au pierdut monitorizarea și controlul de la distanță.” |
| „Hackerii au încercat să otrăvească apa din Oldsmar (2021).” | Fostul city manager spune că a fost o greșeală a unui angajat, iar FBI nu a găsit acces din afară. FBI nu a confirmat public ([Industrial Cyber](https://industrialcyber.co/news/oldsmar-water-treatment-plant-incident-allegedly-caused-by-human-error-not-remote-access-cybersecurity-breach/)). | Nu folosim cazul. |
| „Imagini Copernicus sau Sentinel au fost falsificate într-un atac.” | Nu am găsit niciun caz documentat. Cazurile reale privesc imagini comerciale sau militare (MH17, Iran 2026). | „Arătăm că o modificare a unui produs Copernicus ar fi detectată” (aliniat cu [jury.md](../jury.md), secțiunea 4). |
| „Un cablu sau o conductă din Marea Neagră a fost sabotată.” | Nu am găsit niciun incident documentat în 2024–2026. Există doar avertismente (gen. Vlad) și noua misiune MCM. | „Amenințarea e numită oficial, iar statele au extins protecția în iulie 2026.” |
| „Căderea Galileo din 2019 a fost un atac.” | DLR vorbește de un defect al echipamentelor de la sol ([DLR](https://www.dlr.de/en/latest/news/2019/03/20190719_european-galileo-satellite-navigation-systems-resumes-initial-services)). | „Defect la sol, șase zile fără serviciu.” |
| „Drona de la Neptun Deep era rusească.” | Comunicatul MApN spune doar că partea ucraineană a confirmat că nu e a ei ([AGERPRES](https://agerpres.ro/english/2026/08/20/marine-drone-destroyed-in-area-of-neptun-deep-platform---defmin-miruta--1586456)). Unele titluri spun „rusească”, dar nu am găsit o atribuire oficială. | „O dronă cu explozibil, despre care Ucraina a confirmat că nu e a ei.” |
| „Interferența afectează zilnic sute de avioane și nave în România.” | Vine dintr-un articol secundar (Bursa) [doar în căutare]. Sursele citite spun „în mare parte săptămânal” (gen. Vlad, 2025), „aproape zilnic” pentru navele de la est de Constanța în primăvara 2025 (Spire) și 231 de zboruri într-o lună (OPSGROUP, 2024). | Citez exact una dintre ele, cu data. |
| „C4ADS a găsit 9.883 de atacuri.” | Sunt „cazuri suspecte” găsite în AIS ([C4ADS](https://c4ads.org/reports/above-us-only-stars/)). | „9.883 de cazuri suspecte, 1.311 nave.” |
| „Industroyer a provocat pana de la Kiev” (spus ca fapt din 2017). | În 2017, ESET scria că legătura nu e încă confirmată ([ESET](https://www.welivesecurity.com/2017/06/12/industroyer-biggest-threat-industrial-control-systems-since-stuxnet/)). | „Atacul din 2016, legat ulterior de Industroyer.” |
| „Spoofing-ul din Shanghai a fost făcut de statul chinez.” | Autor neidentificat ([Inside GNSS](https://insidegnss.com/sinister-spoofing-in-shanghai/)). | „Autor necunoscut, tehnică sofisticată.” |
| „OSNMA oprește spoofing-ul.” | OSNMA autentifică datele de navigație, nu semnalul. Nu prinde retransmiterea cu întârziere mică și nu spune nimic când Galileo e bruiat (1.9). | „OSNMA e o verificare necesară, nu suficientă.” |
| Cifrele UK (7,6 miliarde de lire pe 7 zile) puse ca „cifre pentru România”. | Studiul e pentru Marea Britanie ([GOV.UK](https://www.gov.uk/government/publications/report-the-economic-impact-on-the-uk-of-a-disruption-to-gnss/the-economic-impact-on-the-uk-of-a-disruption-to-gnss-executive-summary)). | „În Marea Britanie, o zi fără GNSS e estimată la 1,4 miliarde de lire.” |

---

## Ce nu am putut verifica

- **MIT Technology Review** (Shanghai) a cerut o verificare de browser. Am folosit Inside GNSS în loc.
- **Prezentarea ROMATSA** de la atelierul ICAO EUR/NAT–MID 2025 a dat HTTP 403. Ar fi sursa oficială românească pentru aviație și **merită căutată de om**.
- **Comunicatul Consiliului UE** din 10.05.2022 (atribuirea Viasat) și **raportul OPSGROUP** din 2024 nu au fost deschise. Folosim surse secundare, marcate.
- **Stuxnet, bucla de 21 de secunde:** Foreign Policy nu a afișat textul. Detaliul rămâne [doar în căutare].
- **Efectul furtunii din mai 2024 asupra EGNOS:** singura sursă găsită e marcată „EU Proprietary Information”. Nu am folosit-o.
- **PDF-ul EGNOS Service Notice 29** nu a avut text extractibil. Nu am găsit niciun Service Notice EGNOS despre bruiaj în estul Europei.
- **Niciun incident documentat** cu cabluri sau conducte submarine românești și niciun caz de imagine Copernicus falsificată.
