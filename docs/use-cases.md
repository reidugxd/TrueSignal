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

| | Use case 1: parcul eolian | Use case 2: marfa sensibilă pe mare |
| --- | --- | --- |
| **Riscul GNSS** | **timpul**: jurnale, protecții, ordinea evenimentelor | **poziția**: navigație, ruta raportată, unde a fost marfa |
| **Rolul cutiei** | cale independentă de SCADA, la stația parcului | urmărire fără rețea mobilă, pe container sau pe navă |
| **Datele semnate** | starea turbinelor, alimentarea, accesul în stație, timpul | poziția, temperatura, ușa, șocul |
| **Verificarea din spațiu** | vântul (meteo; offshore: Sentinel-1 OCN), radiația solară CAMS la fotovoltaic | OSNMA, coerența cu traseul, detecțiile radar Sentinel-1 |
| **Ieșirea** | alertă + ciorna raportului NIS2 (24 h) | alertă + jurnal de custodie pentru asigurător, client, autoritate |
| **Cine plătește** | operatorul parcului (OT, securitate, operațiuni); asigurătorul influențează | proprietarul sau comerciantul mărfii; armatorul sau operatorul de containere frigorifice; asigurătorul de marfă |
| **Modelul de preț** | abonament lunar pe loc | pe container sau pe voiaj |
| **Montaj** | fix | mobil |
| **Demo azi** | **da**: exercițiul de pe parcul din Dobrogea și povestea „noaptea lui Mihai” (`/story?case=wind`; date simulate, marcate) | **da, construit** (28.11): povestea Anei (`/story?case=cargo`; date simulate, marcate), secțiunea 3.5 |

**Portul e locul unde se întâlnesc:** marfa trece prin terminal (predarea custodiei), iar terminalul e la rândul lui un loc fix cu GNSS
și NIS2.

### 2. Use case 1: parcul eolian cu monitorizarea de la distanță bruiată sau falsificată

**Personajul [exemplu]:** Mihai, dispecer de noapte la un operator cu un parc eolian în Dobrogea (de tipul Fântânele-Cogealac).

#### 2.1 Atacul, pe trei căi

