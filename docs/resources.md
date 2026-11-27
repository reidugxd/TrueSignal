# Surse de învățat pentru TrueSignal

Lista de research pentru echipă: GNSS, Galileo, EGNOS, Copernicus, senzori și satelit IoT, business.
Trainingurile marcate „pagina de unelte” sunt pe <https://www.cassini.eu/hackathons/node/104>.

## GNSS de la zero

- [Navipedia (ESA)](https://gssc.esa.int/navipedia/): enciclopedia GNSS, cu semnale, erori, SBAS și autentificare.
- Trainingul „Introduction to Galileo & EGNOS” (pagina de unelte).
- [Cursul Galileo de la GNSS Asia (PDF)](https://storage.googleapis.com/taikai-storage/others/2df7aaf0-30c1-11ec-95d9-fb56bb061628Galileo%20Hackathons_Open%20Online%20Course.pdf)
- [White paper despre măsurătorile GNSS brute](https://www.gsa.europa.eu/system/files/reports/gnss_raw_measurement_web_0.pdf): cum vede un receptor semnalul.
- [Cum se citesc performanțele GNSS pe Android, cu aplicația GPSTest (PDF)](https://www.gsa.europa.eu/sites/default/files/understanding_gnss_performance_on_android_using_the_gps_testc_app.pdf)
- [GNSS Market Report (EUSPA)](https://www.gsa.europa.eu/market/market-report)

## Galileo, OSNMA și EGNOS

- [Documentele de referință Galileo și EGNOS (GSC)](https://www.gsc-europa.eu/electronic-library/programme-reference-documents): definițiile serviciilor și ghidurile OSNMA pentru receptoare.
- [OSNMA: necesar, dar nu suficient (InsideGNSS)](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/): limitele.
- [Atacuri practice asupra OSNMA (arXiv, preprint)](https://arxiv.org/html/2501.09246v1)
- [OSNMAlib, biblioteca folosită în `galileo/`](https://github.com/Algafix/OSNMA)
- [OSNMA la u-blox](https://www.u-blox.com/en/technologies/osnma-galileo-spoofing) și [la Septentrio (GPS World)](https://www.gpsworld.com/septentrio-brings-osnma-anti-spoofing-security-to-market/): receptoare comerciale cu OSNMA.
- [Situl EGNOS](https://egnos.gsc-europa.eu/), [EDAS, accesul la datele EGNOS](https://eu-space.europa.eu/satellite-navigation/egnos/egnos-data-access-service-edas), [specificația EDAS](https://egnos.gsc-europa.eu/node/146) și [portalul EDAS maritim](https://edas-maritime.gsc-europa.eu/node/10014).

## Copernicus

- Trainingurile „Intro to Copernicus Data Space Ecosystem”, „Intro to Copernicus Browser”, „Intro to openEO” și „Intro to Jupyter Notebooks” (pagina de unelte).
- [Ghidul de acces la date Copernicus (PDF)](https://www.cassini.eu/hackathons/sites/default/files/2022-11/Copernicus%20Data%20Access%20-%20Onepager%20%28EUSPA%29.pdf)
- [Documentația CDSE](https://documentation.dataspace.copernicus.eu) și [Copernicus Data Space Ecosystem](https://dataspace.copernicus.eu/)
- [Catalogul de algoritmi APEx (ESA)](https://algorithm-catalogue.apex.esa.int/): procesări gata făcute pe CDSE.
- [FlyPix AI](https://flypix.ai/): analiza imaginilor fără cod, oferită de hackathon.
- [Atmosphere Data Store (CAMS)](https://ads.atmosphere.copernicus.eu): radiația solară folosită în `cams/`.
- [Seturile de date EO Dashboard](https://eodashboard.org/oceans) (ocean, atmosferă, economie).

## Senzori și satelit IoT

- Trainingul „IoT Challenge & Satellite Connectivity” (pagina de unelte).
- [Conectivitatea Kineis](https://www.kineis.com/en/spatial-iot-connectivity/)
- [Codul exemplu AllThingsTalk pentru hackathon](https://github.com/allthingstalk/cassini-hackathons)
- [Grove Beginner Kit (Seeed wiki)](https://wiki.seeedstudio.com/Grove-Beginner-Kit-For-Arduino/): senzorii de pe placă, inclusiv versiunea nouă a kitului.

## Securitate (pentru `docs/threat-model.md`)

- [SPARTA (Aerospace Corp.)](https://sparta.aerospace.org) și [SPACE-SHIELD (ESA)](https://spaceshield.esa.int/)
- [Falsificarea timpului GPS în rețeaua electrică (GPS World)](https://www.gpsworld.com/wirelessinfrastructuregoing-against-time-13278/) și [cercetarea Illinois](https://iti.illinois.edu/credc/researchactivity/robust-and-secure-gps-based-timing-power-systems)

## Contextul Mării Negre și reglementări

- [EASA: întreruperi și falsificări GNSS](https://www.easa.europa.eu/en/domains/air-operations/global-navigation-satellite-system-outages-and-alterations)
- [Gen. Gheorghiță Vlad despre interferența GNSS (Newsweek România, mai 2025)](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania)
- [Raportul Spire despre Marea Neagră](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/) (pagina nu s-a deschis automat, de citit în browser).
- [Drona de lângă Neptun Alpha, august 2026 (Maritime Executive)](https://maritime-executive.com/article/romanian-forces-destroy-russian-drone-near-black-sea-gas-project)
- [Neptun Deep: primul gaz în prima jumătate a lui 2027 (Romania Insider)](https://www.romania-insider.com/omv-petrom-romgaz-confirm-production-neptun-deep-offshore)
- [NIS2 în România (Clifford Chance)](https://www.cliffordchance.com/briefings/2025/12/navigating-nis2-cybersecurity-compliance-obligations-for-romanian-companies.html), [înregistrarea NIS2 (CMS)](https://cms.law/en/rou/legal-updates/romania-launches-orders-to-implement-the-nis2-framework-30-day-registration-deadline-in-effect)
- [Directiva CER în România (DLA Piper)](https://www.dlapiper.com/en-de/insights/publications/2026/07/deadline-approaching-for-identification-of-critical-entities-in-romania)

## Business și pitch

- [Business Design Playbook (PDF)](https://www.cassini.eu/hackathons/sites/default/files/2024-11/Business%20Design%20Playbook_update.pdf)
- [Participant Playbook (PDF)](https://www.cassini.eu/hackathons/sites/default/files/2026-10/Participant%20Playbook_12th%20CASSINI%20Hackathon.pdf)
- Trainingurile „CASSINI Hackathon - Business Model Workshop”, „How to perfect your pitch” și „How to win the hackathon” (pagina de unelte).
- [Codul echipelor din edițiile trecute](https://github.com/cassinihackathons)
