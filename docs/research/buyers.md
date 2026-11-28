# TrueSignal: cine cumpără

Research făcut sâmbătă, 28 noiembrie 2026. Completează [market.md](market.md) și [incidents.md](incidents.md); nu repetă ce e
acolo. Ce e deja documentat apare doar cu trimitere (de exemplu „incidents.md, 4.1”).

## English summary

**Who buys, in order.** The most likely first buyers are Romanian, regulated and already exposed: **OMV Petrom** (Neptun Deep, 160 km
offshore, a drone strike near the platform in August 2026), **PPC** (owner of the 600 MW Fântânele-Cogealac wind farm since 2024),
**Oil Terminal** (Constanța, state-owned, the same kind of site as the oil terminals hit in Germany and Benelux in 2022),
**Hidroelectrica** (state-owned, Crucea Nord wind farm, buying more wind) and **DP World's Constanța container terminal** (reefers;
the DP World group lost landside operations at Australian ports in 2023).

**The strongest new finding is on the insurance side.** In September 2026 the marine insurer NorthStandard began offering its
members a 15% discount on an anti-jamming and anti-spoofing product as loss prevention. Insurers already pay to reduce GNSS risk.
The same month the London market's Joint War Committee extended its Black Sea listed area to the whole sea. War premiums now add
"hundreds of thousands of dollars" to a seven-day voyage, and a ship sank 13 nm off Constanța on 23 October 2026. The Association of
Average Adjusters says that when an insurer wants to apply a cyber exclusion to a spoofing grounding, it must prove the spoofing was
meant to cause harm. Neither side has trustworthy evidence today. A signed, independent log is exactly that evidence.

**Insurers are a channel, not the first buyer.** No insurer requires such a product (not found). A P&I club or cargo insurer is the
partner who can point its members to us after a pilot. The NorthStandard deal is the template.

**What we could not confirm:** any budget figure for the named buyers; any Romanian insurer's position on GNSS; the NotPetya insured
loss total (the PCS PDF could not be read); the amount of the Merck settlement; a Constanța-specific war premium for autumn 2026.

---

**Cum citești sursele**
- **[citit]**: pagina a fost deschisă în acest research și cifra citită acolo.
- **[căutare]**: informația vine din rezumatul motorului de căutare; pagina nu a fost deschisă. Pentru slide, deschide-o întâi.
- **[inferență]**: concluzia noastră. **neconfirmat**: n-am găsit o sursă.
- Fără nume de persoane: doar companii și roluri.

---

## 1. Victimele reale: incidente în care a pierdut cineva care ar fi putut cumpăra

Tabelul adaugă incidente noi și leagă fiecare de un cumpărător. Cele deja descrise în [incidents.md](incidents.md) au doar trimitere.

**Acoperire:** **D** = direct ce face TrueSignal (GNSS, monitorizare de la distanță, telemetrie semnată); **P** = parțial
(calea Kineis independentă și jurnalul ajută, dar atacul principal e IT sau ransomware, pe care nu îl oprim); **C** = context
(arată riscul și costul, nu e un atac pe care îl detectăm).