| Calea | Ce se întâmplă | De ce nu află operatorul la timp |
| --- | --- | --- |
| **1. Legătura SCADA e bruiată sau tăiată** | operatorul e orb: nu mai vede turbinele | pana pare banală; „s-a picat legătura” |
| **2. Datele sunt falsificate** | SCADA arată normal, în timp ce turbinele se opresc, sunt forțate sau intră în avarie | datele false arată normal |
| **3. Timpul GPS e falsificat** | jurnalele, protecțiile și ordinea evenimentelor sunt greșite | timpul fals nu dă erori |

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
| **Senzorul GNSS** | semnalează bruiajul sau timpul falsificat (timpul GNSS autentificat comparat cu ceasul local) |
| **Verificarea din spațiu** | vântul măsurat comparat cu vântul din date meteo (pe uscat; sursa concretă, de exemplu reanaliza Copernicus ERA5, **[neverificat]**); offshore, vântul din Sentinel-1 OCN (grilă normal de 1 km, [ESA SentiWiki](https://sentiwiki.copernicus.eu/web/s1-processing)); la fotovoltaic, radiația CAMS |
| **Răspunsul** | ceasul de rezervă; echipa pe teren; izolarea legăturii; raportul NIS2 în 24 h ([OUG 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 15) |

**Fără TrueSignal / cu TrueSignal [exemplu]**

| | Fără | Cu |
| --- | --- | --- |
| 03:00 | ecranul SCADA arată normal sau „legătură pierdută” | cutia: „SCADA spune 12 turbine în producție; cutia, semnat: 4 oprite”. Alertă |
| 03:01 | Mihai crede că e o pană de comunicație | senzorul: timpul GNSS nu se mai autentifică; ceasul trece pe rezervă |
| 03:15 | nimeni nu pleacă spre parc | planul: echipa pe teren, legătura izolată |
| a doua zi | jurnalele au ore greșite; nimeni nu poate reconstitui ce s-a întâmplat | cronologia semnată e ciorna raportului NIS2 de 24 h |

#### 2.3 Cine cumpără și ce evită

- **Cumpără:** operatorul parcului (OT, securitate, operațiuni). **Influențează:** asigurătorul.
- **Evită:** producția pierdută, avariile, amenzile NIS2 (până la 10 milioane de euro sau 2% pentru entitățile esențiale, art. 60).

#### 2.4 Fezabilitate

- Componentele există pe piață: receptoare cu OSNMA (un kit de dezvoltare costă 1.195 €, [Septentrio](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna)), modulul Kineis (pe care îl avem în kit). Noi aducem integrarea și analiza.
- **În demo, partea asta e deja exercițiul de la parcul din Dobrogea** (`drill/`): un mesaj Kineis modificat și unul repetat sunt respinse;
  apoi un mesaj autentic cu senzorul acoperit dă `alert` față de CAMS; corelarea „possible field compromise”. Date simulate, marcate.
- **Povestea „noaptea lui Mihai” (construită 28.11, date simulate):** `drill/run_stories.sh` și pagina `/story?case=wind`, în patru pași. SCADA tace la 03:00, iar cutia semnată trimite în continuare ~12 MW pe calea Kineis: corelarea „Operator blind, site alive”. De la 03:03, ceasul GPS al stației e tras cu ~1 µs/min față de timpul Galileo autentificat prin OSNMA (avertizare peste 1 µs, alertă peste 10 µs, până la ~30 µs). Răspunsul: ceasul pe rezervă și ciorna NIS2. SCADA și senzorul de timp sunt simulate. Valorile sunt în `drill/README.md`.
- **Ce lipsește încă:** SCADA reală, senzorul de timp fizic, vântul. Senzorul din exercițiul de drill e de lumină (comparat cu CAMS), nu de vânt.

### 3. Use case 2: marfa sensibilă pe mare (țiței, cereale, marfă refrigerată)

**Personajul [exemplu]:** Ana, responsabilă de logistică la un comerciant care trimite din Constanța containere frigorifice cu carne
congelată, la -18 °C.

#### 3.1 Riscurile

| Risc | Ce se întâmplă | Sursă |
| --- | --- | --- |
| **Poziția falsificată** | risc de navigație; ruta raportată e falsă | în Marea Neagră, la est de Constanța, navele apăreau pe AIS pe uscat sau în cerc, aproape zilnic în primăvara 2025 ([Spire](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/), [incidents.md](research/incidents.md), 1.5) |
| **Ascunderea transferurilor între nave** | „flota din umbră” își ascunde pozițiile | Windward descrie cum flota din umbră manipulează AIS: oprire, spoofing, schimbări de nume și pavilion ([Windward, 25.11.2026](https://windward.ai/blog/how-the-shadow-fleet-exploits-ais/)); **exemplele sunt din Golf, nu din Marea Neagră. O sursă despre transferuri țiței în Marea Neagră: [neverificat]** |
| **Telemetria mărfii falsificată sau tăiată** | containerul raportează -18 °C, dar s-a dezghețat; ușa se deschide fără să se știe; furt sau substituire | [exemplu] |
| **Disputa de după** | asigurătorul, transportatorul și proprietarul se ceartă fără date de încredere | [exemplu] |

#### 3.2 Ce face TrueSignal

| Piesa | Ce face pe container sau pe navă |
| --- | --- |
| **Cutia**, pe container sau pe navă | GNSS cu OSNMA, Kineis (satelit, fără rețea mobilă; ce spune Kinéis despre urmărirea bunurilor: **[neverificat]**, pagina n-a putut fi citită) și senzorii mărfii: temperatură, ușă, șoc |
| **Fiecare mesaj** | semnat și numerotat (același format de 23 de octeți ca la parc, alte câmpuri) |
| **Poziția** | verificată prin OSNMA, prin coerența cu traseul (viteze imposibile, salturi) și prin detecțiile radar Sentinel-1 (nava e acolo unde spune AIS?) |
| **Rezultatul** | un **jurnal de custodie** de încredere pentru asigurător, client și autoritate, plus alerte în timp real |

**Fără TrueSignal / cu TrueSignal [exemplu]**

| | Fără | Cu |
| --- | --- | --- |
| ziua 2 | trackerul raportează -18 °C, poziție normală | cutia: temperatura semnată urcă la -6 °C; ușa s-a deschis 12 minute la 02:40. Alertă la Ana |
| ziua 2 | — | poziția: OSNMA nu se mai autentifică; AIS-ul navei nu se potrivește cu radarul Sentinel-1 [exemplu] |
| la destinație | carnea e respinsă; nimeni nu știe unde și când s-a stricat | jurnalul semnat arată ora, locul și cine avea custodia |
| după | dispută de luni de zile între asigurător, transportator și proprietar | dosarul de daună pornește de la jurnal |

#### 3.3 Cine cumpără și modelul

- **Cumpără:** proprietarii mărfii și comercianții (țiței, cereale, alimente), armatorii și operatorii de containere frigorifice,
  asigurătorii de marfă.
- **Model:** pe container sau pe voiaj (valori de calcul în [business-design.md](business-design.md), 5.4).
- **Contextul din Constanța:** 18,5 milioane de tone de cereale în primele zece luni din 2026 ([Baird Maritime](https://www.bairdmaritime.com/shipping/dry-cargo/bulkers/maritime-attacks-fail-to-slow-double-digit-grain-export-jump-at-romanian-port));
  Oil Terminal, operator de produse petroliere ([USM](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/)).
  Numărul de containere frigorifice: necunoscut.

#### 3.4 Fezabilitate

- Dispozitivele de urmărire pentru containere există. **Noul e autentificarea și dovada.**
- Ce avem deja: formatul de mesaj semnat și decodorul (`bridge/`), verificarea OSNMA, navele fără AIS din Sentinel-1 prin GFW (`maritime/`),
  pagina Watch pentru o navă reală (`watch-vessel-live-1440x900.png`, date GFW).
- **Demo-ul pentru marfă e construit** (28.11, date simulate): secțiunea 3.5.

#### 3.5 Demo-ul, pe date simulate (construit 28.11)

1. Un container simulat pleacă din Constanța; cutia trimite la 15 minute poziția, temperatura și ușa, semnate (`bridge/simulate.py`, alt payload).
2. La ora X: ușa se deschide, temperatura urcă. Alertă.
3. La ora Y: poziția nu se mai autentifică (OSNMA modificat, ca în exercițiu), iar un mesaj e repetat. Decodorul îl respinge.
4. Pagina Watch arată containerul ca țintă, cu benzile temperatură, ușă, semnătură, poziție.
5. Export: jurnalul de custodie (Markdown sau JSON), cu fiecare mesaj, semnătura, contorul și ce nu știm.

**Ce s-a construit** (`drill/run_stories.sh`, pagina `/story?case=cargo`, valorile în `drill/README.md`):

1. Containerul [exemplu] stă în curtea frigorifică din Constanța la -18 °C. Cutia trimite semnat la 15 minute, în formatul real v1 prin decodorul real: temperatura, lumina din container (ușa) și indicatorul OSNMA.
2. 02:40–02:52: ușa se deschide 12 minute în terminal, neplanificat, cât terminalul are custodia.
3. Pe mare, la 07:00, alimentarea unității cade (~1 °C/h). Între 07:20 și 08:20 sosesc mesaje false „-18 °C”: trei cu semnătura greșită și unul repetat, toate respinse. La 08:00, poziția sare pe uscat și apoi se învârte în cerc, iar OSNMA eșuează (tiparul Spire).
4. Avertizare de tendință la 07:45; Ana sună nava la 08:05; la 08:40 unitatea e reconectată. Temperatura nu trece de -15 °C; fără noi, ~-6 °C la sosire.
5. Watch: containerul ca țintă „cutia de teren”, cu benzile semnătură, marfă, temperatură, ușă și contor. Export: jurnalul de custodie (MD și JSON), cu lanț de hash-uri SHA-256, încă nesemnat cu o cheie a noastră.

Diferențe față de propunere: poziția nu e semnată în mesajul v1 (doar indicatorul OSNMA); un format v2 pentru marfă ar trebui să o includă. Nu am folosit detecțiile radar Sentinel-1 în această poveste.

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

| | Use case 1: wind farm | Use case 2: sensitive cargo at sea |
| --- | --- | --- |
| **GNSS risk** | time: logs, protection, event order | position: navigation, reported route, where the cargo was |
| **Role of the box** | path independent of SCADA, at the farm substation | tracking without cellular coverage, on a container or vessel |
| **Signed data** | turbine status, power supply, access, time | position, temperature, door, shock |
| **Check from space** | wind (weather data; offshore: Sentinel-1 OCN), CAMS solar radiation for PV | OSNMA, route coherence, Sentinel-1 radar detections |
| **Output** | alert + NIS2 report draft (24 h) | alert + chain-of-custody log for insurer, customer, authority |
| **Who pays** | farm operator (OT, security, operations); insurer influences | cargo owner or trader; shipowner or reefer operator; cargo insurer |
| **Pricing** | monthly per site | per container or per voyage |
| **Mounting** | fixed | mobile |
| **Demo today** | **yes**: the Dobrogea wind-farm drill and the story "Mihai's night" (`/story?case=wind`; simulated, labelled) | **yes, built** (28 Nov): Ana's story (`/story?case=cargo`; simulated, labelled) |

The port is where they meet: cargo changes custody at the terminal, and the terminal is itself a fixed site with GNSS and NIS2.

### Use case 1: wind farm with jammed or spoofed remote monitoring

- **Character [example]:** Mihai, night dispatcher for a Dobrogea wind farm.
- **Attack on three paths:** (1) the SCADA link is jammed or cut: blind operator; (2) forged data: SCADA looks normal while turbines stop,
  are forced or fail; (3) spoofed GPS time: wrong logs, protection and event order. Why it isn't noticed: the outage looks ordinary, false data
  looks normal, false time raises no error.
- **Precedent (official source):** on 24 February 2022, after a satellite service outage, about 5,800 wind turbines could no longer be maintained
  remotely; they kept running autonomously, and grid stability was probably not affected ([BSI, IT security situation report 2022](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/Lageberichte/Lagebericht2022.pdf?__blob=publicationFile&v=8)).
  BSI does not name the manufacturer; "Enercon" and "11 GW" come from a secondary source (Power Technology, citing Handelsblatt).
- **TrueSignal:** the box at the substation sends signed values over Kineis, separate from SCADA; if SCADA is silent or disagrees, alert. The
  sensor flags jamming or spoofed time. Plausibility from space: weather wind onshore (source [unverified]), Sentinel-1 OCN wind offshore, CAMS for
  PV. Response: backup clock, field team, isolate the link, NIS2 report within 24 h.
- **Without / with [example]:** 03:00, SCADA shows normal → the box says, signed, "4 turbines stopped": alert. Next day, logs with wrong times →
  a signed timeline that becomes the 24-hour NIS2 draft.
- **Buyer:** farm operator; insurer influences. **Avoids:** lost production, damage, NIS2 fines.
- **Feasibility:** components are on the market; we add integration and analysis. The Dobrogea drill already shows it (forged and replayed
  messages rejected, covered sensor vs CAMS). Built on 28 Nov (simulated): "Mihai's night" on `/story?case=wind`. SCADA goes silent while the signed box keeps reporting (~12 MW): "Operator blind, site alive". The station's GPS time is pulled ~1 µs/min away from OSNMA-authenticated Galileo time (warning above 1 µs, alert above 10 µs, up to ~30 µs). Response: clock on holdover, NIS2 draft. Still missing: real SCADA, the physical time sensor, wind (the drill sensor measures light).

### Use case 2: sensitive cargo at sea (crude, grain, reefer)

- **Character [example]:** Ana, logistics lead at a trader shipping frozen meat at -18 °C from Constanța.
- **Risks:** spoofed position (ships east of Constanța appeared on land or circling on AIS almost daily in spring 2025, Spire); hidden
  ship-to-ship transfers (Windward describes shadow-fleet AIS manipulation, with examples outside the Black Sea; a Black Sea source is
  [unverified]); forged or cut cargo telemetry (the reefer reports -18 °C but thawed; a door opens unseen); the dispute afterwards.
- **TrueSignal:** a box on the container or vessel with OSNMA GNSS, Kineis (Kinéis' own asset-tracking claims [unverified]) and cargo sensors;
  every message signed and numbered; position checked by OSNMA, route coherence and Sentinel-1 radar; output: a trusted chain-of-custody log
  plus real-time alerts.
- **Without / with [example]:** the tracker says -18 °C → the signed log shows -6 °C and a 12-minute door opening at 02:40; the claim starts
  from the log instead of a months-long dispute.
- **Buyers:** cargo owners and traders, shipowners and reefer operators, cargo insurers. **Pricing:** per container or per voyage.
- **Feasibility:** trackers exist; authentication and evidence are new. **Cargo demo built** (28 Nov, simulated): `/story?case=cargo`. Door opened 12 minutes in the
  terminal; reefer power lost at sea; fake "-18 °C" messages rejected (3 bad signatures, 1 replay); the position jumps onto land and circles, OSNMA
  fails; a rising-temperature warning leads Ana to call the vessel and the cargo never goes above -15 °C. Watch page and hash-chained custody log (MD, JSON).
