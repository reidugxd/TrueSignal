# Bruiajul GNSS: ce vedem, ce nu vedem (fișă de 5 minute)

Pentru întrebarea: „Detectați tipul de bruiaj (spot, sweep, barrage)? Pe ce benzi? Cum?”
Versiunea în engleză: [jamming-faq.en.md](jamming-faq.en.md). Verificat pe 28.11.2026. Ce n-am putut verifica e marcat **[neverificat]**.

## 1. Răspunsul de 30 de secunde

> „Nu, azi nu vedem tipul de bruiaj. Ca să-l vezi, trebuie să asculți spectrul radio pe loc, iar noi nu avem încă un
> receptor în port. Vedem **efectele** bruiajului, din surse independente: avioanele din zonă își pierd integritatea
> poziției GPS pe L1, 1575,42 MHz (ADS-B, date reale), autentificarea Galileo OSNMA pe E1 se oprește, iar EGNOS marchează
> sateliți nesiguri. Când cel puțin două surse se degradează în aceeași fereastră, dashboard-ul spune „interferență GNSS
> probabilă” la acel loc, de când durează și cât de multe avioane sunt afectate. Tipul (CW, chirp, zgomot) și locul sursei
> vin cu senzorul de la sol: un receptor cu monitor de interferență, ca u-blox F9 sau Septentrio, sau un SDR. Cu 2–3
> senzori estimăm și de unde vine. Asta e următorul pas.”

Pe scurt: **detectăm că există interferență și unde o simt utilizatorii; nu clasificăm semnalul și nu localizăm emițătorul.**

## 2. Ce detectăm azi

