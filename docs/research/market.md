# TrueSignal: piața, reglementările și finanțarea

Research făcut vineri, 27 noiembrie 2026, pentru business case, relevanță și întrebări probabile. Conține doar informații publice. Nimic despre detalii militare sensibile.

**Cum citești sursele**
- Un link simplu: pagina a fost deschisă și cifra citită acolo.
- **[doar în căutare]**: cifra apare în rezumatul motorului de căutare; pagina nu a fost deschisă. Tratează ca neverificată și nu o pune pe slide fără să o deschizi.
- **[ipoteză]**: calcul sau presupunere a noastră. Nu e fapt.
- **[inferență]**: concluzia noastră din sursele citate.

## 0. Pe scurt: cele mai importante date

| # | Fapt | Sursă |
| --- | --- | --- |
| 1 | În T3 2026, bruiajul GPS a atins 124.235 de nave distincte; Marea Neagră a avut 30% din bruiajul observat de Windward în lume. | [Windward, 1 noiembrie 2026](https://windward.ai/blog/gps-jamming-in-contested-waters-demands-an-all-source-operational-picture/) |
| 2 | România cere, într-o achiziție nouă de nave de patrulare costieră, poziționare autentificată Galileo OSNMA, după un pilot în Marea Neagră cu Frontex, EUSPA și Poliția de Frontieră. | [EUSPA, 28 mai 2026](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning) |
| 3 | NIS2 în România: avertizare timpurie în 24 h, raportare în 72 h, raport final în cel mult o lună; amenzi pentru entitățile esențiale de până la 10 milioane de euro sau 2% din cifra de afaceri mondială. | [OUG 155/2024, forma consolidată](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 15 și 60 |
| 4 | O entitate identificată drept critică (CER) este automat entitate esențială NIS2, indiferent de mărime. | [OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 5 alin. (1) lit. c) |
| 5 | IMCA: mai multe sisteme de referință bazate pe GNSS nu dau redundanță reală dacă semnalul e compromis; recomandă verificarea încrucișată cu surse independente. | [IMCA IN 1730, 29 aprilie 2026](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/) |

## 1. Infrastructura țintă, concret

### 1.1 Portul Constanța

**Trafic**
- 2025: **67 milioane de tone**, față de 77,5 milioane în 2024 și 92,6 milioane în recordul din 2023. Cerealele au scăzut la 18,3 milioane de tone (26,9 în 2024, 36 în 2023). Sursa citează datele Administrației Porturilor Maritime Constanța prin ZF ([USM, 13 iulie 2026](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/)).
- 2026, până la sfârșitul lui octombrie: **59 milioane de tone**, +3,5% față de anul trecut; cereale 18,5 milioane de tone, +17,1% ([Baird Maritime / Reuters, 19 noiembrie 2026](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).
- Capacitate operațională potențială: peste 100 de milioane de tone pe an. Constanța e cel mai mare port de la Marea Neagră și al șaptelea ca trafic din UE ([trade.gov, iunie 2026](https://www.trade.gov/country-commercial-guides/romania-port-infrastructure)).
- Containere: INS dă 847.000 TEU pentru **toate** porturile maritime românești în 2025 [doar în căutare] ([informat.ro](https://informat.ro/en/economy/maritime-and-inland-waterway-transport-in-2025-key-data-115691)). Nu am găsit o cifră oficială de TEU doar pentru Constanța în 2025.
- **Atenție:** seriile diferă între surse. Eurostat dă pentru Constanța valori mai mici (doar transport maritim). În pitch folosim cifra APM (67 Mt) și spunem sursa.

**Terminale și operatori (exemple, nu listă completă)**

| Operator | Ce face | Venit 2025 | Sursă |
| --- | --- | --- | --- |
| Constanța South Container Terminal (DP World) | containere; capacitate de circa 1.000.000 TEU pe 54 ha | 557,9 mil. lei | [USM](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/); capacitatea [doar în căutare] ([DP World](https://dpworld.com/romania/services/facility-overview)) |
| Oil Terminal | produse petroliere | 401 mil. lei | [USM](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/) |
| Comvex | vrac (minereu, cărbune, cereale) | 248 mil. lei | idem |
| SOCEP | containere și mărfuri generale | 213,7 mil. lei | idem |
| ADM România Logistics | cereale | pierdere 1,7 mil. lei | idem |
| COFCO International | terminal de cereale | n/a | [Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port) (foto) |

[inferență] Operatorii mari au venituri de sute de milioane de lei. Sunt întreprinderi mari din sectorul transport, deci entități esențiale NIS2 (secțiunea 3.1).

**VTS și AIS**
- Autoritatea Navală Română operează VTS Constanța în Centrul de Coordonare Maritimă, cu o zonă de 12 mile în jurul centrului; rețeaua AIS funcționează din 2008 și acoperă apele românești ale Mării Negre; datele merg la serverul MARE∑ și apoi la EMSA [doar în căutare] ([ANR](https://portal.rna.ro/english/Pagini/RNA%20Safety%20Security%20and%20Controlling%20Systems.aspx) [link mort la verificare, 27.11]; pagina „Maritime Coordination Centre” dă 404).
- Pe Dunăre, RORIS folosește AIS și alți senzori pentru VTMIS [doar în căutare] (aceeași sursă).

**Rolul pentru Ucraina și NATO (public, general)**
- Din 2022, Constanța e principalul port maritim pentru mărfurile ucrainene ([trade.gov](https://www.trade.gov/country-commercial-guides/romania-port-infrastructure)). În primele 10 luni din 2026, cerealele ucrainene prin Constanța au urcat la 1,65 milioane de tone, de la 321.000 în aceeași perioadă din 2025 ([Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).
- În cele șase săptămâni dinainte de 19 noiembrie 2026, circa 15 nave comerciale au fost lovite în largul României și Bulgariei, mai ales pe ruta spre Canalul Sulina. Constanța nu a fost țintă ([aceeași sursă](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).
- Euronext anunță contracte futures pe grâu și porumb de la Marea Neagră cu livrare fizică în portul Constanța ([aceeași sursă](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).
- Coridoarele Rail-2-Sea (Gdańsk–Constanța) și Via Carpatia sunt prezentate ca proiecte pentru mobilitate militară pe flancul estic [doar în căutare] ([Three Seas](https://3seas.eu/media/news/3si-business-forum-2023-transportation-section), [Atlantic Council](https://www.atlanticcouncil.org/blogs/new-atlanticist/bridging-the-baltic-black-and-adriatic-seas-europe-nato)).

### 1.2 Porturile Dunării (Galați, Brăila, Tulcea, Sulina)

- Toate cifrele de aici sunt **[doar în căutare]** și sursele numără lucruri diferite:
  - APDM Galați: nave fluviale în porturile Dunării maritime, de la 3.124 în 2021 la 1.067 în 2025 ([Știri pe surse](https://www.stiripesurse.ro/shipping-traffic-declines-at-ports-on-the-maritime-danube-navigation-incidents-remain-high_3898394));
  - AFDJ Galați: intrări și ieșiri pe Canalul Sulina, de la 1.823 (2021) la 2.708 (2025) (aceeași sursă);
  - Comisia Dunării: 9,9 milioane de tone prin Canalul Sulina în T1 2025 ([Danube Commission](https://www.danubecommission.org/uploads/doc/2025/Market_observation/en_market_2025_Q1.pdf));
  - în 2026, 50–60 de nave așteaptă la Sulina, iar traficul s-ar fi dublat la circa 400 de nave pe lună ([gmk.center](https://gmk.center/en/news/ukraine-romania-and-the-eu-are-strengthening-logistics-cooperation-in-the-danube-region/), [Marine Link](https://marinelink.com/news/vessels-queue-enter-danube-542566)).
- Verificat: ruta spre Sulina e principala rută de export a Ucrainei și zona unde s-au concentrat loviturile din toamna 2026 ([Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).

### 1.3 Offshore: Neptun Deep, Midia și altele

| Zăcământ | Operator | Cifre | Sursă |
| --- | --- | --- | --- |
| Neptun Deep (Pelican Sud, Domino) | OMV Petrom și Romgaz | 160 km în larg; 10 sonde (4 Pelican Sud, 6 Domino); circa 8 mld. m³/an la platou; investiție de până la 4 mld. euro; primul gaz estimat în 2027 | [OMV, 25 martie 2025](https://www.omv.com/en/media/press-releases/2025/250325-omv-petrom-and-romgaz-spud-the-first-gas-production-well-of-neptun-deep-project) |
| Neptun Deep, rezerve | idem | circa 100 mld. m³ recuperabile | [doar în căutare] ([Offshore Technology](https://www.offshore-technology.com/newsletters/omv-fid-neptun-deep)) |
| Midia Gas Development (Ana, Doina) | Black Sea Oil & Gas | platforma Ana nelocuită, circa 70 m adâncime; 5 sonde; conductă de 126 km până la Corbu; circa 1 mld. m³/an, cam 12% din necesarul României (date 2023) | [doar în căutare] ([Offshore Magazine](https://offshore-mag.com/production/article/14301446/first-maintenance-program-completed-at-black-sea-midia-gas-facilities), [OGJ](https://www.ogj.com/exploration-development/article/14210838/black-sea-oil-gas-installs-topsides-for-ana-drilling-campaign)). Verificat doar: investiție 400 mil. USD, rezerve 320 bcf ([Offshore Technology](https://www.offshore-technology.com/projects/midia-gas-development-project-black-sea/)) |

- Strategia noastră citează deja drona navală distrusă lângă Neptun Alpha în august 2026 ([strategy.md](../strategy.md), secțiunea 1).
- Platformele OMV Petrom din apele de mică adâncime (perimetrul Istria) n-au fost cercetate aici. Numărul lor e de aflat.

### 1.4 Eolian și solar în Dobrogea

- **Fântânele-Cogealac** (județul Constanța): 600 MW, 240 de turbine GE 2,5 MW, cel mai mare parc eolian terestru din România, finalizat în 2012 ([Wikipedia](https://en.wikipedia.org/wiki/F%C3%A2nt%C3%A2nele-Cogealac_Wind_Farm)). Wikipedia dă proprietar CEZ. Activele CEZ din România sunt acum la PPC: PPC a pus în 2025 o baterie de 91 MWh la Fântânele-Vest (105 turbine, 262,5 MW) [doar în căutare] ([economica.net](https://www.economica.net/ppc-pune-o-baterie-de-91-mwh-la-un-parc-eolian-din-dobrogea_961423.html/amp)).
- Capacitate națională la 1 iunie 2025, după Transelectrica: 3.091 MW eolian și 2.427 MW solar în parcuri [doar în căutare] ([Balkan Green Energy News](https://balkangreenenergynews.com/wind-power-takes-lead-in-new-renewables-investment-wave-in-romania)). Separat, România a instalat 2,2 GW solar în 2025 (RPIA), probabil cu prosumatori [doar în căutare] ([pv magazine](https://www.pv-magazine.com/2026/01/14/romania-installs-2-2-gw-of-solar-in-2025/)).
- Dobrogea e principala zonă eoliană a țării; proiecte noi în județele Constanța și Tulcea (de exemplu un parc de 393 MW cu aviz Transelectrica) [doar în căutare] ([Balkan Green Energy News](https://balkangreenenergynews.com/transelectrica-issues-permit-for-393-mw-wind-farm/)).
- Nu am găsit un număr oficial de parcuri pe județ. Registrul ANRE ar fi sursa.

### 1.5 Rețeaua de transport a energiei (Transelectrica)

Toate **[doar în căutare]**:
- Aprilie 2024: două racorduri dublu circuit de 400 kV, circa 55 km, Stupina și Rahman, pentru evacuarea puterii din Dobrogea; 92 mil. lei; Medgidia Sud devine punct de interconexiune cu Bulgaria ([economica.net](https://www.economica.net/?p=737950), [energynomics](https://energynomics.ro/en/?p=194789)).
- Februarie 2025: începe linia de 400 kV Constanța Nord–Medgidia Sud, 134 mil. lei, cel puțin 273 MW în plus pentru evacuarea regenerabilelor din Dobrogea ([energynomics](https://energynomics.ro/en/transelectrica-starts-the-construction-of-the-400-kv-constanta-nord-medgidia-sud-overhead-power-line)).

### 1.6 Cabluri și conducte submarine

- **Coridorul Verde (GECO)**, Azerbaidjan–Georgia–România–Ungaria, verificat ([Balkan Green Energy News, 29 octombrie 2026](https://balkangreenenergynews.com/geco-power-corridor-from-azerbaijan-to-hungary-to-cost-eur-14-3-billion/)):
  - 14,3 mld. euro transportul, plus 7,8 mld. euro capacitate regenerabilă dedicată;
  - trei cabluri HVDC de 525 kV, 1,3 GW fiecare, circa 1.120 km sub Marea Neagră, la adâncimi de până la circa 2.200 m;
  - **aterizare la Constanța Sud**; prima linie țintită pentru 2032, a doua pentru 2036;
  - firma GECO e înregistrată la București; Transelectrica e acționar egal cu AzerEnerji, GSE și MVM.
- Faza de dezvoltare, studiile de fund marin și pregătirea deciziei finale de investiție: [doar în căutare] ([report.az](https://report.az/en/energy/black-sea-green-energy-corridor-project-enters-development-phase)).
- Conducta Midia: 126 km de la platforma Ana la Corbu (secțiunea 1.3).

### 1.7 Infrastructura care susține prezența NATO (doar public, general)

- Baza Mihail Kogălniceanu, lângă Constanța: extindere estimată la 2,5 mld. euro, până în 2030, pentru circa 10.000 de persoane [doar în căutare] ([Romania Insider](https://www.romania-insider.com/society/work-starts-largest-nato-base-romania-2024), [intellinews](https://www.intellinews.com/romania-to-invest-2-5bn-in-black-sea-airbase-with-or-without-us-support-378579/)).
- Analiza Carnegie descrie baza ca principal nod operațional și logistic pe flancul estic [doar în căutare] ([Carnegie, iulie 2026](https://carnegieendowment.org/middle-east/posts/2026/07/how-nato-became-anchored-in-the-black-sea)).
- [inferență] Pentru pitch e suficient: portul, rețeaua electrică și drumurile civile din Dobrogea sunt cele pe care se sprijină și prezența aliată. Nu numim locuri militare și nu discutăm vulnerabilitățile lor.

## 2. Cum depind de GNSS și de datele din satelit

| Domeniu | Dependența | Ce arată sursele | Ce verifică TrueSignal |
| --- | --- | --- | --- |
| AIS și ECDIS | poziția din AIS și ECDIS vine din receptorul GNSS al navei | Spire: pe AIS, nave pe uscat, în cerc sau departe de rute; nave afectate constant la est de Constanța ([Spire](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/), pagina nedeschisă în acest research). IMO MSC.401(95) cere receptoare multi-sistem din 2017; MSC.1/Circ.1575 pentru procesarea datelor PNT [doar în căutare] ([IMO](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.401(95).pdf)) | OSNMA pe receptorul locului, alertă de loc |
| Poziționare dinamică (DP) a navelor offshore | GNSS e intrare principală pentru sistemele de referință ale DP | „Mai multe sisteme de referință bazate pe GNSS nu dau redundanță reală dacă sursa semnalului e compromisă”; recomandă comparații între receptoare, cu INS, cu ECDIS și verificarea timpului 1PPS față de un ceas local ([IMCA IN 1730](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)) | exact ideea verdictului din surse independente |
| Macarale și automatizare în port | RTK/DGNSS pentru utilaje și localizarea containerelor | un studiu vechi: DGPS sub-metric dă 2–5% erori de slot la straddle carriers; poziția se pierde sub macara [doar în căutare] ([Port Technology](https://www.porttechnology.org/wp-content/uploads/2019/05/PT32-24.pdf)); Septentrio vinde GNSS/INS pentru terminale [doar în căutare] ([Septentrio](https://septentrio.com/en/new-era-positioning-technology-terminals)) | alertă de interferență pentru zona terminalului |
| Timpul în rețeaua electrică (PMU, IEC 61850) | ceasurile din stații și PMU-urile iau timpul din GNSS | un receptor GPS de stație sau PMU poate fi păcălit, rezultând sincrofazori greșiți și decizii greșite ale aplicațiilor de protecție [doar în căutare] ([RPI](https://sites.ecse.rpi.edu/~vanfrl/documents/publications/journal/J038_GPSspoofing.pdf)); 1% TVE ≈ 26,5 µs la 60 Hz, 31,8 µs la 50 Hz [doar în căutare] ([ION NAVI](https://navi.ion.org/content/70/3/navi.574)) | verificare OSNMA a sursei de timp; mai târziu, comparația cu ceasul local |
| Telecom (5G TDD) | sincronizare de fază din GNSS | ±1,5 µs față de UTC ca cerință tipică TDD; GPS e sursa principală de fază [doar în căutare] ([GPS.gov CGSIC](https://www.gps.gov/cgsic/meetings/2024/danielson.pdf), [CEPT ECC](https://docdb.cept.org/download/1160)); standard ITU-T G.8271 ([ITU](https://www.itu.int/dms_pubrec/itu-t/rec/g/T-REC-G.8271-202003-I!!TOC-HTM-E.htm)) | aceeași verificare de timp |
| Imagini satelitare | Sentinel-1 pentru poluare și nave; Sentinel-2 pentru stare și pagube | peste 85% din imaginile analizate de EMSA CleanSeaNet vin de la Sentinel-1 [doar în căutare] ([EMSA](https://emsa.europa.eu/csn-menu.html)); ANR a primit o notificare CleanSeaNet pentru o posibilă pată în zona Neptun Deep în 2026 [doar în căutare] ([Greenpeace România](https://www.greenpeace.org/romania/articol/79423/cum-am-identificat-o-posibila-deversare-de-45-km%C2%B2-in-perimetrul-neptun-deep-si-de-ce-autoritatile-au-inchis-cazul-din-birou/)) | proveniența imaginii (COP) |
| Locuri izolate fără GSM | platforma Neptun Deep e la 160 km în larg | ([OMV](https://www.omv.com/en/media/press-releases/2025/250325-omv-petrom-and-romgaz-spud-the-first-gas-production-well-of-neptun-deep-project)) | telemetrie semnată prin Kineis |

**Exemplu concret de cerere:** Poliția de Frontieră a testat în Marea Neagră receptoare cu OSNMA care dau alerte la interferență și cere acum OSNMA în noile nave de patrulare ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning)). Proiectul european RIPTIDE a făcut teste în Marea Neagră în condiții de interferență [doar în căutare] ([GMV](https://www.gmv.com/en/node/9523/printable/print)).

**Costul unei întreruperi (ordin de mărime, alt context):** în Marea Britanie, o întrerupere GNSS de 24 de ore e estimată la 1,424 mld. lire, iar una de 7 zile la circa 7,6 mld. lire ([UK Space Agency / London Economics, 18 octombrie 2023](https://www.gov.uk/government/publications/report-the-economic-impact-on-the-uk-of-a-disruption-to-gnss/the-economic-impact-on-the-uk-of-a-disruption-to-gnss-executive-summary)). În SUA, circa 1 mld. dolari pe zi [doar în căutare] ([NIST/RTI](https://www.nist.gov/news-events/news/2019/10/economic-benefits-global-positioning-system-us-private-sector-study)). Nu există un studiu echivalent pentru România; nu transpunem cifrele.

## 3. Reglementări

### 3.1 NIS2: OUG 155/2024, aprobată și modificată prin Legea 124/2025

Text citit în [forma consolidată de pe legislatie.just.ro](https://legislatie.just.ro/Public/DetaliiDocument/293121).

- **Cine e entitate esențială (art. 5):**
  - indiferent de mărime: administrația publică centrală, entitățile identificate de DNSC (art. 9), **entitățile critice după legea CER**, furnizorii DNS, prestatorii calificați de servicii de încredere, registrele TLD;
  - **întreprinderile mari din sectoarele din anexa 1** (energia și transportul sunt acolo; vezi [Clifford Chance](https://www.cliffordchance.com/briefings/2025/12/navigating-nis2-cybersecurity-compliance-obligations-for-romanian-companies.html));
  - întreprinderile mijlocii care sunt furnizori de comunicații electronice sau de servicii de securitate gestionate.
  - Celelalte mari și mijlocii din anexele 1 și 2 sunt entități importante (art. 6).
- **Obligații (art. 11):** măsuri tehnice, operaționale și organizatorice proporționale cu riscul; protecție logică și fizică, „inclusiv prin **jurnalizarea și asigurarea trasabilității** tuturor activităților” (alin. 4); audit de securitate cu periodicitatea stabilită de DNSC (alin. 5); lista activelor și a riscurilor la cererea DNSC (alin. 7); securitatea lanțului de aprovizionare (alin. 8). Autoevaluare anuală a nivelului de maturitate a măsurilor, transmisă la DNSC (în textul citit; numărul articolului nu l-am notat).
- **Raportarea incidentelor semnificative către CSIRT-ul național (art. 15 alin. 7):**
  - **24 de ore:** avertizare timpurie, cu indicația dacă incidentul pare cauzat de acțiuni ilicite sau răuvoitoare și dacă poate avea impact transfrontalier;
  - **72 de ore:** raportarea incidentului, cu evaluarea inițială a gravității și impactului și indicatorii de compromitere, dacă există;
  - raport intermediar la cerere;
  - **raport final în cel mult o lună** de la raportarea de 72 de ore: descriere detaliată, tipul de amenințare sau cauza, măsurile de atenuare, impactul transfrontalier;
  - în plus, **6 ore** de la orice informație care arată un impact transfrontalier (art. 15 alin. 3). Raportarea se face prin platforma PNRISC.
- **Sancțiuni (art. 60 alin. 2):**
  - entități esențiale: de la 10.000 lei la **10 milioane de euro sau 2%** din cifra de afaceri anuală mondială, valoarea mai mare;
  - entități importante: de la 5.000 lei la 7 milioane de euro sau 1,4%;
  - pentru alte contravenții, plafoane mai mici (de exemplu până la 500.000 lei pentru esențiale).
- Prima amendă anunțată de DNSC: 50.000 lei pentru o notificare întârziată [doar în căutare] ([economica.net](https://www.economica.net/?p=981357)).

**Ce dovadă ar cere și cum se potrivește TrueSignal [inferență]**

| Cerință | Ce ar cere un auditor | Ce dă TrueSignal |
| --- | --- | --- |
| art. 11 alin. 4, jurnalizare și trasabilitate | jurnal cu ce s-a verificat, când și cu ce rezultat | fiecare verdict cu dovada lui: hash, HMAC, contor, produs Copernicus, sateliți OSNMA |
| art. 11 alin. 7, lista riscurilor | riscurile identificate și tratate | dependența de GNSS, imagini și senzori apare ca risc cu monitorizare |
| art. 15, 24 h / 72 h / o lună | ora la care s-a aflat de incident, evaluarea inițială, cauza, măsurile | fișa verdictului ca **ciornă** pentru avertizarea timpurie și raport; ora primei alerte |
| art. 11 alin. 8, lanțul de aprovizionare | dovada că datele de la furnizori externi (GNSS, imagini) sunt verificate | proveniența Copernicus și OSNMA |

Nu spunem „conformitate NIS2”. Spunem „dovezi pentru audit și ciorne pentru raportare”.

### 3.2 CER: Legea 294/2024

- Transpune Directiva (UE) 2022/2557. Termen de identificare a entităților critice: **17 iulie 2026**, de către CNCPIC, cu autoritățile sectoriale ([DLA Piper, 16 iulie 2026](https://www.dlapiper.com/en/insights/publications/2026/07/deadline-approaching-for-identification-of-critical-entities-in-romania)).
- **11 sectoare**, printre care energia, transportul, infrastructura digitală și **spațiul** (aceeași sursă).
- Obligații: evaluarea riscurilor, măsuri de reziliență, ofițer de legătură, notificarea incidentelor; verificări de personal la cerere (aceeași sursă).
- Amenzi mici: 10.000–30.000 lei pentru lipsa evaluării, a măsurilor, a planului, a ofițerului de legătură sau a notificării (aceeași sursă). **Dar** entitatea critică e automat esențială NIS2 ([OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 5 alin. 1 lit. c), deci intră și sub amenzile NIS2.
- Directiva, citită pe [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022L2557):
  - art. 13: măsuri pentru prevenire, protecție fizică (inclusiv „perimeter monitoring tools”), răspuns cu proceduri și „alert routines”, recuperare și continuitate, exerciții; plan de reziliență;
  - art. 15: **notificare inițială în cel mult 24 de ore**, raport detaliat în cel mult o lună.
- Termenele exacte din legea românească (evaluarea riscului, planul) nu le-am citit în text: de verificat pe legislatie.just.ro.

**Potrivirea [inferență]:** exercițiul de criză și planul de răspuns ([response-plan.md](../response-plan.md)) se potrivesc cu art. 13 (rutine de alertă, exerciții, recuperare). Senzorul acoperit sau mutat e un caz de monitorizare a perimetrului.

### 3.3 IMO și autoritățile navale: reziliența PNT

- IMO MSC.401(95), standarde pentru receptoare multi-sistem, pentru echipamentele instalate după 31 decembrie 2017; MSC.1/Circ.1575, principii pentru procesarea datelor PNT la bord [doar în căutare] ([IMO MSC.401(95)](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.401(95).pdf), [IMO MSC.1/Circ.1575](https://wwwcdn.imo.org/localresources/en/OurWork/Safety/Documents/IMO%20Documents%20related%20to/MSC.1-Circ.1575.pdf)).
- Martie 2025: declarație comună ITU, ICAO și IMO despre bruiaj, cu cererea ca statele să avertizeze navigatorii despre zonele și perioadele afectate [doar în căutare] ([IALA](https://www.iala.int/e-bulletin/itu-icao-imo-joint-statement/)).
- Iunie 2025: IMO Circular Letter 5037, despre interferența GNSS și AIS în apele europene [doar în căutare] ([Marine Department Hong Kong](https://www.mardep.gov.hk/filemanager/en/share/faq/pdf/gss250709.pdf)).
- Marea Britanie, MGN 719: proceduri de detecție și răspuns, verificarea navigației prin mijloace independente [doar în căutare] ([gov.uk](https://www.gov.uk/government/publications/mgn-719-mf-operating-in-gnss-denied-and-degraded-environments/mgn-719-mf-operating-in-gnss-denied-and-degraded-environments)).
- IALA lucrează la un ghid de PNT rezilient [doar în căutare] ([IALA](https://iala-aism.org/meetings/79/c79-10-4-2-draft-new-guideline-on-resilient-pnt)).
- Industria offshore, verificat: IMCA IN 1730 cere detecție, comparații încrucișate, raportarea incidentelor și exerciții ([IMCA](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)).
- Nu am găsit o avertizare oficială ANR sau NAVAREA III despre interferența GNSS.

**Potrivirea [inferență]:** documentele cer detecție, verificare independentă și proceduri. Nu cer un produs anume. TrueSignal e un mijloc de a arăta că operatorul are detecție și procedură.

### 3.4 Strategii UE

- **EU Space Strategy for Security and Defence (martie 2023),** citit pe [pagina Comisiei](https://defence-industry-space.ec.europa.eu/eu-space/eu-space-strategy-security-and-defence_en): un ISAC spațial pentru schimb de bune practici între entități comerciale și publice; extinderea mecanismului de răspuns la amenințări de la Galileo la toate sistemele spațiale UE; servicii cu uz dublu; un pilot de serviciu guvernamental de observare a Pământului în evoluția Copernicus.
- **EU Space Act (propunere din 25 iunie 2025):** cerințe de securitate cibernetică pentru operatorii spațiali, lex specialis față de NIS2 pentru ei [doar în căutare] ([Comisia](https://defence-industry-space.ec.europa.eu/eu-space-act_en), [Skadden](https://www.skadden.com/insights/publications/2025/07/the-eus-new-cybersecurity-law-for-the-space-sector)). Se aplică operatorilor de sateliți, nu clienților noștri.
- **EU Maritime Security Strategy, revizuită în octombrie 2023,** citit pe [pagina Comisiei](https://oceans-and-fisheries.ec.europa.eu/maritime-security/maritime-security-strategy_en): „monitorizarea și protecția infrastructurii maritime critice și a navelor față de amenințări fizice și cibernetice”, exerciții civile și militare, cooperare UE–NATO. Aproximativ 150 de acțiuni; conducte, cabluri, porturi și energie offshore numite explicit [doar în căutare] ([Universidad de Almería](https://www.cde.ual.es/en/eu-council-approves-revised-maritime-safety-strategy-and-action-plan/)). Un raport comun de implementare a apărut pe 3 noiembrie 2026 (pagina Comisiei).
- **Reziliența PNT:**
  - iunie 2025, 13 state membre cer Comisiei acțiuni comune contra bruiajului și falsificării, inclusiv folosirea mai rapidă a serviciilor Galileo anti-spoofing [doar în căutare] ([Consiliul UE](https://data.consilium.europa.eu/doc/document/ST-9188-2025-REV-1/en/pdf), [ESA NAVISP](https://navisp.esa.int/news/article/13%20EU%20Member%20States%20call%20for%20common%20actions%20in%20response%20to%20GNSS%20jamming%20and%20spoofing%20threats));
  - martie 2026, planul de acțiune EASA–EUROCONTROL pentru aviație, cu monitorizare comună și imagine europeană a interferenței [doar în căutare] ([EASA](https://www.easa.europa.eu/newsroom-and-events/press-releases/easa-and-eurocontrol-publish-joint-action-plan-ensure-safe));
  - European Radio Navigation Plan 2023: monitorizarea interferenței și o rețea terestră de distribuție a timpului UTC pentru infrastructura critică [doar în căutare] ([JRC](https://joint-research-centre.ec.europa.eu/scientific-activities/complementary-position-navigation-and-timing_en), [Inside GNSS](https://insidegnss.com/european-radio-navigation-plan-2023-edition-released/)).
- **[inferență]** Aviația are un plan; maritimul și energia nu au încă unul echivalent. Asta e golul în care intră TrueSignal.

## 4. Concurenți și alternative

| Produs | Ce face | Preț public | Ce nu face din ce facem noi |
| --- | --- | --- | --- |
| Septentrio (mosaic-T, AIM+, OSNMA) | receptor de timp cu anti-bruiaj, anti-spoofing și OSNMA | kit de dezvoltare mosaic-T: **1.195 €** fără TVA ([magazin Septentrio](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna)) | nu vede imagini, senzori sau alte locuri; nu dă plan de răspuns. E **sursă** pentru noi, nu concurent |
| u-blox (OSNMA în receptoare) | autentificare OSNMA în receptor | neverificat | idem |
| GPSPatron (GP-Probe, GP-Cloud) | senzori de interferență și spoofing cu platformă cloud; și ca serviciu sau închiriere | doar ofertă la cerere [doar în căutare] ([GPSPatron](https://gpspatron.com/gp-probe-din-l1/), [GPS World](https://www.gpsworld.com/gpspatron-seeks-to-protect-critical-infrastructure/)) | doar GNSS; nu imagini, telemetrie de teren sau plauzibilitate |
| Safran (SecureSync, BroadShield) | servere de timp pentru utilități, cu detecție de bruiaj și spoofing | nepublic [doar în căutare] ([Safran](https://safran-navigation-timing.com/orolia-improves-spectracom-securesync-gps-threat-mitigation-through-partnership-with-talen-x)) | doar timp; nu porturi, imagini sau senzori |
| VIAVI (SecurePNT 6200, SecureTime) | ceas de timp cu surse LEO și GEO și detecție de spoofing | nepublic [doar în căutare] ([Inside GNSS](https://insidegnss.com/viavi-announces-solution-for-resilient-positioning-navigation-and-timing-for-critical-infrastructure/)) | idem |
| Spirent | cadru de testare a rezilienței PNT, „PNT Health Check” | nepublic [doar în căutare] ([Spirent](https://www.spirent.com/solutions/positioning-navigation-and-timing-pnt-resiliency-in-critical-national-infrastructure-cni)) | testare, nu monitorizare continuă |
| GMV SRX-10i, Rohde & Schwarz NESTOR | rețele de senzori de interferență, rapoarte | nepublic [doar în căutare] ([GMV](https://www.gmv.com/en/products/aeronautics/srx-10i), [R&S](https://www.rohde-schwarz.com/au/_56279-1666560.html)) | doar GNSS |
| infiniDome GPSdome | antenă anti-bruiaj pentru drone și vehicule | ofertă la cerere [doar în căutare] ([GPS World](https://www.gpsworld.com/infinidome-releases-gpsdome-2-dual-band-anti-jamming-technology/)) | protejează receptorul, nu verifică date. „Infiniti” din sarcină nu l-am găsit; probabil infiniDome |
| Spire | detecție de interferență din LEO: istoric CSV L1/L2/L5, colecții dedicate, API pentru aviație | nepublic [doar în căutare] ([Spire](https://spire.com/space-reconnaissance/interference-detection/)) | regional; nu spune nimic despre datele unui loc anume |
| Windward | AI maritim; statistici de bruiaj, deosebește bruiajul de falsificarea AIS | nepublic ([Windward](https://windward.ai/blog/gps-jamming-in-contested-waters-demands-an-all-source-operational-picture/)) | imagine de flotă; nu verifică timpul, imaginile sau senzorii unui terminal |
| HawkEye 360 | detecție și geolocalizare din satelit a surselor de interferență, inclusiv spoofing, la nivel de km | nepublic; orientat spre apărare [doar în căutare] ([GPS World](https://www.gpsworld.com/hawkeye-360-launches-advanced-gnss-interference-detection-capabilities/)) | idem |
| Kpler / MarineTraffic | date AIS | neverificat | n-am găsit un produs dedicat de spoofing |
| EUROCONTROL (EVAIR, Sherlock, rețea ADS-B) | rapoarte de piloți și monitorizare ADS-B a interferenței; în 2024, circa 3.115 rapoarte GNSS, 550 de spoofing [doar în căutare] ([ICAO APAC](https://www.icao.int/sites/default/files/APAC/Meetings/2025/2025%20ICAO%20APAC%20Radio%20Navigation%20Symposium%20%20Radio%20N/4-Setting%20the%20Scene/SP03-ICAO-APAC-GNSS-Vulnerabilities-Threats.pdf), [EUROCONTROL](https://www.eurocontrol.int/tool/sherlock)) | doar aviație |
| Nozomi Networks Vantage (OT) | monitorizare de securitate OT și IoT | **218.880 USD pe 12 luni pentru 5.000 de active** (AWS Marketplace) ([AWS](https://aws.amazon.com/marketplace/pp/prodview-46yxxfomj557m)) | presupune că semnalele din spațiu sunt corecte |
| Claroty xDome, Dragos Platform (OT) | monitorizare OT | doar ofertă privată [doar în căutare] ([AWS Claroty](https://aws.amazon.com/marketplace/pp/prodview-oo4s35ynqwbiq), [AWS Dragos](https://aws.amazon.com/marketplace/pp/prodview-qyydwbbsdieom)) | idem |
| Demonstratorul EUSPA/Frontex | receptoare OSNMA cu alerte pe navele Poliției de Frontieră | program public ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning)) | pe nave guvernamentale; nu imagini sau senzori |
| Satelit IoT (Kineis și alții) | transmisie din locuri fără rețea | neverificat aici | nu am găsit semnătură cap-coadă și verificare de plauzibilitate. Nu am cercetat alți furnizori (Myriota, Astrocast) |

**Ce rămâne al nostru [inferență]:**
1. Nimeni din tabel nu combină GNSS, proveniența imaginilor Copernicus și telemetria de teren într-un verdict **pe loc**.
2. IMCA recomandă exact asta: verificare încrucișată cu surse independente, fiindcă mai multe receptoare GNSS nu sunt redundanță reală.
3. Receptoarele (Septentrio, u-blox) și senzorii (GPSPatron) sunt surse pe care le integrăm.
4. Prețurile publice lipsesc aproape peste tot. Piața se vinde prin oferte. Asta confirmă ciclul lung de achiziție din [strategy.md](../strategy.md), secțiunea 6.

## 5. Dimensiunea pieței și prețuri

### 5.1 Date publice

- **Securitate OT:** MarketsandMarkets, 23,5 mld. USD în 2025, 50,3 mld. în 2030 (CAGR 16,5%) [doar în căutare] ([PR Newswire](https://www.prnewswire.co.uk/news-releases/operational-technology-ot-security-market-worth-50-29-billion-by-2030--exclusive-report-by-marketsandmarkets-302442392.html)). Alte firme dau între 11 și 44 mld. USD. Nu e o cifră solidă.
- **Anti-bruiaj GPS (în special apărare):** 4–5 mld. USD în 2025 după MarketsandMarkets [doar în căutare] ([MarketsandMarkets](https://www.marketsandmarkets.com/Market-Reports/anti-jamming-gps-market-109743417.html)).
- **GNSS în total:** EUSPA estimează venituri globale de circa 260 mld. euro în 2023 și 580 mld. în 2033 [doar în căutare] ([EUSPA Market Report 2024](https://www.euspa.europa.eu/sites/default/files/2024-03/euspa_market_report_2024.pdf)). Nu am găsit cifra segmentului de timp pentru infrastructura critică.
- **Nu folosim cifrele globale în pitch.** Sunt rapoarte comerciale fără metodă publică. Folosim calculul de jos în sus.

### 5.2 Prețuri pentru monitorizarea pe loc (repere)

| Reper | Valoare | Sursă |
| --- | --- | --- |
| Receptor de timp cu OSNMA și anti-spoofing, kit de dezvoltare | 1.195 € | [Septentrio](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna) |
| Monitorizare OT, abonament | 218.880 USD / an / 5.000 de active (≈ 43,8 USD pe activ pe an, calculul nostru) | [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-46yxxfomj557m) |
| Senzor de interferență de cercetare | circa 50.000 €; sub 10.000 € posibil cu o singură bandă | [doar în căutare] (proiectul BeJamDetect, [BSH](https://digitale-bibliothek.bsh.bund.de/viewer/fulltext/191236/9/); pagina cere verificare anti-bot) |
| Monitoare de interferență comerciale | doar la cerere | secțiunea 4 |

Nu am găsit niciun preț public de abonament pe loc pentru monitorizarea GNSS.

### 5.3 Calcul de jos în sus [ipoteză]

**Formula:** `locuri monitorizate × preț anual pe loc` + `cutii de teren × preț pe cutie`.

**Locuri în România (ipoteze, de verificat):**

| Tip | Interval | Cum am ajuns | Ce verificăm |
| --- | --- | --- | --- |
| Terminale și operatori în portul Constanța | 15–30 | 6 operatori mari numiți (secțiunea 1.1) plus alții mai mici | lista APM a operatorilor |
| Porturi și terminale la Dunăre (Galați, Brăila, Tulcea, Sulina) | 5–15 | 4 porturi, câteva terminale fiecare | APDM, AFDJ |
| Platforme și instalații offshore și terminale de coastă | 5–15 | Neptun Deep, Ana, Doina, platformele Istria, stația Corbu | OMV Petrom, BSOG |
| Parcuri eoliene și solare în Dobrogea | 30–60 | circa 3 GW eolian național, majoritatea în Dobrogea; dacă un parc are în medie 50–100 MW, rezultă 30–60 | registrul ANRE |
| Stații Transelectrica și distribuție în Dobrogea | 10–20 | stațiile numite în 1.5 și altele | Transelectrica |
| Aterizarea cablului GECO, după 2032 | 1 | Constanța Sud | GECO |
| **Total** | **66–141** | | |

**Prețul pe loc:** nu există un reper public. Folosim trei valori de calcul, **nu prețuri**: 500, 1.000 și 2.000 € pe lună. De validat în interviurile din [strategy.md](../strategy.md), secțiunea 6.

| Scenariu | Locuri | Preț de calcul | Venit anual din abonamente |
| --- | --- | --- | --- |
| Prudent | 30 (primii clienți) | 6.000 € / an | 180.000 € |
| De bază | 80 | 12.000 € / an | 960.000 € |
| Larg | 140 | 24.000 € / an | 3.360.000 € |

**Coasta UE a Mării Negre** înseamnă România și Bulgaria (Varna, Burgas, parcurile din Dobrogea de Sud). Nu am cercetat locurile din Bulgaria. Ipoteză: între 30% și 60% din numărul României. Scenariul de bază devine circa 104–128 de locuri și circa 1,25–1,54 mil. € pe an.

**Cutia de teren:** costul unui receptor cu OSNMA e cel puțin cel al modulului (kitul de dezvoltare e 1.195 €). Costul modulului Kineis și al carcasei nu l-am găsit. Prețul cutiei rămâne de calculat din lista de piese.

**Cum îl spunem:** „Piața noastră de început e de ordinul a 100 de locuri pe coasta românească. La 1.000 € pe lună pe loc, înseamnă circa 1 milion de euro pe an. Prețul îl validăm în pilot.” Comparația utilă: amenda NIS2 maximă pentru o entitate esențială e 10 milioane de euro sau 2% din cifra de afaceri.

## 6. Finanțare și drum spre piață

| Program | Ce dă | Termen sau stare | Sursă |
| --- | --- | --- | --- |
| Premii CASSINI, local, România | locul 1: 2.000 €; toți câștigătorii: acces rapid la programul „Defender” Techcelerator și la Startup Reaktor | duminică, 29 noiembrie 2026 | [cassini.eu](https://www.cassini.eu/hackathons/romania) |
| Premii CASSINI, competiția europeană | 5.000 €, 3.000 €, 1.000 €; primele 3 echipe primesc 6 luni de mentorat CASSINI | după hackathon | idem |
| CASSINI Business Accelerator | 6 luni, 20 de firme pe serie, voucher de **75.000 €** la final; cere tracțiune comercială dovedită | seria de primăvară se deschide la mijlocul lui ianuarie; acum închis | [CASSINI Accelerator](https://www.cassini.eu/accelerator/) |
| NATO DIANA, cohorta 2027 | 100.000 € contractual; peste 200 de centre de testare; 6 luni din ianuarie 2027 | aplicații închise pe **3 iulie 2026**. Printre provocări: „Operational Resilience in Contested Environments” și „Multidomain Sensing and Advanced Data Processing” | [NATO DIANA, 1 iunie 2026](https://www.diana.nato.int/connect/nato-diana-unveils-six-new-challenges-to-tackle-evolving-defence-and-security-needs.html) |
| ESA BIC | până la 2 ani de incubare și 50.000 € fără cedare de acțiuni | **România nu e în lista țărilor cu ESA BIC** | [ESA](https://commercialisation.esa.int/esa-business-incubation-centres/) |
| ESA Phi-Lab | cofinanțare pentru cercetare cu potențial comercial | nu există Phi-Lab în România; Phi-Lab Olanda e pe „critical PNT infrastructure”, Finlanda pe PNT și GNSS | [ESA Phi-LabNET](https://access.esa.int/about-access/about-scale-up/esa-phi-labnet) |
| Fondul European de Apărare, programul de lucru 2026 | 1 mld. euro; aproape 60 mil. pentru tehnologii disruptive, peste 60 mil. pentru apeluri deschise pentru IMM-uri | depunere până pe 29 septembrie 2026 (închis) | [doar în căutare] ([Comisia](https://defence-industry-space.ec.europa.eu/commission-continues-strengthen-european-collaborative-defence-research-and-development-additional-2025-12-17_en), [FFG](https://www.ffg.at/en/europe/edf/calls/2026)) |
| EUSPA Fundamental Elements | finanțare pentru receptoare și cipuri care folosesc OSNMA, HAS etc. | apelurile 2025 închise; un apel 2026 pentru „PRS Receiver Box” civil | [doar în căutare] ([EUSPA](https://www.euspa.europa.eu/euspace-applications/industry-and-value-chain)) |
| Horizon Europe, apelul EUSPA 2026 | 15 mil. euro; un subiect pentru aplicații spațiale pentru o Europă rezilientă | închis (februarie 2026) | [doar în căutare] ([EUSPA](https://www.euspa.europa.eu/opportunities/horizon-europe)) |
| Programe naționale (ROSA, PNCDI IV) | programul spațial civil național cerut de mediul academic | neclar; n-am găsit un apel deschis | [doar în căutare] ([euronews.ro](https://www.euronews.ro/articole/politehnica-bucuresti-continua-demersul-pentru-programul-spatial-national-in-cadr)) |
| SpaceTech Cluster România | rețea industrială | n/a | |

**Drumul propus [ipoteză]:**
1. Hackathon: premiu, mentorat, acces la „Defender” (Techcelerator).
2. Primele 3–6 luni: pilot cu un terminal și un parc, ca să avem tracțiune.
3. Ianuarie 2027 sau seria următoare: CASSINI Business Accelerator, care cere tracțiune.
4. Apelul DIANA din 2027, dacă se repetă o provocare de tip „Operational Resilience”, cu studiul de caz civil.
5. Apelurile EUSPA și Horizon pentru aplicații, în consorțiu.

## 7. Întrebări probabile

Întrebările sunt inferențe.

**Uz dual** („Care e utilizarea militară concretă și cine o cumpără?”)
- Poliția de Frontieră cere OSNMA în noile nave, după un pilot în Marea Neagră. Statul român cumpără deja poziție autentificată ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning)).
- DIANA 2027 are o provocare „Operational Resilience in Contested Environments”, cu 100.000 € pe echipă ([NATO DIANA](https://www.diana.nato.int/connect/nato-diana-unveils-six-new-challenges-to-tackle-evolving-defence-and-security-needs.html)).
- Strategia spațială UE cere servicii cu uz dublu și un ISAC spațial ([Comisia](https://defence-industry-space.ec.europa.eu/eu-space/eu-space-strategy-security-and-defence_en)).

**Operatorul** („Cine e operatorul și cum intră asta în procedurile lui?”)
- Constanța a avut 67 Mt în 2025 și 59 Mt până în octombrie 2026; operatorii mari au venituri de 200–560 mil. lei ([USM](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/), [Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).
- În toamna 2026, circa 15 nave comerciale lovite în șase săptămâni în largul României și Bulgariei (aceeași sursă).
- CER: entitățile critice identificate până pe 17 iulie 2026 devin automat esențiale NIS2; directiva cere rutine de alertă și exerciții ([DLA Piper](https://www.dlapiper.com/en/insights/publications/2026/07/deadline-approaching-for-identification-of-critical-entities-in-romania), [OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022L2557)).

**Limitele** („Ce detectați, ce nu, și cum evitați alarmele false?”)
- IMCA: mai multe receptoare GNSS nu sunt redundanță reală; poziția stabilă nu dovedește integritatea ([IMCA](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)). Răspunsul nostru: surse independente și `unknown` când lipsesc.
- Spațiul e unul dintre cele 11 sectoare CER în România ([DLA Piper](https://www.dlapiper.com/en/insights/publications/2026/07/deadline-approaching-for-identification-of-critical-entities-in-romania)).
- Aviația are deja un plan european de monitorizare comună a interferenței (martie 2026); maritimul și energia nu [doar în căutare] ([EASA](https://www.easa.europa.eu/newsroom-and-events/press-releases/easa-and-eurocontrol-publish-joint-action-plan-ensure-safe)).

**Încrederea** („De ce ar avea operatorul încredere în verdict?”)
- Raportarea NIS2 are termene fixe: 24 h, 72 h, o lună, 6 h pentru impact transfrontalier. Fișa verdictului e ciorna lor ([OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 15).
- Monitorizarea OT se vinde ca abonament pe active: Nozomi, 218.880 USD pe an pentru 5.000 de active ([AWS](https://aws.amazon.com/marketplace/pp/prodview-46yxxfomj557m)).
- Bruiajul a atins 124.235 de nave în T3 2026 ([Windward](https://windward.ai/blog/gps-jamming-in-contested-waters-demands-an-all-source-operational-picture/)). La volumul ăsta, un verdict opac nu e folosit.

**Hardware** („Ce rulează pe hardware real?”)
- Pasul următor de hardware are preț public: un kit de receptor de timp cu OSNMA și anti-spoofing costă 1.195 € ([Septentrio](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna)).
- Neptun Deep e la 160 km în larg: acolo doar satelitul aduce telemetria ([OMV](https://www.omv.com/en/media/press-releases/2025/250325-omv-petrom-and-romgaz-spud-the-first-gas-production-well-of-neptun-deep-project)).
- IMCA recomandă compararea timpului GNSS (1PPS) cu un ceas local stabil: e verificarea de timp din planul nostru de pilot ([IMCA](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)).

## 8. Recomandări pentru `docs/strategy.md` și pitch

Doar propuneri. `strategy.md` nu a fost modificat.

1. **Clientul țintă: operatorii de terminale din Constanța care sunt entități esențiale NIS2.** Prima frază din secțiunea 2 devine „operatorii de terminale din portul Constanța (containere, petrol, vrac, cereale)”. Energia rămâne al doilea segment.
   *Argument:* mentorii au cerut un client mai clar. Operatorii au nume și venituri publice ([USM](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/)). Ca întreprinderi mari din transport, sunt esențiali după art. 5 alin. (2) din [OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121).

2. **„Ce aducem peste ce există” într-o frază, cu IMCA ca argument.** În secțiunea 4: „Receptoarele cu OSNMA verifică un semnal. Noi verificăm locul: GNSS, imaginea și senzorul, încrucișat, cum cere IMCA.” Adăugăm coloana „preț public” din tabelul din secțiunea 4 de aici.
   *Argument:* răspunde direct la cererea mentorilor, cu o sursă de industrie, nu cu părerea noastră ([IMCA](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)).

3. **Dovada că piața există: achiziția Poliției de Frontieră.** Un rând în secțiunea 2 (uz dublu) și pe slide-ul de relevanță: „România cere deja OSNMA în nave noi.”
   *Argument:* e un caz românesc, de la Marea Neagră, din 2026, cu instituții europene ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning)). Leagă Juror A și Juror B de un fapt, nu de o etichetă.

4. **Actualizăm contextul din secțiunea 1 cu cifre din 2026.** Windward: 30% din bruiajul mondial în T3 2026 e în Marea Neagră. Baird/Reuters: circa 15 nave lovite în șase săptămâni. Spire (2025, nedeschis) trece pe locul doi.
   *Argument:* cifrele noi sunt verificate și mai recente; Spire are încă nota „de verificat de om” ([Windward](https://windward.ai/blog/gps-jamming-in-contested-waters-demands-an-all-source-operational-picture/), [Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).

5. **Termenele NIS2 sunt verificate și pot intra în produs.** În secțiunea 8 („de verificat exact în OUG 155/2024”) punem: 24 h, 72 h, o lună, plus 6 h pentru impact transfrontalier (art. 15). Fișa verdictului arată ora primei alerte și câmpurile avertizării timpurii. Pentru CER: 24 h notificare inițială, o lună raport (art. 15 din directivă).
   *Argument:* „dovezi pentru audit” devine un obiect concret pe care cumpărătorul (CISO) îl recunoaște ([OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), [EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022L2557)).

6. **Dimensiunea pieței: calculul din secțiunea 5.3, cu ipotezele la vedere.** „Circa 100 de locuri pe coasta românească; la o valoare de calcul de 1.000 € pe lună, circa 1 milion de euro pe an; prețul îl validăm în pilot.” Fără cifre globale de piață.
   *Argument:* strategia cere calcul de jos în sus și interzice cifre fără sursă. Rapoartele globale nu au metodă publică.

7. **Drumul după hackathon cu nume și date.** În secțiunile 6 și 10: Techcelerator „Defender” (premiu local), CASSINI Business Accelerator (voucher de 75.000 €, cere tracțiune, seria de primăvară din ianuarie), DIANA (provocarea „Operational Resilience in Contested Environments”, apelul 2027 s-a închis, deci „următorul apel”). Spunem că nu există ESA BIC în România.
   *Argument:* răspunde la Juror E și Juror B (drum românesc) și la Juror A (știm ce provocare DIANA vizăm) ([cassini.eu](https://www.cassini.eu/hackathons/romania), [CASSINI Accelerator](https://www.cassini.eu/accelerator/), [NATO DIANA](https://www.diana.nato.int/connect/nato-diana-unveils-six-new-challenges-to-tackle-evolving-defence-and-security-needs.html), [ESA](https://commercialisation.esa.int/esa-business-incubation-centres/)).

8. **Locurile din demo, concret.** „Parcul eolian din Dobrogea” poate fi descris ca „un parc de tipul Fântânele-Cogealac (600 MW, 240 de turbine)”, fără să spunem că e clientul nostru. Pentru foaia de parcurs: aterizarea cablului GECO la Constanța Sud (2032) și ruta Sulina, unde s-au concentrat atacurile din 2026.
   *Argument:* răspunde la întrebarea deschisă din secțiunea 14 (ce date ale locurilor punem) cu exemple publice, fără date sensibile ([Wikipedia](https://en.wikipedia.org/wiki/F%C3%A2nt%C3%A2nele-Cogealac_Wind_Farm), [Balkan Green Energy News](https://balkangreenenergynews.com/geco-power-corridor-from-azerbaijan-to-hungary-to-cost-eur-14-3-billion/)).

## 9. Ce nu am putut verifica

- **Prețuri de abonament** pentru monitorizarea GNSS pe loc: niciun furnizor nu le publică. Prețul cutiei Kineis nu l-am căutat.
- **Numărul de locuri** (terminale, parcuri, stații, platforme): nicio listă oficială găsită; secțiunea 5.3 e ipoteză.
- **Bulgaria:** nu am cercetat porturile și energia de pe coasta bulgară.
- **Raportul Spire** despre Marea Neagră: pagina nu a fost deschisă nici acum.
- **Pagini blocate:** raportul BSH (verificare anti-bot, nu am ocolit-o), pagina ANR despre Centrul de Coordonare Maritimă (404), PDF-ul OUG 155/2024 de pe upt.ro (a pornit o descărcare; nu am salvat nimic și am citit textul pe legislatie.just.ro).
- **Legea 294/2024** nu am citit-o în text. Am folosit DLA Piper și directiva. Termenele românești pentru evaluarea riscului și planul de reziliență rămân de verificat.
- **IMO:** circularele și declarațiile sunt doar din căutare. Nu am găsit o avertizare ANR sau NAVAREA III despre interferență.
- **Fondul European de Apărare, EUSPA Fundamental Elements, Horizon Europe:** sumele și termenele sunt doar din căutare; subiectele PNT din programul EDF 2026 nu le-am găsit.
- **Kpler/MarineTraffic, u-blox, alți furnizori de satelit IoT:** nu i-am verificat. „Infiniti” din sarcină nu l-am găsit; probabil infiniDome.
- **Numărul de entități înregistrate la DNSC:** nu l-am găsit.
