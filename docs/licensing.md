# TrueSignal: licențele surselor și uzul comercial

Sâmbătă, 28 noiembrie 2026. Ce surse pot intra într-un produs comercial și care cer un acord sau o înlocuire. Fiecare rând are linkul la
termenii oficiali. **Nu e o opinie juridică** (vezi nota de la final).

**Cum citești**
- **Citit:** am citit textul termenilor azi (pagina sau PDF-ul, extras local). Citatele sunt scurte și exacte.
- **Necitit / nedeclarat:** termenii nu s-au putut citi sau sursa nu declară nimic. Nu presupunem nimic.

## 1. Tabelul

| Sursă | Ce folosim | Licența sau termenii | Uz comercial | Atribuire și alte obligații | Stare |
| --- | --- | --- | --- | --- | --- |
| **Copernicus Sentinel** (Sentinel-1, Sentinel-2) | produsele Sentinel-2 verificate (COP); Sentinel-1 indirect, prin GFW; Sentinel-1 OCN (vânt, la energie) | [Legal notice on the use of Copernicus Sentinel Data and Service Information](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice), în baza Reg. delegat (UE) 1159/2013: „free, full and open access”; folosire liberă pentru reproducere, distribuire, comunicare publică, adaptare și combinare, „in so far as it is lawful” | **da**: legea nu îl limitează; excepții rare: securitate, drepturi ale terților, risc de întrerupere a serviciului | „Copernicus Sentinel data [Year]”; pentru date modificate, notă de modificare. Fără garanții; utilizatorul renunță la pretenții de daune față de UE | citit (PDF-ul notei legale) |
| **Copernicus Data Space Ecosystem** (portalul) | catalogul OData, sumele de control, Traceability | [Terms and conditions](https://dataspace.copernicus.eu/terms-and-conditions): datele Sentinel „on a free, full and open basis”, guvernate de nota legală de mai sus; **conținutul portalului** (texte, imagini) „intended for non-commercial use”; cont obligatoriu | **da** pentru datele Sentinel; nu pentru conținutul editorial al portalului | cont de utilizator; fără garanție de disponibilitate | citit |
| **Copernicus CAMS** (Atmosphere Data Store) | radiația solară McClear și all-sky | [Licence to Use Copernicus Products, v1.2](https://apps.ecmwf.int/datasets/licences/copernicus/): „free of charge, worldwide, non-exclusive, royalty free and perpetual”; acces „for any purpose in so far as it is lawful”. `cams/README.md` notează și CC-BY 4.0 la descărcarea din ADS | **da** | atribuire vizibilă: „Generated using Copernicus Atmosphere Monitoring Service information [Year]” (sau „Contains modified…”); în publicații, că nici Comisia, nici ECMWF nu răspund de utilizare. Fără garanții | citit |
| **Galileo Open Service** | semnalul și datele de navigație | [Galileo OS SDD, ediția 1.3, noiembrie 2023](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OS-SDD_v1.3.pdf): „a free of charge global ranging, positioning and timing service”; disclaimer de răspundere | **da** (serviciu gratuit; documentul nu îl limitează) | fără garanție de serviciu; UE nu răspunde de daune | citit (PDF extras local) |
| **Galileo OSNMA** | autentificarea datelor de navigație | [Galileo OSNMA SDD, ediția 1.0, iulie 2025](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf): „can only be used for non-safety critical purposes”, dacă nu e completat de sisteme certificate; „not meant to offer any service guarantee” | **da**, pentru uz care nu ține de siguranța vieții | **nu-l vindem ca sistem de siguranță a vieții**; fără garanție de serviciu | citit (PDF extras local) |
| **EGNOS prin EDAS** | mesajele de integritate (azi simulate) | [EDAS SDD, ediția 3.0](https://edas-maritime.gsc-europa.eu/sites/default/files/documents/egnos_edas_sdd_in_force.pdf): „EDAS is free of charge and can only be used for non-safety critical purposes”; acces pentru utilizatori înregistrați din statele UE și din Norvegia, Elveția, Islanda | **neinterzis explicit** în textul citit; nu am găsit o clauză despre servicii comerciale cu valoare adăugată. **De confirmat cu helpdesk-ul EGNOS** | cont aprobat; non-safety-critical; fără garanție de serviciu | citit (PDF extras local) |
| **galmon** (fluxul public Galileo) | fluxul OSNMA folosit azi | [galmon.eu](https://galmon.eu/) și [github.com/berthubert/galmon](https://github.com/berthubert/galmon): software GPL-3.0; **nicio licență sau condiție declarată pentru date** | **nedeclarat** | — | citit; termeni pentru date: inexistenți |
| **OSNMAlib** | biblioteca de verificare OSNMA | [EUPL-1.2](https://interoperable-europe.ec.europa.eu/collection/eupl/eupl-text-eupl-12) (fișierul `LICENSE` din `galileo/vendor/OSNMA`). Definiția „Distribution or Communication” include „providing access to its essential functionalities” altor persoane ([text EUPL-1.2](https://eupl.eu/1.2/en/), pagină neoficială; textul oficial nu s-a încărcat) | **da**, cu copyleft | dacă **modificăm** OSNMAlib și oferim funcțiile lui altora, inclusiv ca serviciu online, codul modificat se publică sub EUPL-1.2 (art. 5). Folosită nemodificată, ca bibliotecă separată: de confirmat de jurist | citit (licența locală; definiția din pagina neoficială) |
| **adsb.lol** | integritatea ADS-B (NIC/NACp) | [API docs](https://www.adsb.lol/docs/open-data/api/): „license: ODbL 1.0”; fără cheie 500 de cereri/zi/IP; chei gratuite de 1.000/zi (cerere) sau 7.200/zi (pentru cine trimite date în rețea); planuri de sponsor până la 360.000/zi (preț nepublicat). [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), s. 3.1: „These rights explicitly include commercial use”. Codul API-ului: BSD-3-Clause; repository-ul API-ului e arhivat din 19.11.2026 | **da** (ODbL) | o alertă e o „Produced Work”: cere nota de atribuire (s. 4.3), nu share-alike, cât timp nu copiem o parte substanțială într-o bază nouă (s. 4.5 b). Atribuire: „ADS-B data: adsb.lol, ODbL 1.0”. Date „as is” ([privacy-license](https://www.adsb.lol/docs/privacy-license)) | citit |
| **NOAA SWPC** (Kp) | indicele Kp | după `adsb/README.md`: fără atribuire obligatorie; nu se sugerează aprobarea NOAA | probabil da (date publice ale guvernului SUA) | — | preluat din README-ul modulului; necitit azi |
| **GPSJam** | rezumatul zilnic (opțional) | licența datelor **nedeclarată** (`adsb/README.md`) | **nu presupunem** | „GPSJam.org (John Wiseman)” | nedeclarat |
| **Global Fishing Watch** | navele fără AIS din Sentinel-1 | [API licence and rate limits](https://globalfishingwatch.org/our-apis/documentation/docs/license-rate-limits): „intended for non-commercial use”, CC BY-NC 4.0; contul e pentru organizații care susțin „the sustainable use of ocean resources”; dreptul de folosire poate fi revocat oricând. [Terms of use](https://globalfishingwatch.org/terms-of-use/): pentru scop comercial, „please contact us” | **nu, fără acord** | „Powered by Global Fishing Watch.” cu link; tokenul nu se partajează | citit |
| **Kinéis** | conectivitatea satelit IoT a cutiei de teren | [kineis.com](https://kineis.com/), [FAQ](https://kineis.com/faq/): dispozitivul trebuie „certifié par Kinéis”; **niciun preț public** | **da, plătit**, prin contract (prețul la cerere) | dispozitiv certificat | citit; prețul nepublicat |

## 2. Concluzia: ce poate intra în produsul comercial

| Categorie | Surse | Ce facem |
| --- | --- | --- |
| **Pot intra, cu atribuire** | Copernicus Sentinel (inclusiv Sentinel-1 OCN), CAMS, Galileo OS și OSNMA (non-safety-critical), adsb.lol (ODbL, cu nota pe fiecare alertă publicată) | atribuirile în dashboard, în fișa verdictului și în raportul NIS2; formularea „nu e sistem de siguranță a vieții” în contract |
| **Pot intra, de confirmat** | EGNOS prin EDAS (gratuit, non-safety-critical; uzul comercial neinterzis explicit), OSNMAlib (EUPL-1.2: obligațiile la modificare și la folosirea ca serviciu), NOAA Kp | întrebare scrisă la helpdesk-ul EGNOS; jurist pentru EUPL; sau OSNMA calculat direct de receptorul de pe loc |
| **Cer acord sau înlocuire** | **Global Fishing Watch** (necomercial), **galmon** (date fără licență), **GPSJam** (licență nedeclarată) | GFW: cerere de licență comercială sau detecție proprie pe Sentinel-1 din CDSE. galmon: în produs îl înlocuiesc **receptoarele noastre de pe loc** (care sunt oricum produsul); altfel, acordul autorului. GPSJam: doar context intern, nu în produs |
| **Plătite** | Kinéis (conectivitate), receptoarele GNSS | costuri directe pe loc, în prețul abonamentului |
| **Dependență de luat în calcul** | adsb.lol: cotele zilnice și un API care se schimbă (repository arhivat) | pe termen lung: un receptor ADS-B de 1090 MHz la fiecare loc ar trimite date în rețea, ar da cheia de 7.200 de cereri/zi și ar îmbunătăți acoperirea pentru toți [idee, nevalidată] |

**Pe scurt:** nivelul gratuit (date publice) poate merge comercial cu atribuire, **fără GFW, galmon și GPSJam**, care cer acord sau
înlocuire. Produsul plătit (senzorii de pe loc) nu depinde de ele.

## 3. Ce n-am putut citi

- Textul oficial EUPL-1.2 de pe site-ul Comisiei (am folosit `LICENSE` din repo și o pagină neoficială pentru definiție).
- Regulamentul (UE) 1159/2013 pe EUR-Lex (pagina n-a răspuns); am folosit nota legală a Comisiei, care îl citează.
- Termenii comerciali Kinéis și prețul planurilor de sponsor adsb.lol.
- Condițiile de utilizare a datelor galmon: nu există pe pagini.

## 4. Notă

**Acest document nu e o opinie juridică.** E un rezumat făcut de echipă, din textele publice, pe 28 noiembrie 2026. Înainte de orice
contract cu un client, **un jurist trebuie să confirme** concluziile, mai ales la EUPL-1.2, ODbL, EDAS și la orice sursă folosită
pentru siguranța oamenilor.

---

## English summary

- **Can go into the commercial product, with attribution:** Copernicus Sentinel data (free, full and open; "Copernicus Sentinel data
  [Year]"), CAMS (ECMWF licence, free for any lawful purpose; attribution required), Galileo Open Service and OSNMA (free; **non-safety-
  critical use only**), adsb.lol (ODbL 1.0 explicitly allows commercial use; alerts are produced works needing an attribution notice).
- **To confirm:** EDAS (free, non-safety-critical; commercial use not explicitly addressed), OSNMAlib (EUPL-1.2: modified code offered
  as a service must be published), NOAA Kp.
- **Need an agreement or a replacement:** Global Fishing Watch (non-commercial, CC BY-NC 4.0), galmon (no data licence stated), GPSJam
  (no licence stated). In the product, on-site receivers replace galmon.
- **Paid:** Kinéis connectivity (no public price), GNSS receivers.
- **Not legal advice; a lawyer must confirm before any customer contract.**