| Sursă | Banda | Frecvența | Cum o vedem | Real sau simulat |
| --- | --- | --- | --- | --- |
| ADS-B (`adsb/`) | GPS L1 (avionica folosește L1 C/A) | 1575,42 MHz | avioanele raportează NIC (raza de integritate) și NACp (precizia). Degradat = NIC < 7 sau NACp < 8. Pe zonă: `(degradate − 1) / avioane cu integritate`, `warning` > 2 %, `alert` > 10 % cu minimum 10 avioane și 3 degradate. Kp (NOAA) marchează o cauză posibil naturală | **real** (adsb.lol + NOAA SWPC), rază 150 NM. Pe 28.11, 08:53 UTC: `warning`, 2 din 24 avioane |
| Galileo OSNMA (`galileo/`) | Galileo E1-B | 1575,42 MHz | OSNMAlib verifică tag-urile criptografice ale mesajelor de navigație. Eșec = `alert`; date care dispar după un `ok` contează ca degradare la corelare | **real, dar nu din port:** o înregistrare Septentrio (12.12.2025) și fluxul galmon (receptoarele rețelei). Nu avem receptor în Constanța |
| EGNOS (`egnos/`) | SBAS pe L1 (augmentare GPS) | 1575,42 MHz | MT0 („Don't use”) sau UDREI 15 („Do Not Use”) pe un satelit GPS vizibil = `alert` | **simulat**, în formatul real EMS, până se aprobă contul EDAS |
| Nave fără AIS (`maritime/`) | AIS e pe VHF, nu GNSS | VHF maritim, canalele AIS ≈ 162 MHz **[neverificat pe ITU-R M.1371]** | radarul Sentinel-1 vede nava, dar AIS nu o declară (Global Fishing Watch). **Indiciu indirect**, nu o măsurătoare de bruiaj | **real**, dar cu 3–5 zile întârziere |

**Corelarea** (`dashboard/verdict.py`, funcția `correlate`): pe un loc, într-o fereastră de 30 de minute, cel puțin 2 surse
degradate din {`galileo`, `egnos`, `maritime`, `adsb`} dau „interferență GNSS probabilă”. Cu 2 surse încrederea e `medium`,
cu 3 sau mai multe e `high`. Ce dă: **locul** (portul sau parcul eolian), **de când** (primul eveniment degradat) și
**intensitatea** (câte surse, ce procent din avioane, pozițiile avioanelor degradate pe hartă).

Limite cinstite ale fiecărei surse:
- **ADS-B** vede interferența la altitudinea avioanelor, nu la sol în port. Un bruiaj mic la sol poate să nu ajungă la avioane.
- **OSNMA** azi arată mecanismul: un `ok` pe galmon înseamnă că semnalul primit de rețea e autentic, nu că semnalul din port e curat.
- **EGNOS** spune dacă *sistemul* GPS e de încredere (sateliți, ceasuri), măsurat de stațiile EGNOS. **Nu vede bruiajul local.**
  E util ca să separăm „problemă la satelit” de „problemă la noi”.
- **Navele fără AIS** pot avea multe cauze (AIS oprit, navă militară, potrivire ratată). Le folosim doar ca indiciu.

## 3. Benzile GNSS

| Semnal | Frecvența centrală | Cine îl folosește |
| --- | --- | --- |
| GPS L1 (C/A, L1C) | 1575,42 MHz | toată lumea: telefoane, nave, avioane (avionica certificată folosește azi GPS L1 C/A + SBAS L1) |
| Galileo E1 (OS, OSNMA) | 1575,42 MHz | aceeași bandă ca GPS L1. **OSNMA e doar pe E1-B** |
| GPS L2 (L2C) | 1227,60 MHz | receptoare profesionale și de topografie (RTK) |
| GPS L5 | 1176,45 MHz | receptoare moderne pe două frecvențe; banda e rezervată siguranței aviației |
| Galileo E5a | 1176,45 MHz | aceeași frecvență ca GPS L5; viitorul SBAS DFMC al aviației (L1/E1 + L5/E5a) |
| Galileo E5b | 1207,14 MHz | receptoare multi-frecvență |
| Galileo E5 (AltBOC, E5a+E5b) | 1191,795 MHz | receptoare de înaltă precizie |
| Galileo E6 | 1278,75 MHz | High Accuracy Service; în viitor autentificarea semnalului (SAS, pe E6-C) |

Surse: [Navipedia, GPS Signal Plan](https://gssc.esa.int/navipedia/index.php?title=GPS_Signal_Plan),
[Navipedia, Galileo Signal Plan](https://gssc.esa.int/navipedia/index.php/Galileo_Signal_Plan) (tabelul 1; Navipedia spune
că ICD-ul prevalează). Documentele primare: [Galileo OS SIS ICD v2.1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo_OS_SIS_ICD_v2.1.pdf)
și [IS-GPS-705](https://archive.gps.gov/technical/icwg/IRN-IS-705J-003.pdf); PDF-urile n-au putut fi citite automat, deci
frecvențele sunt luate din Navipedia **[ICD-ul necitit de noi]**. E1 = 1575,42 MHz e confirmat și în
[OSNMA SDD 1.0, §2.1.2.2](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf).
EGNOS V3 adaugă serviciul DFMC pe L1 și L5 pentru GPS și Galileo ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/egnos-v3-contracts));
data de pornire a serviciului L5 nu e clară în sursele găsite **[neverificat]**.

**De ce contează pentru client:**
- Bruiajele ieftine lovesc mai ales L1 (vezi secțiunea 4). Un receptor doar pe L1 pierde tot. Un receptor pe două
  frecvențe (L1/E1 + L5/E5a) poate rămâne cu o bandă **dacă** bruiajul e pe o singură bandă.
- Bruiajul militar poate acoperi toate benzile: balonul InSpace lansat din Constanța (august 2024) a măsurat bruiaj pe L1,
  L2 și L5 ([Spire](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/),
  o singură sursă). Deci două frecvențe ajută, dar nu sunt o garanție.
- Recomandarea pentru un terminal: receptor multi-frecvență, multi-constelație, cu OSNMA și cu monitor de interferență.
  Asta e exact senzorul din roadmap.

## 4. Tipurile de bruiaj

| Tip | Ce face | Pe spectrogramă (frecvență × timp) | Cum se detectează | Cât de des |
| --- | --- | --- | --- | --- |
| **Spot / CW** (ton continuu, bandă îngustă) | un singur ton, puternic, pe frecvența semnalului | o linie verticală subțire, fixă | AGC scade; un vârf îngust în spectru; indicatorul CW al receptorului (u-blox `jamInd` e făcut pentru CW). Se taie ușor cu un filtru notch | la STRIKE3 apare ca o clasă proprie („narrow band at L1 carrier”) **[frecvența relativă neverificată]** |
| **Sweep / chirp** (ton care mătură banda) | un ton care urcă liniar pe o porțiune a benzii și o ia de la capăt, foarte repede și repetat (lățimea și perioada exacte **[neverificate]**) | dinți de fierăstrău sau triunghiuri care se repetă | AGC scade; spectru lățit în jurul L1; pe spectrogramă se vede forma și perioada măturării. Filtrul notch nu ajunge; trebuie tehnici de bandă largă (Septentrio WBI) | **cel mai comun la bruiajele ieftine** („personal privacy devices”): din 18 bruiaje comerciale testate, toate foloseau un ton măturat, majoritatea chirp liniar ([Mitch et al., ION GNSS 2011](https://radionavlab.ae.utexas.edu/images/stories/files/papers/Signal%20Characteristics%20Civil%20GPS%20Jammers_Mitch.pdf); procentele vin dintr-un rezumat [GPS World](https://www.gpsworld.com/gnss-systeminnovation-know-your-enemy-12475/)). Măturarea triunghiulară e „foarte des detectată” în rețeaua STRIKE3 ([Inside GNSS, 2018](https://insidegnss.com/gnss-solutions-july-august-2018/)) |
| **Barrage / zgomot de bandă largă** | zgomot pe toată banda (sau pe mai multe benzi) | o bandă lată, uniformă, „ceață” continuă | AGC scade mult; podeaua de zgomot crește pe toată banda; C/N0 scade pe toți sateliții deodată. Greu de filtrat | tipic pentru echipamente de război electronic, mai puternice. Nu avem o cifră pentru Marea Neagră **[neverificat]** |
| **Pulsat** | impulsuri scurte, puternice | linii orizontale scurte, repetate | AGC și C/N0 sar periodic; *pulse blanking* | sursa obișnuită pe L5/E5 nu e un atac, ci radiofarurile aviatice DME/TACAN (962–1213 MHz) ([Politecnico di Torino, IET RSN 2013](https://iris.polito.it/retrieve/handle/11583/2525487/61749/IET-RSN.2013.0198.pdf)); contează mai ales la altitudine |

Cum arată un chirp pe spectrogramă: un ton a cărui frecvență crește liniar și apoi revine la început, repetat
([Mitch et al., ION GNSS 2012, preprint](https://gps.mae.cornell.edu/Mitch_Civ_GPS_Jam_Sig_Track_Geo_IONGNSS_2012_preprint.pdf)).
Din același set din 2011 (rezumatul GPS World): toate bruiajele loveau L1, șase și L2, niciunul L5.
Cifrele exacte (perioade în µs, lățimi în MHz) nu le-am citit în articolul original **[neverificat]**.

Clasificatorul STRIKE3 are cinci clase de amenințări de referință: măturare largă și rapidă, semnal îngust pe purtătoarea
L1, măturare triunghiulară, măturare triunghiulară „în val” și măturare „tick” ([Inside GNSS, 2018](https://insidegnss.com/gnss-solutions-july-august-2018/)).

### Bruiaj, falsificare, retransmitere: cum se deosebesc

| | Bruiaj (jamming) | Falsificare (spoofing) | Retransmitere (meaconing) |
| --- | --- | --- | --- |
| Ce face | acoperă semnalul cu zgomot | trimite semnale GNSS false, ca receptorul să calculeze altă poziție sau alt timp | captează semnalul real și îl retransmite cu întârziere |
| Ce vede receptorul | pierde sateliții, C/N0 cade, AGC cade, **fără poziție** | poziție **validă, dar greșită**; C/N0 adesea prea bun, AGC anormal | poziție și timp deplasate; datele de navigație sunt autentice |
| Ce vede TrueSignal azi | ADS-B: NIC/NACp cad. OSNMA: datele dispar (`unknown` după `ok`) | OSNMA: tag-uri invalide = `alert` (dacă atacatorul falsifică datele). ADS-B: doar spoofing-ul grosolan | **nimic din OSNMA**: datele sunt autentice, deci trec. Cere măsurători de timp locale |

Surse: [EASA SIB 2022-02R4](https://ad.easa.europa.eu/blob/EASA_SIB_2022_02R4.pdf/SIB_2022-02R4_1) (bruiajul e evident,
falsificarea e mai greu de detectat), [OSNMA Receiver Guidelines 1.3, anexa D](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf)
(consistența AGC – C/N0, RAIM, salturi de timp), [Inside GNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)
(test real: bruiaj, apoi retransmitere, iar receptorul OSNMA raportează navigația autentificată). Detalii în
[research/technical.md](research/technical.md), §„Cele trei atacuri”.

**Atenție:** bruiajul vine adesea **înaintea** falsificării: atacatorul bruiază ca receptorul să piardă semnalul real, apoi
îl prinde pe cel fals. Un episod de bruiaj e deci un motiv să verifici și poziția de după.

## 5. Ce nu facem azi, și de ce

- **Nu ascultăm spectrul.** Nu avem receptor GNSS sau SDR la Constanța (hardware-ul hackathonului e un kit Arduino și un
  modem Kineis, fără GNSS). Fără eșantioane radio nu există spectrogramă, deci nici tip de bruiaj.
- **Nu măsurăm puterea și nici raza bruiajului.** Pentru asta trebuie AGC și C/N0 de la un receptor pe loc.
- **Nu localizăm emițătorul.** Pozițiile avioanelor degradate arată unde *se simte* interferența, nu unde e sursa.
- **Nu deosebim sigur bruiajul de falsificare** când vin amândouă. Verdictul spune „interferență GNSS”, nu „bruiaj chirp”.
- **Nu vedem retransmiterea** (meaconing).
- **EGNOS e simulat** până la aprobarea EDAS. **OSNMA nu e în port**, ci pe înregistrare și galmon.
- De ce nu am pus totuși un SDR: regula noastră e „fără emisii, doar înregistrări și simulări” și n-am avut hardware de
  recepție GNSS la hackathon. Am preferat surse reale pe care le puteam rula azi.

## 6. Roadmap

1. **Senzorul de la sol, în cutia de teren.** Un receptor multi-frecvență cu OSNMA și monitor de interferență:
   - u-blox ZED-F9P: OSNMA din firmware HPG 1.50 (L1/L2), `UBX-MON-RF` cu AGC și indicator de bruiaj,
     **259,95 USD** placa SparkFun ([SparkFun](https://www.sparkfun.com/sparkfun-gps-rtk2-board-zed-f9p-qwiic-gps-15136.html),
     [manualul de integrare ZED-F9P](https://cdn.sparkfun.com/assets/learn_tutorials/2/7/8/1/ZED-F9P_IntegrationManual_UBX-18010802.pdf),
     [descrierea interfeței F9 HPG 1.32](https://cdn.sparkfun.com/assets/learn_tutorials/2/7/8/1/u-blox-F9-HPG-1.32_InterfaceDescription_UBX-22008968.pdf)).
     Manualul ZED-F9T spune că indicatorul `jamInd` e bun doar pentru bruiaj CW (îngust); pentru F9P n-am verificat
     **[neverificat pe F9P]**. Mesajul de spectru `UBX-MON-SPAN` nu l-am verificat **[neverificat]**.
   - Septentrio mosaic-X5: OSNMA, AIM+ (filtre notch pentru CW și bandă îngustă, WBI pentru chirp și interferențe pulsate,
     vizualizare de spectru) ([Septentrio AIM+](https://www.septentrio.com/aim),
     [nota de aplicație AIM+](https://www.navtechgps.com/wp-content/uploads/assets/1/7/AIM_application_note_aim_WP.pdf)).
     **719,95 USD** placa SparkFun, **1.195 € fără TVA** kitul de dezvoltare
     ([SparkFun](https://www.sparkfun.com/sparkfun-triband-gnss-rtk-breakout-mosaic-x5.html),
     [Septentrio](https://shop.septentrio.com/en/shop/mosaic-x5-devkit)).
   - Alternativa SDR: un SDR cu antenă GNSS activă și spectrogramă. HackRF One acoperă 1 MHz – 6 GHz
     ([Great Scott Gadgets](https://greatscottgadgets.com/hackrf/one/)); prețul nu l-am verificat. **Estimare:** zeci până
     la câteva sute de euro pentru SDR plus antenă.
   - Ordinul de preț al unui senzor complet (receptor, antenă, carcasă, alimentare, legătură): **estimare, câteva sute
     până la circa 1.500 € pe senzor**, fără instalare.
2. **Clasificarea tipului.** Din AGC, C/N0 și spectru: CW, chirp, bandă largă sau pulsat, după clasele STRIKE3 de mai sus.
   Receptoarele dau deja indicatorii; noi îi transformăm în evenimente după același contract.
3. **Localizarea cu mai mulți senzori.** Cu diferența de timp de sosire (TDOA): 2 senzori dau o hiperbolă, 3 dau un punct
   în plan ([UNOOSA/ICG, 2016](https://www.unoosa.org/pdf/icg/2016/ess2016/03.pdf);
   [UT Austin, rețea TDOA](https://repositories.lib.utexas.edu/bitstream/2152/63273/2/tdoa_based_gnss_ils.pdf)).
   Varianta ieftină folosește puterea semnalului și AGC-ul receptoarelor obișnuite, mai puțin precisă
   ([Olsson et al., arXiv 2204.13974](https://arxiv.org/abs/2204.13974)). TDOA cere ceasuri sincronizate între senzori.
4. **Același verdict.** Senzorul devine o sursă nouă (de exemplu `rf`) cu `site`, tipul și puterea în `details`. Corelarea
   rămâne aceeași: senzorul local plus ADS-B plus OSNMA pe loc dau încredere `high`, iar fișa verdictului spune și tipul.

## 7. Întrebări probabile de la experți

**„Puteți deosebi un chirp de un barrage?”**
Azi nu. Cu senzorul de la sol, da: chirp-ul are o formă repetitivă pe spectrogramă, barrage-ul ridică uniform podeaua
de zgomot. Receptoarele Septentrio îl tratează diferit deja (notch vs. WBI).

**„Pe ce bandă detectați?”**
Pe L1/E1, 1575,42 MHz, prin efecte: ADS-B (avionica pe GPS L1) și OSNMA (E1-B). EGNOS e tot pe L1. Pe L2, L5, E5 și E6
nu vedem nimic azi.

**„ADS-B nu e doar pentru avioane? Ce legătură are cu portul?”**
E un senzor gratuit și real de interferență pe L1, la altitudine. Arată că zona e bruiată acum. Nu dovedește bruiaj la sol în
port; de aceea cerem cel puțin două surse și vrem senzorul local.

**„Dacă bruiajul e local și mic, îl vedeți?”**
Probabil nu, fără senzorul la sol. ADS-B îl ratează dacă nu ajunge la avioane, iar OSNMA de azi nu e în port.

**„Cum știți că nu e o furtună solară?”**
Citim indicele Kp de la NOAA. La Kp ≥ 5, verdictul notează „cauză posibil naturală”, dar nu scade starea. EGNOS ajută și
el: dacă problema e la sateliți, o vede și EGNOS.

**„OSNMA nu vă apără de bruiaj?”**
Nu. OSNMA autentifică datele de navigație, nu protejează semnalul. Sub bruiaj, datele OSNMA dispar; noi tratăm dispariția
după un `ok` ca degradare. OSNMA ajută la falsificare, nu la bruiaj, și nu prinde retransmiterea.

**„Cât de des e bruiaj chirp vs. militar în Marea Neagră?”**
Nu avem o cifră pentru Marea Neagră pe tipuri. Studiile pe bruiaje comerciale arată că aproape toate sunt chirp. Balonul
din Constanța (2024) a văzut bruiaj pe L1, L2 și L5, ceea ce sugerează echipamente mai puternice decât bruiajele de mașină.

**„Ce costă senzorul și cât durează?”**
Plăcile cu receptor costă de la circa 260 USD (ZED-F9P) la circa 720 USD (mosaic-X5). Senzorul complet e o estimare de
câteva sute până la circa 1.500 €. Integrarea în verdict e o sursă nouă după contractul existent; durata n-am estimat-o.
