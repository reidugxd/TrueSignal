# TrueSignal: cele două use case-uri

Sâmbătă, 28 noiembrie 2026, după a doua discuție cu mentorul. Mentorul a spus că acum contează **modelul, ideea și pitch-ul**: datele
simulate și exemplele sunt suficiente, cât timp sunt marcate. Documentul arată poveștile, modelul și fezabilitatea. Ce e simulat e scris.

*English version below: [EN](#english).*

**Cum citești**: un link înseamnă sursă citită azi; **[neverificat]** înseamnă că n-am confirmat; **[ipoteză]** e presupunerea noastră;
**[exemplu]** e o situație imaginată ca să explicăm, nu un incident real.

## Română

### 1. Un singur produs, aceleași trei piese

| Piesa | Ce face | Stare la 28.11 |
| --- | --- | --- |
| **1. Senzorul GNSS de integritate** | receptor cu autentificare Galileo OSNMA și monitorizare de interferență (indicator de bruiaj, AGC, spectru) | neconstruit; OSNMA rulează azi pe o înregistrare reală și pe fluxul galmon |
| **2. Cutia de teren Kineis** | măsurători semnate (HMAC-SHA256, contor păstrat la repornire) și o cale de comunicare prin satelit independentă de rețeaua locului | cod, decodor și simulator gata; netestat încă prin satelit |
| **3. Stratul de analiză** | corelare, verdict, răspuns, dovezi semnate, rapoarte | motorul rulează (`dashboard/verdict.py`, `report/nis2.py`); semnarea cronologiei nu e făcută |

Diferă doar **montajul** (loc fix sau mobil) și **ieșirea** (raport NIS2 sau jurnal de custodie).

| | Use case 1: parcul eolian | Use case 2: grâu furat pe mare, de la navă la navă |
| --- | --- | --- |
| **Riscul GNSS** | **timpul**: jurnale, protecții, ordinea evenimentelor | **poziția**: navigație, ruta raportată, unde a fost marfa |
| **Rolul cutiei** | cale independentă de SCADA, la stația parcului | urmărire fără rețea mobilă, sigilată pe capacul magaziei |
| **Datele semnate** | starea turbinelor, alimentarea, accesul în stație, timpul | trapa, bruiajul și dacă poziția e autentificată (poziția însăși intră în formatul v2) |
| **Verificarea din spațiu** | vântul (meteo; offshore: Sentinel-1 OCN), radiația solară CAMS la fotovoltaic | OSNMA, coerența cu traseul, detecțiile radar Sentinel-1 |
| **Ieșirea** | alertă + ciorna raportului NIS2 (24 h) | alertă „furt probabil” + jurnal de custodie pentru asigurător, Garda de Coastă |
| **Cine plătește** | operatorul parcului (OT, securitate, operațiuni); asigurătorul influențează | proprietarul sau comerciantul mărfii; asigurătorul de marfă e canalul; navlositorul influențează |
| **Modelul de preț** | abonament lunar pe loc | pe voiaj |
| **Montaj** | fix | mobil |
| **Demo azi** | **da**: exercițiul de pe parcul din Dobrogea și povestea „noaptea lui Mihai” (`/story?case=wind`; date simulate, marcate) | **da, construit** (28.11): povestea Anei, furtul de grâu de la navă la navă (`/story?case=cargo`; date simulate, marcate), secțiunea 3.5 |

**Portul e locul unde se întâlnesc:** marfa trece prin terminal (predarea custodiei), iar terminalul e la rândul lui un loc fix cu GNSS
și NIS2.

### 2. Use case 1: parcul eolian cu monitorizarea de la distanță bruiată sau falsificată

**Personajul [exemplu]:** Mihai, dispecer de noapte la un operator cu un parc eolian în Dobrogea (de tipul Fântânele-Cogealac).

#### 2.1 Atacul: bruiajul întâi, falsificarea timpului a doua

| Calea | Ce se întâmplă | De ce nu află operatorul la timp |
| --- | --- | --- |
| **1. Legătura SCADA e bruiată sau tăiată** | operatorul e orb: nu mai vede turbinele | pana pare banală; „s-a picat legătura” |
| **2. Datele sunt falsificate** | SCADA arată normal, în timp ce turbinele se opresc, sunt forțate sau intră în avarie | datele false arată normal |
| **3. GPS-ul e bruiat** (focusul nostru) | ceasul stației pierde sursa de timp și merge singur, pe oscilator | pare o pană de GPS, nu un atac |
| **4. A doua amenințare, aceeași piesă: timpul GPS e falsificat** | jurnalele, protecțiile și ordinea evenimentelor sunt greșite | timpul fals nu dă erori |

**Precedentul (sursă oficială).** Pe 24 februarie 2022, pe la ora 3 UTC, un serviciu de satelit a căzut în Europa. „Infolge der Störung
konnten rund 5.800 Windenergieanlagen nicht mehr mittels Fernwartung gewartet werden” (circa 5.800 de turbine nu mai puteau fi
întreținute de la distanță). „Die Windkraftanlagen arbeiteten im Regelbetrieb ohne Eingriffe von außen autark” (turbinele au mers
autonom), iar alimentarea și stabilitatea rețelei „wahrscheinlich nicht beeinflusst” ([BSI, *Die Lage der IT-Sicherheit in Deutschland
2022*](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/Lageberichte/Lagebericht2022.pdf?__blob=publicationFile&v=8),
secțiunea „Kollateralschäden nach Angriff auf ein Unternehmen der Satellitenkommunikation”, PDF citit local). Operatorul de satelit a
confirmat atacul asupra rețelei KA-SAT ([Viasat, 30.03.2022](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/)).
**Nota:** BSI nu numește producătorul. Numele Enercon și cifra de 11 GW vin dintr-o sursă secundară ([Power Technology](https://www.power-technology.com/news/enercon-turbine-disruption/),
după Handelsblatt); comunicatul Enercon și articolul Reuters nu s-au putut deschide.
**Al doilea caz:** Polonia, 29 decembrie 2025: peste 30 de parcuri eoliene și solare au pierdut comunicația cu operatorul; producția a
continuat ([CERT Polska](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/)).

#### 2.2 Ce face TrueSignal

| Piesa | Ce face la parc |
| --- | --- |
| **Cutia de teren**, la stația parcului | trimite prin Kineis, pe o cale separată de SCADA, valori semnate: starea turbinelor, alimentarea, accesul. **Dacă SCADA tace sau contrazice cutia, apare alertă.** |
| **Senzorul GNSS** | semnalează bruiajul (focusul); cu aceeași piesă, și timpul falsificat: timpul Galileo autentificat (OSNMA) comparat cu ceasul local |
| **Verificarea din spațiu** | vântul măsurat comparat cu vântul din date meteo (pe uscat; sursa concretă, de exemplu reanaliza Copernicus ERA5, **[neverificat]**); offshore, vântul din Sentinel-1 OCN (grilă normal de 1 km, [ESA SentiWiki](https://sentiwiki.copernicus.eu/web/s1-processing)); la fotovoltaic, radiația CAMS |
| **Răspunsul** | alerta și dovada; operatorul decide, după procedura lui, să treacă ceasul pe timpul de rezervă (nu e o comandă automată a noastră: OSNMA e un martor secundar, „non-safety-critical”, iar echipamentul de timp certificat rămâne cel care decide); echipa pe teren; izolarea legăturii; raportul NIS2 în 24 h ([OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 15) |

**Fără TrueSignal / cu TrueSignal [exemplu]**

| | Fără | Cu |
| --- | --- | --- |
| 03:00 | ecranul SCADA arată normal sau „legătură pierdută” | cutia: „SCADA spune 12 turbine în producție; cutia, semnat: 4 oprite”. Alertă |
| 03:01 | Mihai crede că e o pană de comunicație | senzorul: bruiaj GNSS, timpul nu se mai autentifică. Mihai trece ceasul pe rezervă, după procedură |
| 03:15 | nimeni nu pleacă spre parc | planul: echipa pe teren, legătura izolată |
| a doua zi | jurnalele au ore greșite; nimeni nu poate reconstitui ce s-a întâmplat | cronologia semnată e ciorna raportului NIS2 de 24 h |

#### 2.3 Cine cumpără și ce evită

- **Cumpără:** operatorul parcului (OT, securitate, operațiuni). **Influențează:** asigurătorul.
- **Evită:** producția pierdută, avariile, amenzile NIS2 (până la 10 milioane de euro sau 2% pentru entitățile esențiale, art. 60).

#### 2.4 Fezabilitate

- Componentele există pe piață: receptoare cu OSNMA (un kit de dezvoltare costă 1.195 €, [Septentrio](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna)), modulul Kineis (pe care îl avem în kit). Noi aducem integrarea și analiza.
- **În demo, partea asta e deja exercițiul de la parcul din Dobrogea** (`drill/`): un mesaj Kineis modificat și unul repetat sunt respinse;
  apoi un mesaj autentic cu senzorul acoperit dă `alert` față de CAMS; corelarea „possible field compromise”. Date simulate, marcate.
- **Povestea „noaptea lui Mihai” (construită 28.11, date simulate):** `drill/run_stories.sh` și pagina `/story?case=wind`, în patru pași. SCADA tace la 03:00, iar cutia semnată trimite în continuare ~12 MW pe calea Kineis: corelarea „Operator blind, site alive”. De la 03:03, a doua amenințare, văzută de aceeași piesă: ceasul GPS al stației e tras cu ~1 µs/min față de timpul Galileo autentificat prin OSNMA (falsificare de timp; avertizare peste 1 µs, alertă peste 10 µs, până la ~30 µs). Răspunsul: alerta; operatorul trece ceasul pe rezervă după procedura lui; ciorna NIS2. SCADA și senzorul de timp sunt simulate. Valorile sunt în `drill/README.md`.
- **Ce lipsește încă:** SCADA reală, senzorul de timp fizic, vântul. Senzorul din exercițiul de drill e de lumină (comparat cu CAMS), nu de vânt.

### 3. Use case 2: marfa furată pe mare, de la navă la navă

**Schimbat pe 28.11 (seara), la cererea utilizatorului:** povestea Anei nu mai e marfa frigorifică stricată (pentru un astfel de atac
n-am găsit niciun caz documentat), ci **furtul de marfă de la navă la navă**, cu AIS oprit sau falsificat și cu bruiaj GNSS. Am păstrat
portul și navele. Comparația opțiunilor e în [research/use-case-options.md](research/use-case-options.md).

**Personajul [exemplu]:** Ana, responsabilă de logistică la un comerciant care exportă grâu din Constanța pe un vrachier navlosit.

#### 3.1 Cazul documentat și riscurile

| Ce | Sursă |
| --- | --- |
| **Tiparul:** în Marea Neagră, în 2022–2024, cereale (furate din Ucraina, după acuzații) au fost mutate cu **AIS oprit** și **transbordate pe mare** de la navă la navă, uneori cu nave dotate cu macara | Windward, iunie 2022: cinci nave în operațiuni ship-to-ship în strâmtoarea Kerci, „grain laundering” ([gCaptain](https://gcaptain.com/windward-flags-dark-activity-and-ship-to-ship-transfers-to-launder-ukrainian-grain)); Lloyd's List: cel puțin 10 vrachiere și nave de marfă, toate cu AIS oprit la intrarea în Marea Neagră sau în Kerci ([Lloyd's List](https://www.lloydslist.com/LL1141291/Russia-accused-of-shipping-stolen-Ukrainian-grain-via-Crimea)); încărcare pe mare cu o navă-macara, după WSJ ([Fox Business](https://foxbusiness.com/markets/ships-linked-russias-biggest-grain-exporter-moved-stolen-ukrainian-cargo)); nava Laodicea, AP/FRONTLINE ([PBS](https://www.pbs.org/wgbh/frontline/article/russia-smuggling-ukraine-grain-putin-war)). Acuzațiile vin în mare parte de la Ucraina; o hotărâre finală nu am găsit. |
| **AIS falsificat** (nava pare pe rută) | documentat mai ales pentru petrol, în afara Mării Negre ([Hellenic Shipping News](https://www.hellenicshippingnews.com/dark-ships-are-faking-their-locations-to-move-oil-around-the-world-and-its-likely-worth-billions-of-dollars/)); în povestea noastră e combinat cu AIS oprit, ca ipoteză |
| **Bruiaj GNSS în zonă** | la est de Constanța, navele apăreau pe AIS pe uscat sau în cerc, aproape zilnic în primăvara 2025 ([Spire](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/), [incidents.md](research/incidents.md), 1.5) |
| **Lipsa de la descărcare** | o lipsă de ~10% nu trece drept eroare de măsură (draft survey-ul explică doar câteva procente); fără dovadă, disputa durează luni și nimeni nu poate arăta unde a dispărut marfa **[ipoteză]** |

#### 3.2 Ce face TrueSignal

| Piesa | Ce face pe navă |
| --- | --- |
| **Senzorul GNSS** (în cutie) | vede bruiajul: indicatorul de bruiaj sare, C/N0 se prăbușește, fixul se pierde; ultima poziție autentificată OSNMA rămâne |
| **Cutia**, pe capacul magaziei, sigilată de inspector | trimite semnat și numerotat, prin Kineis (~400 MHz, o bandă pe care un bruiaj GPS/GSM tipic nu o acoperă): trapa (lumina de sub capac), bruiajul și dacă poziția e autentificată (poziția însăși intră în formatul v2) |
| **Analiza** | compară AIS-ul navei cu poziția autentificată, urmărește ruta planificată și corelează „trapă deschisă pe mare + bruiaj + AIS oprit sau fals” = **furt probabil în curs** |
| **Dovada întârziată** | radarul Sentinel-1 (prin Global Fishing Watch, după 3–5 zile): două nave fără AIS la ultima poziție autentificată |
| **Rezultatul** | alertă la Ana în minute (la trecerea satelitului) și **jurnalul de custodie** semnat, pentru asigurător, Garda de Coastă și instanță |

**Fără TrueSignal / cu TrueSignal [exemplu]**

| | Fără | Cu |
| --- | --- | --- |
| noaptea | AIS-ul arată nava pe rută; tracker-ul obișnuit „a pierdut semnalul” | 23:08: AIS-ul e la 50 NM de poziția autentificată; 23:23: bruiaj; 23:53: trapa deschisă pe mare. Alertă: furt probabil |
| la descărcare | lipsesc ~3.000 t; fără dovadă, disputa durează luni și nimeni nu poate arăta unde a dispărut marfa | jurnalul arată unde, când și cât a stat trapa deschisă; Sentinel-1 confirmă cele două nave |

#### 3.3 Cine cumpără și modelul

- **Plătește:** proprietarul sau comerciantul mărfii în vrac (cereale). **Canal:** asigurătorul de marfă. **Influențează:** navlositorul.
- **Model:** pe voiaj (valoare de calcul în [business-design.md](business-design.md), 5.4).
- **Contextul din Constanța:** 18,5 milioane de tone de cereale în primele zece luni din 2026 ([Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port)).

#### 3.4 Fezabilitate și ce spunem cinstit

- Nu oprim furtul. Scurtăm timpul până la reacție și dăm dovada.
- Kineis nu e în timp real: alarma pleacă la trecerea satelitului (în poveste ~13 min; revizita reală peste România e neconfirmată).
- Un bruiaj de bandă largă ar putea acoperi și ~400 MHz (neconfirmat).
- Echipajul complice poate acoperi sau scoate cutia; sigiliul inspectorului și o cutie tăcută sunt și ele semne.
- În mesajul v1 de 23 de octeți poziția nu e semnată, doar indicatorul OSNMA; un format v2 pentru marfă ar trebui să o semneze.

#### 3.5 Demo-ul, pe date simulate (construit 28.11, refăcut seara)

`drill/run_stories.sh` și pagina `/story?case=cargo`; valorile și ipotezele sunt în `drill/README.md`.

1. **Normal (19:23):** 30.000 t de grâu pleacă din Constanța spre Bosfor. Cutia de pe magazia 3 raportează la fiecare trecere Kineis: trapa închisă, poziția autentificată, AIS concordant, C/N0 ~45 dB-Hz.
2. **Atac (23:30):** 19:30 nava iese de pe rută spre est; 22:40 AIS oprit; 23:05 AIS fals (nava „merge” spre sud); 23:10 bruiaj GNSS la bord; 23:30 o navă cu macara, fără AIS, alături, la ~40 NM est de Constanța. Pe ecran: un traseu AIS pe rută și un tracker fără semnal.
3. **Detecție (23:55):** AIS-ul e la 50 NM de poziția autentificată (23:08); C/N0 cade la ~10 dB-Hz, indicatorul de bruiaj la ~230/255; trapa deschisă pe mare, raportată la trecerea de la 23:53. Corelarea „furt probabil în curs”, încredere mare.
4. **Răspuns (06:08):** Ana anunță navlositorul și asigurătorul (23:58) și Garda de Coastă (00:10) [exemplu]. Jurnalul de custodie (MD și JSON, lanț de hash-uri): trapa deschisă 23:53–04:53, bruiaj, AIS fals. După 3–5 zile, Sentinel-1 (04:25) arată două nave fără AIS acolo. Fără noi: lipsa de 3.000 t (~0,6–0,7 mil. €, preț de verificat) apare la descărcare.
5. Watch: marfa ca țintă „cutia de teren” (`cargo-1`), cu benzile semnătură, marfă, trapă, indicator de bruiaj, C/N0 și contor.

---

<a id="english"></a>

## English

The mentor said that the model, the idea and the pitch matter now; simulated data and examples are enough, as long as they are labelled.

### One product, the same three pieces

| Piece | What it does | Status (28 Nov) |
| --- | --- | --- |
| **1. GNSS integrity sensor** | receiver with Galileo OSNMA authentication and interference monitoring | not built; OSNMA runs today on a real recording and the galmon feed |
| **2. Kineis field box** | signed measurements (HMAC-SHA256, persistent counter) and a satellite path independent of the site network | code, decoder and simulator ready; not yet tested over the satellite |
| **3. Analysis layer** | correlation, verdict, response, signed evidence, reports | engine runs; timeline signing not done |

| | Use case 1: wind farm | Use case 2: grain stolen at sea, ship to ship |
| --- | --- | --- |
| **GNSS risk** | time: logs, protection, event order | position: navigation, reported route, where the cargo was |
| **Role of the box** | path independent of SCADA, at the farm substation | tracking without cellular coverage, sealed on the hatch cover |
| **Signed data** | turbine status, power supply, access, time | hatch, jamming and whether the position is authenticated (the position itself comes in format v2) |
| **Check from space** | wind (weather data; offshore: Sentinel-1 OCN), CAMS solar radiation for PV | OSNMA, route coherence, Sentinel-1 radar detections |
| **Output** | alert + NIS2 report draft (24 h) | "probable theft" alert + chain-of-custody log for insurer, Coast Guard |
| **Who pays** | farm operator (OT, security, operations); insurer influences | cargo owner or grain trader; the cargo insurer is the channel; the charterer influences |
| **Pricing** | monthly per site | per voyage |
| **Mounting** | fixed | mobile |
| **Demo today** | **yes**: the Dobrogea wind-farm drill and the story "Mihai's night" (`/story?case=wind`; simulated, labelled) | **yes, built** (28 Nov): Ana's wheat stolen ship to ship (`/story?case=cargo`; simulated, labelled) |

The port is where they meet: cargo changes custody at the terminal, and the terminal is itself a fixed site with GNSS and NIS2.

### Use case 1: wind farm with jammed or spoofed remote monitoring

- **Character [example]:** Mihai, night dispatcher for a Dobrogea wind farm.
- **Attack, jamming first:** (1) the SCADA link is jammed or cut: blind operator; (2) forged data: SCADA looks normal while turbines stop,
  are forced or fail; (3) GPS jammed (our focus): the station clock loses its time source and runs on its own oscillator. **Second threat, same
  piece:** spoofed GPS time: wrong logs, protection and event order. Why it isn't noticed: the outage looks ordinary, false data looks normal,
  false time raises no error.
- **Precedent (official source):** on 24 February 2022, after a satellite service outage, about 5,800 wind turbines could no longer be maintained
  remotely; they kept running autonomously, and grid stability was probably not affected ([BSI, IT security situation report 2022](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/Lageberichte/Lagebericht2022.pdf?__blob=publicationFile&v=8)).
  BSI does not name the manufacturer; "Enercon" and "11 GW" come from a secondary source (Power Technology, citing Handelsblatt).
- **TrueSignal:** the box at the substation sends signed values over Kineis, separate from SCADA; if SCADA is silent or disagrees, alert. The
  sensor flags jamming (the focus) and, with the same piece, spoofed time (Galileo-authenticated time vs the local clock). Plausibility from space: weather wind onshore (source [unverified]), Sentinel-1 OCN wind offshore, CAMS for
  PV. Response: the alert and the evidence; the operator's own procedure switches the clock to backup time (not an automatic command from us: OSNMA is a non-safety-critical second witness, and certified timing equipment stays in charge); field team, isolate the link, NIS2 report within 24 h.
- **Without / with [example]:** 03:00, SCADA shows normal → the box says, signed, "4 turbines stopped": alert. Next day, logs with wrong times →
  a signed timeline that becomes the 24-hour NIS2 draft.
- **Buyer:** farm operator; insurer influences. **Avoids:** lost production, damage, NIS2 fines.
- **Feasibility:** components are on the market; we add integration and analysis. The Dobrogea drill already shows it (forged and replayed
  messages rejected, covered sensor vs CAMS). Built on 28 Nov (simulated): "Mihai's night" on `/story?case=wind`. SCADA goes silent while the signed box keeps reporting (~12 MW): "Operator blind, site alive". Then the second threat, seen by the same piece: the station's GPS time is pulled ~1 µs/min away from OSNMA-authenticated Galileo time (time spoofing; warning above 1 µs, alert above 10 µs, up to ~30 µs). Response: the alert; the operator puts the clock on holdover by procedure; NIS2 draft. Still missing: real SCADA, the physical time sensor, wind (the drill sensor measures light).

### Use case 2: cargo stolen at sea, ship to ship

- **Changed on 28 Nov (evening), at the user's request:** not spoiled reefer cargo (no documented attack found), but **ship-to-ship
  theft** with AIS off or spoofed and GNSS jamming. Options compared in `research/use-case-options.md`.
- **Character [example]:** Ana, logistics lead at a trader exporting wheat from Constanța on a chartered bulk carrier.
- **Documented pattern:** in the Black Sea in 2022–2024, grain (allegedly stolen from Ukraine) moved with **AIS off** and was **transferred at
  sea** ship to ship, sometimes with crane vessels (Windward, Lloyd's List, WSJ, AP/FRONTLINE; links in section 3.1). AIS spoofing is documented
  mostly for oil, outside the Black Sea; we combine it with AIS off as an assumption.
- **TrueSignal:** a sealed box on the hatch cover: the GNSS sensor sees the jamming, the box sends the hatch, the jamming and whether the position
  is authenticated (the position itself comes in format v2), signed over Kineis (~400 MHz, a band a typical GPS/GSM jammer doesn't cover), and the analysis correlates "hatch open at sea + jamming + AIS off or
  false" into **probable theft in progress**. Sentinel-1 (via GFW, 3–5 days later) shows the two vessels as delayed evidence.
- **Without / with [example]:** AIS on route and a tracker that "lost signal" → an alert within minutes (next satellite pass) and a signed
  custody log; without it, a ~3,000 t shortage (~€0.6–0.7 m, price to verify) surfaces only at discharge; a ~10% gap is no measuring error, but without evidence the dispute drags on for months and nobody can show where the cargo went.
- **Honest limits:** we don't stop the theft; Kineis is not real time; a wideband jammer might cover ~400 MHz (unverified); the crew can cover
  the box; the v1 message does not sign the position.
- **Demo built** (28 Nov, simulated): `/story?case=cargo`, site `cargo-1`, Watch page and hash-chained custody log (MD, JSON).