| Victimă | An | Tip | Paguba (doar cu sursă) | Acoperire | Unde | Sursă |
| --- | --- | --- | --- | --- | --- | --- |
| Enercon: circa 5.800 de turbine fără monitorizare de la distanță (Viasat KA-SAT) | 2022 | atac pe legătura de satelit a SCADA | Viasat a trimis aproape 30.000 de modemuri de înlocuire; costul pentru Enercon nu e public | D | UE (Germania) | incidents.md, 4.1; [Viasat](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/) [căutare] |
| Deutsche Windtechnik (mentenanță de turbine): controlul de la distanță pentru circa 2.000 de turbine pierdut mai mult de o zi | 2022 (11–12 aprilie) | atac cibernetic „țintit, profesionist” | necunoscută; operațiunile reluate pe 14 aprilie | D (monitorizarea) / P | UE (Germania) | [SecurityWeek](https://www.securityweek.com/german-wind-turbine-firm-discloses-targeted-professional-cyberattack/), cifra de 2.000 din [ITPro](https://www.itpro.com/security/cyber-attacks/367498/russian-affiliates-believed-to-be-behind-cyber-attacks-on-wind) [căutare, sursă secundară] |
| Nordex (producător de turbine): accesul de la distanță la turbine oprit preventiv | 2022 (31 martie) | ransomware (revendicat de Conti) | necunoscută | P | UE (Germania) | [BankInfoSecurity](https://www.bankinfosecurity.com/conti-claims-responsibility-for-nordex-breach-a-18912) [căutare] |
| Peste 30 de parcuri eoliene și solare au pierdut comunicația cu operatorul | 2025 (29 decembrie) | atac pe energie | producția a continuat | D | UE (Polonia) | incidents.md, 4.2 |
| Electrica Group (furnizor și distribuitor de energie, România) | 2024 (9 decembrie) | ransomware Lynx, atribuit de DNSC | necunoscută; SCADA izolat și funcțional, după Ministerul Energiei | P | **România** | [AGERPRES](https://agerpres.ro/economic/2024/12/11/dnsc-atacul-cibernetic-asupra-electrica-a-apartinut-gruparii-lynx-ransomware-expertii-recomanda-util--1401911), [Economedia](https://economedia.ro/atac-cibernetic-la-electrica-compania-precizeaza-ca-nu-sunt-afectate-sistemele-critice-ale-grupului.html) [căutare] |
| Oiltanking și Mabanaft: 11 terminale petroliere germane la capacitate redusă, forță majoră; apoi SEA-Invest/SEA-Tank, Evos: cel puțin 6 terminale la Antwerp, Gent, Amsterdam, Terneuzen | 2022 (29–30 ianuarie) | ransomware (BlackCat, după un raport preliminar citat de Handelsblatt) | necunoscută; încărcături și barje deviate | P | UE (Germania, Benelux) | [S&P Global Platts](https://www.spglobal.com/platts/en/market-insights/latest-news/oil/020322-cyberattack-causes-chaos-at-key-european-oil-terminals), [Security Affairs](https://securityaffairs.com/127493/hacking/oiltanking-gmbh-cyber-attack.html) [căutare] |
| A.P. Møller-Maersk (NotPetya) | 2017 | malware distructiv | 200–300 mil. USD estimat în raportul trimestrial T2 2017 | C | global | [CNBC](https://www.cnbc.com/amp/2017/08/16/maersk-says-notpetya-cyberattack-could-cost-300-million.html), [Computer Weekly](https://www.computerweekly.com/news/450424559/NotPetya-attack-cost-up-to-300m-says-Maersk) [căutare] |
| DP World Australia: operațiunile de uscat oprite în porturile Sydney, Melbourne, Brisbane, Fremantle; 20.000–30.000 de containere blocate, unele perisabile | 2023 (10–20 noiembrie) | intruziune cu furt de date, fără ransomware după companie | necunoscută; doar estimarea „milioane de dolari” a unui think-tank | P | global (același grup operează terminalul de containere din Constanța) | [BleepingComputer](https://www.bleepingcomputer.com/news/security/dp-world-confirms-data-stolen-in-cyberattack-no-ransomware-used/), [Bloomberg Law](https://news.bloomberglaw.com/privacy-and-data-security/dp-world-faces-30-000-container-pileup-after-australia-cyber-hit) [căutare] |
| Portul Nagoya: sistemul unic al celor 5 terminale de containere oprit circa 2 zile | 2023 (4–6 iulie) | ransomware (LockBit 3.0, după autoritatea portuară) | necunoscută | P | global | [Maritime Executive](https://maritime-executive.com/article/ransomware-attack-stops-container-operations-japan-s-nagoya-port), [Dragos](https://www.dragos.com/blog/ot-cybersecurity-breach-disrupts-operations-at-the-port-of-nagoya-japan/) [căutare] |
| Peste 20 de nave cu poziții false lângă Novorossiysk | 2017 | spoofing GNSS | n/a | D | Marea Neagră | incidents.md, 1.1 |
| Nave în apele teritoriale românești, bruiaj „activ și constant” | 2023 | bruiaj GNSS | n/a | D | **România** | incidents.md, 1.4 |
| Nave la est de Constanța, spoofing aproape zilnic | primăvara 2025 | spoofing GNSS | n/a | D | **Marea Neagră** | incidents.md, 1.5 |
| Bruiaj GPS „masiv” în zona portului Constanța, cu 24 h înaintea unei explozii de dronă | 2026 (iunie) | bruiaj GNSS (date OSINT) | n/a | D | **România** | [Antena3](https://www.antena3.ro/actualitate/date-osint-bruiaj-masiv-gps-inregistrat-in-zona-portului-constanta-in-ultimele-24-de-ore-790996.html) [căutare, doar titlul; detaliile neconfirmate] |
| MSC Antonia, eșuare în Marea Roșie | 2025 | spoofing suspectat | rezultatul daunei: negăsit | D | global | incidents.md, 1.7 |
| Khoryv (pavilion Comore): s-a răsturnat și s-a scufundat la circa 13 mile marine de Constanța; un mort, trei dispăruți | 2026 (23 octombrie; o sursă spune 17) | atac cu dronă, după președintele României; neconfirmat independent | nava; rata de risc de război a crescut (secțiunea 2) | C | **România** | [Insurance Business](https://www.insurancebusinessmag.com/uk/news/marine/its-worse-than-the-second-world-war--but-not-everywhere-596604.aspx) [citit], [Kyiv Post](https://www.kyivpost.com/post/88003) [căutare] |
| Neptun Deep: dronă navală cu explozibil distrusă lângă platformă | 2026 (20 august) | fizic | fără pagube; lucrările au continuat | C | **România** | incidents.md, 6.1; [S&P Global](https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/082526-interview-neptun-deep-gas-work-uninterrupted-after-recent-drone-incident-ceo) [căutare] |
| Marfă refrigerată: 30% din daunele pe containere ale unui club P&I în cinci ani, dintre care 7% din monitorizarea slabă a unității frigorifice | 2017–2022 | daune de temperatură | creștere de 270% a daunelor reefer între 2021 și 2022 | D (monitorizarea semnată) | global | [The Swedish Club, 19.10.2022](https://www.swedishclub.com/news/press-release/container-focus-refrigerated-cargo-analysis/) [citit] |
| Lanțul frigorific farmaceutic | anual | abateri de temperatură | circa 35 mld. USD pe an (estimare IQVIA, cu pierderi de produs, înlocuire și analiză) | C | global | [Air Cargo News](https://www.aircargonews.net/?p=1023281), [DHL](https://www.dhl.com/global-en/home/about-us/delivered-magazine/articles/2019/issue-3-2019/latest-cold-chain-iot-data-mining-solutions.html) [căutare; raportul primar IQVIA negăsit] |

**Ce reiese [inferență]:**
1. **Victimele din eolian sunt exact use case-ul 1.** În 2022, trei firme germane din eolian (un producător, un operator de
   mentenanță, o rețea de turbine) au pierdut controlul de la distanță în două luni. Operatorii din Dobrogea au același tip de flotă.
2. **Terminalele petroliere și de containere sunt atacate prin IT**, nu prin GNSS. Acolo vindem calea independentă și jurnalul, nu
   „oprirea atacului”. Partea de GNSS se adaugă la terminalele de la Marea Neagră, unde interferența e documentată.
3. **Nu am găsit nicio victimă din România cu pagube publice** pentru un atac GNSS sau pe telemetrie. Avem expunere documentată
   (bruiaj, drone, nava scufundată) și un atac IT (Electrica), nu o pagubă cifrată.

---

## 2. Asigurătorii și plățile

| Ce | Cine a plătit sau decide | Suma sau efectul (doar cu sursă) | Ce înseamnă pentru noi [inferență] | Sursă |
| --- | --- | --- | --- | --- |
| NotPetya, Merck | ACE American și alți asigurători ai Merck | daună de circa 1,4 mld. USD; instanța din New Jersey a decis că excluderea de război acoperă doar forța armată fizică; înțelegere înaintea pledoariilor la Curtea Supremă din New Jersey, sumă nedezvăluită; data (ianuarie 2024) **neconfirmată** | asigurătorii pierd sau negociază când nu pot dovedi cine și cum a atacat | [SecurityWeek](https://www.securityweek.com/merck-settles-notpetya-insurance-claim-leaving-cyberwar-definition-unresolved/) [căutare]; Infosecurity Magazine a dat 403 |
| NotPetya, Mondelez | Zurich American (polița de proprietate, nu una cyber) | daună „mult peste 100 mil. USD”; înțelegere în 2022, în timpul procesului, sumă nedezvăluită | aceeași dispută despre excluderea de război | [The Record](https://therecord.media/mondelez-and-zurich-reach-settlement-in-notpetya-cyberattack-insurance-suit), [Dark Reading](https://www.darkreading.com/cyberattacks-data-breaches/oreo-giant-mondelez-settles-notpetya-act-of-war-insurance-suit) [căutare] |
| NotPetya, total | piața de asigurări | daune asigurate peste 3 mld. USD (PCS), mai ales din acoperire „tăcută”; paguba totală estimată de Casa Albă la peste 10 mld. USD | **neconfirmat**: PDF-ul PCS nu a putut fi citit | [Verisk PCS](https://www.verisk.com/siteassets/media/pcs/pcs-cyber-catastrophe-notpetyas-tail.pdf), [Wikipedia](https://en.wikipedia.org/wiki/NotPetya) [căutare] |
| Excluderea atacurilor susținute de un stat | Lloyd's | polițele cyber din piața Lloyd's exclud anumite atacuri ale statelor din 2023 (31 martie sau 1 aprilie, după sursă) | atribuirea devine o miză de bani; dovezile tehnice contează | [Dark Reading](https://www.darkreading.com/cyberattacks-data-breaches/oreo-giant-mondelez-settles-notpetya-act-of-war-insurance-suit) [căutare] |
| Zona de risc de război extinsă la toată Marea Neagră | Joint War Committee (sindicate Lloyd's și piața de companii din Londra) | circulara JWLA-035, 16 septembrie 2026; pentru voiajele în apele teritoriale ale țărilor riverane, inclusiv România, nu e nevoie de notificare; primele adaugă „sute de mii de dolari” pe un voiaj de șapte zile | costul riscului în Marea Neagră e acum foarte vizibil pentru armatori și proprietarii mărfii | [gCaptain/Reuters, 18.09.2026](https://gcaptain.com/londons-marine-insurers-widen-black-sea-high-risk-zone-as-shipping-attacks-surge/) [citit]; numărul circularei din [Insurance Business](https://www.insurancebusinessmag.com/uk/news/marine/its-worse-than-the-second-world-war--but-not-everywhere-596604.aspx) [citit] |
| Rata de risc de război | subscriitorii de risc de război pe corp | până la 20% pentru riscul legat de Ucraina (după Lloyd's List); escalele în Marea Neagră: circa 1% din valoarea corpului în ianuarie, de la 0,6–0,8% în decembrie; armatori care refuză ordinele spre porturi românești și bulgare (doi analiști, anonim) | marfa din și spre Constanța devine mai scumpă și mai disputată | [Insurance Business, 09.11.2026](https://www.insurancebusinessmag.com/uk/news/marine/its-worse-than-the-second-world-war--but-not-everywhere-596604.aspx) [citit] |
| Rata pentru Constanța | idem | +0,10–0,25% pentru Constanța, Burgas și porturile turcești (decembrie 2025) | **neconfirmat** pentru toamna 2026 | [UkrAgroConsult](https://ukragroconsult.com/en/news/black-sea-vessel-insurance-costs-reach-record-20-amid-fresh-attacks/) [căutare] |
| Prima de risc de război pe țițeiul din Marea Neagră | piața, raportat de Platts | de la 2 USD/baril (17 iulie) la 3,7 USD/baril (29 iulie), apoi 2,9 USD/baril (30 septembrie); anul nu e clar în rezumat | **neconfirmat** ca an | [S&P Global](https://www.spglobal.com/energy/en/news-research/latest-news/shipping/100126-interview-war-risk-insurance-costs-rise-as-sanctions-complicate-casualty-response) [căutare] |
| Cereale ucrainene: facilități de asigurare | Ascot și Marsh (Lloyd's), apoi facilitatea „Unity”, cu sprijinul guvernului ucrainean | 2022: până la 50 mil. USD pentru marfă și război; noiembrie 2023: 50 mil. USD pentru corp-război și 50 mil. USD P&I pe voiaj (o singură sursă), extinsă în martie 2024 la toată marfa nemilitară | piața construiește produse speciale pentru Marea Neagră; datele de încredere le ușurează | [Marsh](https://www.marsh.com/ie/about/media/ukrainian-grain-insurance-facility-secures-first-placement.html), [Insurance Journal](https://www.insurancejournal.com/news/international/2024/03/01/763042.htm) [căutare] |
| **Un asigurător plătește ca membrii să cumpere detecție de spoofing** | NorthStandard (asigurător maritim global) | 15% reducere la PntGuard (SGM Technology; poziție de rezervă prin Iridium PNT, alertă la interferență), în programul de prevenire a daunelor; 23 septembrie 2026 | **precedentul nostru**: asigurătorul e canal de distribuție și cofinanțator | [Maritime Executive, 23.09.2026](https://maritime-executive.com/corporate/northstandard-partners-with-pntguard-to-help-members-combat-gnss-jamming-and-spoofing) [citit; comunicat de presă al companiei] |
| **Dovada la daune** | Association of Average Adjusters (AAA), lucrare de discuție | o eșuare cauzată de spoofing „ar fi în mod normal acoperită” de polița de corp și mașini; excluderea cyber LMA5403 creează o „zonă gri”; asigurătorul care o invocă trebuie să arate că spoofing-ul a fost folosit „ca mijloc de a produce pagube”, iar asta e „dificil” doar pe baza faptului că a existat spoofing | **cine are jurnalul semnat câștigă disputa**; asigurătorul și armatorul au nevoie de aceleași date | [World Ports Organization, 08.08.2025](https://www.worldports.org/gps-spoofing-and-groundings-are-shipowners-still-covered-asks-the-aaa/) [citit; lucrarea AAA nu a fost deschisă] |
| AIS nu ajunge ca dovadă | firme de analiză și avocați | AIS singur nu poate tranșa un caz de spoofing contestat; imaginile din satelit și alte surse independente au devenit standard la reconstituirea daunelor; nu există încă jurisprudență directă pe bruiaj sau spoofing AIS | exact verificarea noastră cu Sentinel-1 și OSNMA | [Kpler, 27.04.2026](https://www.kpler.com/blog/ais-spoofing-vs-gnss-interference-why-the-distinction-decides-the-claim), [HFW](https://www.hfw.com/insights/going-dark-legal-risks-of-gps-jamming-and-ais-spoofing-charterparties/) [căutare] |
| Ghiduri ale cluburilor P&I | Britannia (octombrie 2024), UK P&I, Shipowners' Club cu UKHO (august 2025), Gard cu Nautical Institute (octombrie 2025) | cer plan de răspuns la întreruperea GNSS în sistemul de management al siguranței, instruirea echipajului; „GNSS nu trebuie folosit ca singură sursă de poziție” (UK P&I) | cerința de „detecție și procedură” vine și de la asigurători | [Britannia](https://britanniapandi.com/wp-content/uploads/2024/10/Navigational-Risks-at-Sea-Jamming-and-Spoofing.pdf), [UK P&I](https://www.ukpandi.com/ja/%E3%83%8B%E3%83%A5%E3%83%BC%E3%82%B9%E3%81%A8%E3%83%AA%E3%82%BD%E3%83%BC%E3%82%B9/%E3%83%8B%E3%83%A5%E3%83%BC%E3%82%B9/article/gnss-disruption-at-sea-what-bridge-teams-need-to-know/), [Admiralty](https://www.admiralty.co.uk/news/jamming-and-spoofing), [Nautical Institute](https://www.nautinst.org/static/8a91b5eb-00c3-4030-84df011502e30aa8/Issue-40-GNSS-disruption.pdf) [căutare] |
| Asigurare cyber pentru regenerabile | GCube (asigurător specializat în regenerabile) | produs cyber care acoperă SCADA, pentru venitul pierdut din atacuri | asigurătorul de energie verde e al doilea canal; **nu am găsit** o cerință de monitorizare ca condiție de acoperire | [PV Tech](https://www.pv-tech.org/replication-of-cyber-attacks-on-energy-sector-a-threat-to-renewables) [căutare] |
| Piața cyber din România | asigurătorii locali | estimare: circa 25 mil. euro prime brute în 2025; cererea +50% după un broker; piața totală: 25,8 mld. lei în 2025 | piață mică; asigurătorii locali nu sunt primul client | [Economica](https://www.economica.net/?p=170410), [Revista Biz](https://www.revistabiz.ro/crestere-cu-peste-50-a-cererii-pentru-asigurarile-cyber-in-2025-ce-reguli-aduc-directivele-europene-dora-si-nis-2/), [Capital](https://www.capital.ro/piata-asigurarilor-din-romania-a-crescut-in-2025-primele-brute-au-depasit-25-miliarde-de-lei.html) [căutare] |

**Ce reiese [inferență]:**
1. **Asigurătorii au trei probleme pe care le rezolvăm cu același jurnal:** nu pot dovedi intenția (AAA), nu au încredere în AIS
   (Kpler, HFW), iar în Marea Neagră riscul se scumpește lună de lună (JWC).
2. **Asigurătorul nu ne cumpără, ne recomandă.** Modelul NorthStandard–PntGuard: reducere pentru membri, fără cerință obligatorie.
3. **Nu am găsit niciun asigurător care să ceară** monitorizare GNSS sau telemetrie semnată ca condiție de acoperire.

---

## 3. Presiunea de reglementare: doar ce lipsea

NIS2 (OUG 155/2024), CER (Legea 294/2024), IMCA IN 1730 și planul EASA–EUROCONTROL sunt în [market.md](market.md), secțiunea 3.

| Ce | Ce cere sau arată | Pentru cine | Sursă |
| --- | --- | --- | --- |
| Poliția de Frontieră: licitație pentru nave noi de patrulare costieră | navele trebuie să aibă aceeași capacitate de poziție autentificată Galileo testată în pilotul Frontex din august–septembrie 2025 (TED 329952-2026) | statul român, ca prim cumpărător de OSNMA în Marea Neagră | [Frontex, 27.05.2026](https://www.frontex.europa.eu/media-centre/news/news-release/frontex-pilot-brings-authenticated-satellite-tracking-to-black-sea-patrols-UY1Mma) [citit]; valoarea estimată de 114,6 mil. lei vine dintr-un agregator, [BidsFactory](https://bidsfactory.com/en/tenders/default-lot-ted-dde4878e96fb0b33) [căutare, neconfirmat] |
| Consiliul UE, notă din decembrie 2025 | răspunsul UE la bruiaj a rămas la „măsuri defensive individuale”; cere un sistem central de monitorizare și avertizare timpurie; **maritimul nu are ghid operațional** pentru incidente de bruiaj și spoofing | toți; argument pentru rețeaua de senzori | [Consiliul UE, ST-15986-2025](https://data.consilium.europa.eu/doc/document/ST-15986-2025-INIT/en/pdf) [căutare] |
| IMO, MSC.1/Circ.1644 și declarația comună ITU–ICAO–IMO | statele să reducă interferența și să avertizeze navigatorii; mecanisme de raportare a interferenței | armatori, autorități | [Professional Mariner](https://professionalmariner.com/gps-jamming-grave-concern-to-shipping-imo-says/), [IALA](https://www.iala.int/?p=92863) [căutare] |
| Ministerul Energiei: CSIRT pentru energie (CRISCE) | ordonanță de urgență cerută după atacul Electrica | operatorii de energie | [Economedia](https://economedia.ro/atac-cibernetic-la-electrica-compania-precizeaza-ca-nu-sunt-afectate-sistemele-critice-ale-grupului.html) [căutare]; adoptarea **neconfirmată** |
| Ordinele DNSC 1 și 2/2025 | detaliile de aplicare NIS2 (guvernanță, acces, risc, continuitate) | entitățile esențiale și importante | [Revista Biz](https://www.revistabiz.ro/crestere-cu-peste-50-a-cererii-pentru-asigurarile-cyber-in-2025-ce-reguli-aduc-directivele-europene-dora-si-nis-2/) [căutare] |
| Eolianul offshore românesc | Legea 121/2024; trei zone de circa 3,1 GW propuse în august 2026; licitația nu a avut loc încă | operatorii offshore viitori (după 2030) | [Romania Insider](https://www.romania-insider.com/romania-offshore-wind-black-sea-august-2026) [căutare] |
| Excluderile cyber din polițele maritime | LMA5403 lasă o „zonă gri”; acoperirea se poate cumpăra înapoi cu primă suplimentară | armatori | secțiunea 2 |

**Ce nu am găsit:** o cerință legală explicită de timp GNSS autentificat în energie sau telecom în România; o avertizare ANR
sau NAVAREA III despre interferență (la fel ca în market.md); o condiție de asigurare care să ceară monitorizare GNSS.

---

## 4. Cumpărătorii pe nume

**Bugetul:** niciunul nu își publică bugetul de securitate OT. Unde scriem o cifră, e veniturile sau investiția firmei, nu bugetul
pentru noi. **Rolurile care decid** sunt ipoteze din fișele din [business-design.md](../business-design.md), secțiunea 2.

### 4.1 România

| Cumpărător | De ce ar cumpăra (fapte) | Cine decide [ipoteză] | Buget | Cum ajungem | Sursă |
| --- | --- | --- | --- | --- | --- |
| **OMV Petrom** (Neptun Deep cu Romgaz; operațiuni pe uscat) | Neptun Deep la 160 km în larg (market.md, 1.3); platforma instalată în iulie 2026, primul gaz în 2027; drona din august 2026; compania spune că face „monitorizarea, detecția și sprijinul la intervenție”, cu autoritățile | securitatea grupului și OT; HSE și integritatea activelor | investiție de până la 4 mld. euro în Neptun Deep (market.md); bugetul de securitate: necunoscut | anunțurile publice de cerere de interes pentru Neptun Deep | [omvpetrom.com](https://www.omvpetrom.com/downloads/2026/05/6173240e-d779-fdbe-f36f-f7c78ea0406d/EOI%20Technical%20services%20Neptun%20Deep.pdf) [căutare]; [ZF, octombrie 2026](https://www.zf.ro/burse-fonduri-mutuale/cine-protejeaza-neptun-deep-in-marea-neagra-omv-petrom-spune-ca-se-ocupa-de-monitorizare-detectie-si-sprijin-la-interventie-iar-responsabilitatile-cu-autoritatile-sunt-impartite-clar-potrivit-legii-23251799) [căutare] |
| **PPC** (Grecia), activele din România | a preluat în 2024 parcul Fântânele-Cogealac, 600 MW, cel mai mare parc eolian terestru din Europa, plus alte parcuri (84 MW de la Lukoil) | managementul activelor și securitatea OT a grupului | necunoscut | contact direct cu PPC România; Dobrogea e zona cu interferență documentată | [Romania Insider](https://www.romania-insider.com/business/ppc-permit-onshore-wind-farm-takeover-romania-oct-2024), [Balkan Green Energy News](https://balkangreenenergynews.com/greeces-ppc-doubles-portfolio-in-romania-with-acquisition/) [căutare] |
| **Oil Terminal** (Constanța, companie de stat, listată la BVB) | cel mai mare terminal petrolier național; venit 401 mil. lei în 2025 (market.md); același tip de loc ca terminalele Oiltanking și SEA-Invest atacate în 2022; contracte de 130 mil. lei pentru 2026 cu OMV Petrom și Oscar Downstream; apare la un forum de securitate cibernetică în energie (2026, neconfirmat) | directoratul; responsabilul NIS2; achiziții sectoriale [inferență] | necunoscut; plafon pe salariile conducerii, deci buget strâns [inferență] | local, în port; rapoartele BVB arată conducerea | [Capital](https://www.capital.ro/oil-terminal-anunta-contracte-de-130-milioane-lei-pentru-2026-semnate-cu-omv-petrom-si-oscar-downstream.html), [Financial Intelligence](https://financialintelligence.ro/?p=278642) [căutare] |
| **Hidroelectrica** (stat) | singurul parc eolian, Crucea Nord, 108 MW, în Dobrogea; licitație pentru o baterie de 36 MW acolo; vrea să cumpere un proiect eolian de 250 MW și circa 270 MW solar (august 2025) | direcția de securitate și IT/OT; achiziții publice | necunoscut | SEAP; parcul de referință pentru un pilot de stat | [Balkan Green Energy News](https://balkangreenenergynews.com/romanias-hidroelectrica-picks-contractors-for-36-mw-battery-system-at-its-only-wind-farm/), [idem](https://balkangreenenergynews.com/hidroelectrica-seeks-to-buy-wind-solar-projects-totaling-520-mw) [căutare] |
| **Constanța South Container Terminal (DP World)** | terminalul de containere al Constanței, venit 557,9 mil. lei (market.md); containere frigorifice; grupul a pierdut operațiunile de uscat în Australia în 2023 | securitatea grupului DP World; managementul terminalului | necunoscut | local, cu decizie la grup | secțiunea 1 |
| **Transelectrica** (stat) și filiala **Teletrans** | timpul în stații și PMU (market.md, 2); racorduri noi de 400 kV în Dobrogea; Teletrans a dat în folosință un centru de date pentru securizarea rețelei, 8,44 mil. euro din PNRR | dispecerat, Teletrans, securitate | doar investiția PNRR de mai sus | lent, stat; potrivit pentru verificarea timpului | [Economedia](https://economedia.ro/?p=224887) [căutare; anul punerii în funcțiune neconfirmat] |
| **Poliția de Frontieră** | a testat OSNMA în Marea Neagră și îl cere în navele noi | MAI, achiziții | navele: 114,6 mil. lei estimat (neconfirmat); partea OSNMA: necunoscută | prin șantier sau integrator; noi am fi furnizor de software [inferență] | secțiunea 3 |
| **CN APM Constanța** | autoritatea portului cu cel mai mare trafic de la Marea Neagră; candidat probabil la CER [inferență]; are licitații de infrastructură energetică (3,04 mil. lei, 2026) | directoratul; IT și securitate | necunoscut; nicio licitație de securitate cibernetică găsită | rețeaua de senzori în port, ca gazdă [inferență] | [TED 292461-2026](https://ted.europa.eu/en/notice/292461-2026/pdf) [căutare] |
| **Terminalele de cereale:** Comvex (BVB), Canopus Star (TTS și Cargill), COFCO International, SOCEP | 18,5 Mt de cereale în ian.–oct. 2026 (market.md); atacurile pe ruta Sulina; extinderi în 2026 (Comvex +28.000 t, TTS 23 mil. euro) | conducerea terminalului; comerciantul mărfii | necunoscut | local; BVB pentru Comvex, TTS, SOCEP | [Romania Insider](https://www.romania-insider.com/romanian-port-operator-comvex-expands-port-constanta-grain-terminal-storage-capacity), [idem](https://www.romania-insider.com/tts-expansion-constanta-port-grain-terminal-2026) [căutare] |
| **Black Sea Oil & Gas** (Midia) | platforma Ana, nelocuită; conducta de 126 km; circa 12% din gazul României; **vânzarea către Mazarine Energy e în curs** | operatorul rămâne BSOG; noul proprietar | necunoscut | după încheierea vânzării [inferență] | [Offshore Magazine](https://www.offshore-mag.com/business-briefs/company-news/news/55417709/mazarine-energy-to-acquire-black-sea-oil-gas-operator-of-romanias-midia-gas-project) [căutare] |
| **Asigurătorii locali** (marfă, energie) | piața cyber e de ordinul a 25 mil. euro | — | mic | **nu am găsit** nicio poziție a unui asigurător român despre GNSS | secțiunea 2 |

**Distribuția în Dobrogea:** Electrica nu acoperă Dobrogea [inferență din aria ei, de verificat]. Distribuitorul din Dobrogea,
proprietarul său și o eventuală poziție GNSS **nu le-am cercetat**.

### 4.2 Extern

| Cumpărător sau canal | De ce | Cine decide [ipoteză] | Buget | Cum ajungem |
| --- | --- | --- | --- | --- |
| **NorthStandard** și alte cluburi P&I (Gard, Britannia, UK P&I, The Swedish Club) | plătesc deja pentru prevenirea daunelor GNSS (NorthStandard); publică ghiduri; au statistici de daune (Swedish Club) | șeful de prevenire a daunelor | necunoscut | **canal după un pilot**, nu client; programul de prevenire a daunelor al NorthStandard e calea de intrare [inferență] |
| **Armatorii și operatorii de containere frigorifice** (Maersk, Hapag-Lloyd, MSC, CMA CGM) | Maersk a pierdut 200–300 mil. USD în 2017; au deja trackere (Hapag-Lloyd cu Nexxiot; MSC și CMA CGM sunt acționari Traxens după o sursă din 2022) | digital, securitate, operațiuni reefer | mare, dar acces aproape zero | prin furnizorii de trackere, ca strat de autentificare [inferență] |
| **Comercianții de cereale** (Cargill, COFCO, ADM) | prezenți în Constanța; marfă de valoare pe o rută lovită | logistica și riscul de marfă | necunoscut | prin terminalele din Constanța |
| **Operatorii eolieni victime** (Enercon, Deutsche Windtechnik, Nordex; operatorii polonezi din 2025) | au pierdut controlul de la distanță | securitatea OT | necunoscut | departe; utili ca studii de caz, nu ca primi clienți |
| **Subscriitorii de risc de război** (Lloyd's) | primele cresc, iar armatorii dispută ordinele spre România | subscriitorul | — | fără acces; folosim cifrele lor în pitch |

---

## 5. Clasamentul celor mai probabili cumpărători

**Criterii** (note de la 1 la 5, ale echipei, pe baza faptelor din secțiunile 1–4):
- **E: expunere documentată**: interferență, atacuri sau amenințări la locul lor sau la locuri de același tip, în aceeași regiune;
- **P: pagubă suferită**: de ei, de grupul lor sau de firme de același tip;
- **R: presiune de reglementare**: NIS2 sau CER, plus cerințe sectoriale;
- **B: buget**: mărimea firmei (bugetul real e necunoscut peste tot, deci nota e o aproximare);
- **A: acces pentru noi**: local, decizie în România, canal public de achiziții. **A contează dublu**: pentru o echipă de doi oameni,
  un client la care nu ajungem nu e probabil.

**Scor = E + P + R + B + 2·A, maximum 30.**

| # | Cumpărător | E | P | R | B | A | Scor | Pe scurt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **OMV Petrom** | 5 | 2 | 5 | 4 | 3 | **22** | offshore la 160 km, dronă în 2026, își asumă monitorizarea; cereri de interes publice |
| 2 | **PPC** (Fântânele-Cogealac) | 4 | 3 | 5 | 4 | 3 | **22** | exact use case-ul 1 și demo-ul nostru; tipul de loc al victimelor din 2022 și 2025 |
| 3 | **Oil Terminal** | 4 | 3 | 5 | 2 | 4 | **22** | local, port și marfă, tipul de loc atacat în 2022; buget mic |
| 4 | **Constanța South Container Terminal (DP World)** | 4 | 4 | 5 | 4 | 2 | **21** | containere frigorifice; grupul a fost victimă în 2023; decizia la grup |
| 5 | **Hidroelectrica** | 4 | 3 | 5 | 4 | 2 | **20** | stat, parc eolian în Dobrogea, cumpără eolian nou; achiziții lente |
| 6 | **Transelectrica / Teletrans** | 4 | 3 | 5 | 4 | 2 | **20** | timpul în rețea; are deja investiții PNRR în securitate |
| 7 | **Poliția de Frontieră** | 5 | 2 | 3 | 4 | 3 | **20** | singurul cumpărător român confirmat de OSNMA; cumpără prin șantier |
| 8 | **Terminalele de cereale** (Comvex, Canopus/TTS, COFCO, SOCEP) | 4 | 2 | 4 | 2 | 4 | **20** | jurnalul de custodie la predarea mărfii; local |
| 9 | **CN APM Constanța** | 4 | 1 | 5 | 3 | 3 | **19** | gazda rețelei de senzori în port |
| 10 | **NorthStandard și cluburile P&I** (canal) | 5 | 4 | 2 | 4 | 2 | **19** | plătesc deja pentru detecția GNSS; canal, nu client |
| 11 | **Armatorii mari și operatorii reefer** | 4 | 5 | 3 | 5 | 1 | **19** | bani și pagube mari; fără acces |
| 12 | **Operatorii eolieni victime din Germania și Polonia** | 4 | 5 | 5 | 3 | 1 | **19** | victime reale; fără acces |
| 13 | **Black Sea Oil & Gas** | 5 | 2 | 4 | 3 | 2 | **18** | platformă nelocuită; proprietar în schimbare |
| 14 | **Comercianții de cereale** | 4 | 2 | 2 | 5 | 2 | **17** | prin terminale |
| 15 | **Subscriitorii de risc de război** | 4 | 4 | 1 | 4 | 1 | **15** | sursă de cifre, nu client |
| 16 | **Asigurătorii români** | 2 | 1 | 2 | 2 | 3 | **13** | piață mică, nicio poziție GNSS |

**Limitele scorului:** notele sunt ale noastre; bugetul e ghicit din mărimea firmei; „acces” nu ține cont de contacte de la
hackathon, pe care nu le avem încă. Mentorii de la hackathon nu sunt încă stabiliți ([business-design.md](../business-design.md), 1.2).
Mentorilor le cerem doar păreri tehnice.

---

## 6. Top 5 clienți-pilot și primul pas

Ales din clasament ca să acopere ambele use case-uri și portul unde se întâlnesc. Pilotul e 3–6 luni, gratuit sau finanțat
([business-design.md](../business-design.md), 5.3).

| # | Pilot | Ce pilotăm | Primul pas concret |
| --- | --- | --- | --- |
| 1 | **PPC, Fântânele-Cogealac** | use case 1: senzorul GNSS și cutia Kineis la o stație a parcului; comparația SCADA–cutie | o pagină de propunere trimisă către PPC România, cu exercițiul din demo, cazurile KA-SAT, Deutsche Windtechnik și Polonia; cerem o întâlnire cu responsabilul de OT sau de active |
| 2 | **OMV Petrom** | cutia Kineis și senzorul GNSS pe un loc izolat ales de ei; mai târziu, pe navele de sprijin pentru Neptun Deep (IMCA IN 1730) | urmărim cererile de interes pentru Neptun Deep pe site-ul OMV Petrom și ne înscriem ca furnizor; în paralel, cerem organizatorilor CASSINI o introducere către securitatea grupului |
| 3 | **Oil Terminal** | port și marfă: un loc fix în terminal, cu raportul NIS2 și jurnalul de predare a mărfii | scrisoare către directorat, cu cazul Oiltanking/SEA-Invest din 2022 și interferența documentată în zona Constanța; întrebăm cum cumpără (achiziție sectorială) |
| 4 | **Constanța South Container Terminal** | use case 2: zece containere frigorifice cu cutie semnată, între terminal și destinație | cerere de întâlnire la conducerea terminalului; întrebăm dacă securitatea se decide local sau la grup |
| 5 | **Hidroelectrica, Crucea Nord** | același pilot ca la PPC, la un operator de stat | cerem o întâlnire cu direcția de securitate; urmărim pe SEAP achizițiile pentru Crucea Nord (bateria de 36 MW) ca să știm cum cumpără |

**Al șaselea, ca partener, nu ca client:** NorthStandard. După primul pilot de marfă, propunem modelul PntGuard: reducere pentru
membri, în programul de prevenire a daunelor.

**Rezervă:** dacă porturile răspund mai repede, Comvex sau Canopus Star (TTS și Cargill) iau locul lui Hidroelectrica, cu
jurnalul de custodie pentru cereale.

---

## 7. Alte lucruri relevante

### Parteneri posibili
- **GMV Innovating Solutions România, proiectul RIPTIDE (ESA NAVISP).** Conduce un demonstrator „Monitor & Protect” pentru Marea
  Neagră și Dunărea de Jos (monitorizarea interferenței, poziție de rezervă prin VDES-R, mesaje GNSS autentificate prin AIS/VDES).
  Rezultatele au fost prezentate pe 20 ianuarie 2026, la TRL 6, cu o fază pilot (faza 3) propusă
  ([ESA NAVISP](https://navisp.esa.int/news/article/final-presentation-riptide-phase-2) [citit]; [GMV](https://www.gmv.com/en/communication/news/riptide-trials-boost-maritime-navigation-resilience-black) [căutare]).
  **Partener sau concurent local direct.** Ei fac poziția pentru nave; noi facem locul fix, telemetria semnată și dovada
  [inferență]. Merită o discuție înainte de un pilot în port.
- **FDC**, contractorul tehnic al demonstratorului Frontex cu OSNMA pe navele românești ([Frontex](https://www.frontex.europa.eu/media-centre/news/news-release/frontex-pilot-brings-authenticated-satellite-tracking-to-black-sea-patrols-UY1Mma) [citit]).
- **Ecosistemul Kinéis:** Lloyd's List Intelligence (februarie 2026) și vesseltracker.com (noiembrie 2025) folosesc AIS din
  satelit Kinéis; Kerlink și Europorte au un tracker de marfă „Track Value” pe Kinéis
  ([Ship Management International](https://www.shipmanagementinternational.com/news/lloyds-list-intelligence-inks-new-partnership-with-satellite-operatornbspkinis), [RCR Wireless](https://www.rcrwireless.com/20240617/internet-of-things/europorte-kerlink-kineis-combine-on-satellite-iot-freight-tracker) [căutare]).
  Un tracker existent pe Kinéis poate primi semnătura noastră [inferență].

### Concurenți noi față de market.md
- **PntGuard** (SGM Technology, pe soluția NAL Technologies și Iridium PNT): navă, poziție de rezervă și alertă; distribuit prin
  NorthStandard. Nu face loc fix, timp pentru rețea sau jurnal semnat al mărfii [inferență din descriere].
- **Trackerele de containere:** Traxens, Nexxiot, ORBCOMM (cel mai mare număr de dispozitive după un raport de industrie)
  ([RFID Journal](https://www.rfidjournal.com/?p=193967), [The Loadstar](https://theloadstar.com/hapag-and-nexxiots-smart-scheme-for-better-speed-quality-and-value/) [căutare]).
  Puternici pe urmărire; nu am găsit autentificarea poziției sau a mesajului.
- **Kpler** și firmele de analiză AIS: reconstituie daunele din date; ne pot fi clienți pentru date semnate [inferență].

### Finanțare și programe-pilot
- **ESA NAVISP** a finanțat RIPTIDE cu lider român; România apare pe [pagina de țară NAVISP](https://navisp.esa.int/country/RO) [căutare]. Un drum
  pentru un proiect PNT cu partener român [inferență; condițiile de eligibilitate necitite].
- **Programul de prevenire a daunelor al NorthStandard** e un canal de distribuție cu reducere, nu o finanțare.
- **PNRR, componenta RePowerEU**, a finanțat securizarea rețelei la Teletrans: există bani publici pentru securitatea energiei
  [căutare].
- Restul (CASSINI Accelerator, DIANA, EDF, Horizon) e în [market.md](market.md), secțiunea 6.

### Semnale de piață
- Doi analiști spun că armatori cer să refuze ordinele spre porturile românești și bulgare
  ([Insurance Business](https://www.insurancebusinessmag.com/uk/news/marine/its-worse-than-the-second-world-war--but-not-everywhere-596604.aspx) [citit]).
  Pentru Constanța, încrederea în date devine argument comercial [inferență].
- Facilitățile de asigurare pentru cerealele ucrainene arată că piața construiește produse pentru Marea Neagră (secțiunea 2).

---

## 8. Ce să intre în pitch

**Frazele, gata de spus** (cifre citite pe pagină, cu excepția celor marcate):

1. „În septembrie 2026, asigurătorul maritim NorthStandard a început să le dea membrilor 15% reducere ca să instaleze detecție de
   bruiaj și spoofing. Asigurătorii plătesc deja ca riscul ăsta să scadă.”
   [Maritime Executive, 23.09.2026](https://maritime-executive.com/corporate/northstandard-partners-with-pntguard-to-help-members-combat-gnss-jamming-and-spoofing)
2. „Din septembrie, piața de asigurări de la Londra tratează toată Marea Neagră ca zonă de risc de război. Primele adaugă sute de
   mii de dolari la un voiaj de șapte zile, iar pe 23 octombrie o navă s-a scufundat la 13 mile de Constanța.”
   [gCaptain/Reuters, 18.09.2026](https://gcaptain.com/londons-marine-insurers-widen-black-sea-high-risk-zone-as-shipping-attacks-surge/),
   [Insurance Business, 09.11.2026](https://www.insurancebusinessmag.com/uk/news/marine/its-worse-than-the-second-world-war--but-not-everywhere-596604.aspx)
3. „Când o navă eșuează din cauza spoofing-ului, asigurătorul care vrea să aplice excluderea cyber trebuie să dovedească intenția.
   AIS-ul nu ajunge. Jurnalul nostru semnat e dovada de care au nevoie și asigurătorul, și armatorul.”
   [Association of Average Adjusters, prin WPO, 08.08.2025](https://www.worldports.org/gps-spoofing-and-groundings-are-shipowners-still-covered-asks-the-aaa/)
4. „La un club P&I, containerele frigorifice dau 30% din daunele pe containere; 7% din toate daunele pe containere vin din monitorizarea slabă a unității frigorifice.”
   [The Swedish Club, 2022](https://www.swedishclub.com/news/press-release/container-focus-refrigerated-cargo-analysis/)
5. „În 2022, în două luni, trei firme din eolianul german au pierdut controlul de la distanță: 5.800 de turbine Enercon, apoi
   Nordex și Deutsche Windtechnik. Primii noștri clienți au parcuri de același tip în Dobrogea: PPC, cu 600 MW, și Hidroelectrica.”
   incidents.md, 4.1; [SecurityWeek](https://www.securityweek.com/german-wind-turbine-firm-discloses-targeted-professional-cyberattack/) [căutare];
   [Romania Insider](https://www.romania-insider.com/business/ppc-permit-onshore-wind-farm-takeover-romania-oct-2024) [căutare].
   **Atenție:** numele PPC și Hidroelectrica le spunem ca tipul de client țintă, nu ca „clienții noștri”.

**Ce să nu spunem**

| Nu spunem | De ce | Spunem în loc |
| --- | --- | --- |
| „NorthStandard ne recomandă” sau „asigurătorii dau reducere pentru TrueSignal” | reducerea e pentru PntGuard; n-am vorbit cu niciun asigurător | „Un asigurător face deja asta pentru un produs similar; vrem același model.” |
| „Primele de 20% se aplică la Constanța” | 20% e pentru riscul legat de Ucraina; apele teritoriale românești nu cer notificare; rata pentru Constanța în 2026: neconfirmată | „Toată Marea Neagră e zonă listată; primele adaugă sute de mii de dolari pe voiaj.” |
| „Rusia a scufundat Khoryv” | doar președintele României a acuzat Rusia; neconfirmat independent | „O navă s-a scufundat la 13 mile de Constanța pe 23 octombrie.” |
| „NotPetya a fost un atac GNSS” sau „TrueSignal ar fi oprit NotPetya” | a fost malware în IT | dacă e întrebat: „NotPetya arată cât de greu se plătește o daună cyber când atribuirea e disputată.” |
| „Merck a primit 1,4 mld. USD” | 1,4 mld. era dauna; înțelegerea are sumă nedezvăluită | „O daună de 1,4 mld. a ajuns la înțelegere după ani de proces.” |
| „Daunele NotPetya asigurate au fost 3 mld.” pe slide | PDF-ul PCS nu a putut fi citit | nu o folosim fără verificare |
| „SCADA Electrica a fost atacat” | Ministerul spune că SCADA a fost izolat și funcțional | „Electrica a fost lovită de ransomware în decembrie 2024; DNSC a cerut tuturor operatorilor din energie să-și verifice și sistemele OT.” |
| „Asigurătorii cer monitorizare GNSS” | n-am găsit nicio cerință | „Cluburile P&I cer planuri de răspuns și spun că GNSS nu trebuie să fie singura sursă.” |
| „35 de miliarde pierdute pe mare la marfa frigorifică” | cifra IQVIA e pentru farma, toate modurile, cu costuri indirecte, din surse secundare | nu o folosim |
| „Cifrele Swedish Club sunt de anul acesta” | sunt din 2022 | „După datele unui club P&I din 2022.” |

---

## 9. Ce nu am putut confirma

- **Bugetele** de securitate OT ale tuturor celor numiți: niciunul public.
- **Poziția unui asigurător român** despre GNSS sau telemetrie: negăsită.
- **Daunele asigurate NotPetya (PCS, peste 3 mld. USD):** PDF-ul nu a avut text extractibil.
- **Suma și data înțelegerii Merck:** Infosecurity Magazine a dat 403; sursele secundare nu dau suma.
- **Rata de risc de război pentru Constanța** în toamna 2026; anul cifrelor Platts pentru țiței.
- **Cifra de 2.000 de turbine** la Deutsche Windtechnik: doar din surse secundare.
- **Bruiajul din zona Constanța din iunie 2026** (Antena3): doar titlul.
- **Licitația Poliției de Frontieră:** valoarea (114,6 mil. lei) vine dintr-un agregator; nu știm cât din ea e pentru OSNMA.
- **Ordonanța CRISCE** (CSIRT pentru energie): cerută; adoptarea nu am verificat-o.
- **Distribuitorul din Dobrogea** și lista completă a operatorilor eolieni din Dobrogea, pe MW: necercetate.
- **Lucrarea AAA** în original și **raportul Kpler**: doar rezumate.
- **Numărul de containere frigorifice** prin Constanța: tot necunoscut (ca în use-cases.md).
- **Acces prin mentori** sau contacte de la hackathon: necunoscut azi; scorul A nu le include.
