# TrueSignal: fișa tehnică verificată

Research făcut vineri, 27 noiembrie 2026, pentru întrebările tehnice probabile.

**Cum citești sursele**
- Un link simplu înseamnă că documentul a fost deschis și citit (PDF-urile au fost descărcate și căutate în text).
- **[doar în căutare]**: cifra apare doar în rezultatul unui motor de căutare sau într-o sursă secundară. Pagina nu a fost deschisă. Tratează ca neverificată.
- **[API live]**: interogare făcută de noi pe 27.11.2026 pe un API public. Oricine o poate repeta.
- **[calcul]**: calculul nostru pe cifrele din sursă, nu o cifră publicată.
- **[logurile noastre]**: ieșirea OSNMAlib din `galileo/.runs/`, pe date reale (galmon și înregistrarea Septentrio).

---

## 1. GNSS de bază, explicat simplu

### Ce măsoară un receptor

- Fiecare satelit transmite un cod și un **mesaj de navigație**. Mesajul conține **efemeridele** (orbita satelitului), corecția de **ceas** a satelitului și starea lui. La Galileo, toate astea sunt în Word Types 1–5 ale mesajului I/NAV ([OSNMA SIS ICD 1.1, tabelul 14](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SIS-ICD_in_force.pdf)).
- Receptorul măsoară momentul la care sosește codul. Diferența dintre momentul emiterii și cel al primirii, înmulțită cu viteza luminii, dă **pseudodistanța**. E „pseudo” pentru că include eroarea ceasului receptorului.
- Cu cel puțin 4 pseudodistanțe și efemeridele, receptorul rezolvă 4 necunoscute: x, y, z și eroarea propriului ceas. Iese poziția și timpul (PVT).
- Consecința pentru securitate: poziția și timpul depind de **două** lucruri, de datele de navigație (ce zice satelitul despre el) și de măsurătorile de timp (când a sosit semnalul). OSNMA protejează doar primul lucru (vezi secțiunea 2).

### Cât de slab e semnalul

| Semnal | Putere minimă la sol | Putere maximă | Sursa |
| --- | --- | --- | --- |
| Galileo E1 (E1-B + E1-C) | −157,25 dBW | −152 dBW | [Galileo OS SIS ICD 2.1, tabelul 12](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo_OS_SIS_ICD_v2.1.pdf) |
| Galileo E5a, E5b, E6 | −155,25 dBW | −150 dBW | același tabel |
| GPS L1 C/A | −158,5 dBW | | IS-GPS-200, tabelul 3-V, citat de [o sursă secundară](https://www.febo.com/pipermail/time-nuts/2014-October/086880.html) **[doar în căutare]**; site-ul gps.gov a mutat documentul (404 pe 27.11.2026) |

- −157 dBW înseamnă circa 2 × 10⁻¹⁶ W, adică sub zgomotul termic din banda semnalului. Semnalul se recuperează doar prin corelarea cu codul cunoscut.
- **[calcul]** Densitatea zgomotului termic la 290 K e kT ≈ −204 dBW/Hz. Pentru −157 dBW rezultă un C/N0 de circa 47 dB-Hz la o antenă ideală de 0 dBi. După antenă și zgomotul receptorului, valorile tipice sub cer liber sunt **în jur de 45 dB-Hz**. Un test pe teren raportează o medie Galileo E1 „peste 45 dB-Hz” aproape tot timpul ([InsideGNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)).
- De aceea un emițător de câțiva wați poate acoperi semnalul pe o zonă mare. **Nu dăm o rază în pitch:** n-am găsit o cifră oficială pentru o anumită putere.

### Cele trei atacuri

| Atac | Ce face | Ce vede receptorul | Sursa |
| --- | --- | --- | --- |
| **Bruiaj (jamming)** | interferență radio intenționată care împiedică receptorul să se sincronizeze pe semnal | pierde sateliții, C/N0 scade, AGC-ul (amplificarea automată) se schimbă brusc. Efectul e imediat și vizibil | [EASA SIB 2022-02R4, iulie 2026](https://ad.easa.europa.eu/blob/EASA_SIB_2022_02R4.pdf/SIB_2022-02R4_1) |
| **Falsificare (spoofing)** | semnale contrafăcute, ca receptorul să calculeze o poziție sau un timp greșit | nimic evident: receptorul poate raporta o poziție validă, dar falsă. EASA spune că e mai greu de detectat și mai riscant decât bruiajul | același SIB; definiția și în [OSNMA SDD 1.0, nota 2](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf) |
| **Retransmitere (meaconing)** | semnalul autentic e captat și retransmis cu întârziere | date de navigație **autentice**, deci OSNMA le validează; poziția și timpul sunt totuși deplasate | test real descris în [InsideGNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/): bruiaj puternic, apoi semnal retransmis, iar receptorul OSNMA raportează navigația ca autentificată |

- EASA numește explicit **Marea Neagră** printre zonele afectate și spune că bruiajul și falsificarea afectează și sistemele de la sol care folosesc GNSS pentru timp ([EASA SIB 2022-02R4](https://ad.easa.europa.eu/blob/EASA_SIB_2022_02R4.pdf/SIB_2022-02R4_1)).

### Cum se detectează în practică

Lista oficială din [OSNMA Receiver Guidelines 1.3, anexa D](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf), ca verificări suplimentare la OSNMA:

- **Semnal:** caută semnale „vestigiale” lângă cel urmărit (semnalul real rămâne sub cel fals); monitorizează buclele de urmărire și funcția de corelație.
- **Măsurători:** consistența dintre **AGC și C/N0** (o putere anormal de mare la intrare cu C/N0 bun e semn de emisie falsă); salturi bruște în timp; **RAIM** (măsurători care nu se potrivesc cu poziția estimată).
- **Poziție și timp:** traiectorii imposibile pentru vehicul; timpul comparat cu ceasul intern.
- **În afara receptorului:** protecție fizică pentru receptor și antenă, senzori inerțiali, mai multe antene (direcția de sosire).
- Ghidul mai spune că poziția calculată cu date OSNMA **nu e autentificată**, pentru că măsurătorile de distanță nu sunt verificate.

### Ce poate și ce nu poate face software-ul fără receptor

| Poate | Nu poate |
| --- | --- |
| Să verifice criptografic mesajele de navigație primite de **alt** receptor (galmon, o înregistrare) | Să spună dacă semnalul **din locul nostru** e bruiat sau falsificat |
| Să citească integritatea EGNOS (MT0, UDREI) prin internet, prin EDAS | Să măsoare C/N0, AGC sau pseudodistanțe: astea există doar într-un receptor |
| Să compare surse independente (Copernicus, senzori, Kineis) pentru același loc | Să prindă retransmiterea: cere măsurători de timp locale |
| Să agrege rapoarte de interferență publice (EASA, NOTAM) | Să localizeze o sursă de bruiaj |

Concluzia pentru pitch: fără receptor, TrueSignal arată **mecanismul** și **stratul de decizie**. Detecția la fața locului vine cu un receptor OSNMA în cutia de teren (secțiunea 6).

---

## 2. Galileo și OSNMA

### Constelația, azi

- Pagina oficială GSC listează **32 de sateliți**: **27 „USABLE”** și 5 „NOT USABLE” (E01, E09, E14, E18, E22) ([GSC Constellation Information](https://www.gsc-europa.eu/system-service-status/constellation-information), citită pe 27.11.2026).
- **E09 (GSAT0209) e indisponibil din 17 noiembrie 2026**, „până la noi ordine” (NAGU 2026048, aceeași pagină).
- E14 și E18 nu sunt folosite pentru serviciul OS. OSNMA nu le autentifică mesajele ([OSNMA SDD 1.0, nota 7](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).
- E19, satelitul pe care îl „falsificăm” în exercițiu, e USABLE. Exemplul e realist.

### Semnalul E1-B

| Parametru | Valoare | Sursa |
| --- | --- | --- |
| Frecvența E1 | 1575,42 MHz | [OSNMA SDD 1.0, §2.1.2.2](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf) |
| Modulație E1-B (date) | CBOC(6,1,1/11), 1,023 Mcps | același document, tabelul 2 |
| Rata datelor E1-B | 125 bps | același tabel |
| Unde e OSNMA | câmpul de 40 de biți din paginile impare I/NAV pe E1-B. Autentifică I/NAV de pe E1-B și E5b-I | același document, §2.1.2.2–2.1.2.3 |
| Cât OSNMA pe subcadru | 15 pagini la 30 s: HKROOT de 120 de biți și MACK de 480 de biți | același document, §2.1.2.3 |
| Sateliți care nu transmit OSNMA | 40 de biți de zero. Cei care transmit pot autentifica și alți sateliți (cross-authentication) | același document |

### Cum funcționează TESLA, pe scurt

1. Sistemul generează un **lanț de chei**: fiecare cheie e hash-ul celei următoare. Cheile se dezvăluie în ordine inversă. Oricine poate verifica o cheie nouă hash-uind-o până la una deja verificată ([OSNMA SIS ICD 1.1, cap. 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SIS-ICD_in_force.pdf)).
2. Rădăcina lanțului (**KROOT**) vine semnată **ECDSA** în mesajul **DSM-KROOT**. Cheia publică ECDSA vine în **DSM-PKR**, verificată printr-un **arbore Merkle** a cărui rădăcină se ia doar de la GSC ([OSNMA SDD 1.0, §2.1.3](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).
3. Mesajul **MACK** aduce **tag-uri** (MAC-uri trunchiate) peste datele de navigație și o cheie TESLA. Tag-ul se calculează cu o cheie care **încă nu e publică**. Cheia apare abia în subcadrul următor.
4. Receptorul păstrează datele și tag-ul. Când sosește cheia, o verifică pe lanț, recalculează MAC-ul și îl compară.
5. De aici vine cerința de timp: receptorul trebuie să fi primit tag-ul **înainte** ca cheia să devină publică. Altfel, un atacator care știe cheia ar putea fabrica tag-uri.

**Parametrii lanțului activ** (aceiași pe galmon live și pe înregistrarea din decembrie 2025) [logurile noastre]:

| Câmp | Valoare | Ce înseamnă (după [SIS ICD 1.1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SIS-ICD_in_force.pdf)) |
| --- | --- | --- |
| PKID | 2 | cheia publică în vigoare |
| tip cheie | ECDSA P-256/SHA-256 | fișierul `OSNMA_PublicKey_2.xml` |
| HF | SHA-256 | hash-ul lanțului (SHA3-256 e cealaltă variantă) |
| MF | HMAC-SHA-256 | funcția MAC (CMAC-AES e cealaltă variantă) |
| KS | 128 de biți | lungimea cheilor TESLA (tabelul 10: 96–256 de biți) |
| TS | 40 de biți | lungimea unui tag |
| CIDKR | 1 pe galmon (27.11.2026), 0 pe înregistrarea din 12.12.2025 | lanțul s-a schimbat între timp. GSC arată NAGU 2026007, „OSNMA TESLA CHAIN RENEWAL ON 2026-01-28” [doar în căutare] |

- Algoritmii pe care receptorul trebuie să-i suporte: ECDSA P-256 și P-521, SHA-256, SHA-512, SHA3-256, HMAC-SHA-256 și CMAC-AES ([Receiver Guidelines 1.3, tabelul 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf)).
- Lungimea minimă echivalentă a tag-ului pentru serviciul inițial: **40 de biți** pe set de date ([OSNMA SDD 1.0, §2.1.5.2](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).

### Ce protejează (ADKD) și ce nu

| ADKD | Ce autentifică | Cheia apare după | Sursa |
| --- | --- | --- | --- |
| 0 | efemeride, ceas, stare (WT 1–5: IODnav, SISA, corecții de ceas și ionosferă, BGD, HS, DVS) | subcadrul următor | [SIS ICD 1.1, tabelul 14](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SIS-ICD_in_force.pdf) |
| 4 | parametrii de timp: GST-UTC (WT 6) și GST-GPS (WT 10), doar de pe E1-B | subcadrul următor | același tabel |
| 12 | aceleași date ca ADKD 0 („slow MAC”) | **10 subcadre în plus (5 minute)** | același tabel |

**Ce nu protejează OSNMA:**
- **Măsurătorile de distanță.** În tabelul serviciilor, OSNMA are „Ranging: NO” și „Real time: NO”. Autentificarea semnalului vine abia cu OS-A (a doua generație) și SAS (pe E6-C) ([OSNMA SDD 1.0, tabelul 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).
- **Retransmiterea** semnalului autentic ([InsideGNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)).
- **Bruiajul.** OSNMA e doar pe E1. Fără E1, nu mai există nici datele de autentificare (același articol, rezultatele Jammertest).
- **Poziția finală.** SDD-ul spune explicit că OSNMA nu garantează singur autenticitatea poziției. Asta depinde de implementarea receptorului ([OSNMA SDD 1.0, nota 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).
- **Atacul asupra ceasului receptorului.** O lucrare din 2025 arată că un atacator care manipulează și semnalul, și timpul de referință local poate trece de condiția de sincronizare ([arXiv 2501.09246](https://arxiv.org/abs/2501.09246), preprint).
- **Galileo PRS** e cu totul altceva: acces guvernamental, criptat, receptoare certificate ([OSNMA SDD 1.0, tabelul 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).

### Cerința de sincronizare a timpului

Din [Receiver Guidelines 1.3, §2.1 și anexa C](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf):

- **T_L = 30 s.** Incertitudinea B a ceasului față de GST trebuie să fie **B < T_L/2 = 15 s**. Atunci se pot folosi toate tag-urile (ADKD 0, 4, 12).
- Dacă **B < 15 s + 150 s = 165 s**, se pot folosi doar tag-urile „slow MAC” (ADKD 12).
- Peste atât, **OSNMA nu trebuie folosit**.
- Surse acceptate pentru timp: un ceas extern sau o legătură de rețea securizată. NTP securizat ține de obicei zeci de milisecunde pe internet.
- Timpul calculat din semnal **nu** e autentificat. Dacă îl folosești ca să-ți resincronizezi ceasul, îți asumi un risc.

### Timpul până la prima autentificare (TTFF-AD)

Din [OSNMA SDD 1.0, anexa D, tabelul 7](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf), percentila 95:

| Tag | Pornire la cald (cheie publică și cheie TESLA deja verificate) | Pornire caldă (doar cheia publică) | Pornire la rece (nimic) |
| --- | --- | --- | --- |
| ADKD 0 | 130 s | 300 s | ≤ 6 ore |
| ADKD 12 | 460 s | 520 s | ≤ 6 ore |

- La rece durează până la 6 ore pentru că **DSM-PKR** (cheia publică) e difuzată la intervale fixe, **la fiecare 6 ore** (nota 18). Cine preîncarcă cheia publică de la GSC pornește direct „cald”.
- Pe galmon, pe 27 noiembrie, OSNMAlib a ajuns la prima verificare în circa 1 minut, cu cheia publică preîncărcată (`galileo/README.md`). E o singură măsurătoare, nu percentila 95.

### Performanța angajată (MPL)

Din [OSNMA SDD 1.0, tabelul 3](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf), oriunde pe glob, peste 5° elevație, calculat pe un an:

- ADKD 0, cel puțin 4 sateliți autentificați la 30 s: **≥ 95%**
- ADKD 0, toți sateliții vizibili autentificați la 600 s: **≥ 80%**
- ADKD 12, cel puțin 4 sateliți la 240 s: **≥ 95%**
- ADKD 4 (timp), cel puțin un satelit la 60 s: **≥ 97%**
- Navigație OSNMA cu aceiași sateliți ca OS: **≥ 95%** (tabelul 4).
- NAGU-uri: **cel puțin 48 de ore înainte** de evenimentele planificate și **cel mult 30 de ore după** cele neplanificate (tabelul 5).
- În oraș, disponibilitatea poate scădea la circa 80% ([InsideGNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)).

### Starea serviciului

- **OSNMA Initial Service e operațional din 24 iulie 2025** ([GSC, pagina OSNMA](https://www.gsc-europa.eu/node/7200)). SDD-ul are ediția 1.0, iulie 2025.
- Stările posibile (NMAS): Test, Operational, Don't use. Starea e **globală**, nu pe satelit ([SIS ICD 1.1, tabelul 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SIS-ICD_in_force.pdf); [SDD 1.0, §2.1.4](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)). Pe 27.11.2026 galmon arăta `OPERATIONAL`, CPKS `NOMINAL` [logurile noastre].
- Întreruperi OSNMA în 2026, din [arhiva NAGU GSC](https://www.gsc-europa.eu/system-status/user-notifications-archived):
  - 17 iunie 2026, planificată (NAGU 2026036; serviciul revine în aceeași zi, NAGU 2026038);
  - 6 octombrie 2026, neplanificată și scurtă (NAGU 2026045);
  - 24 noiembrie 2026, planificată, acum 3 zile (NAGU 2026049).
- Din ianuarie 2026 există și NAGU de tip „OSNMA GENERAL”, de exemplu pentru declararea unui „OSNMA Enhanced Service” ([Service Notice #26](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-service-notice-26-v1.0.pdf)). Nu am găsit o declarare a serviciului „Enhanced” până azi.
- Mesajul de alertă OSNMA (OAM): dacă e primit și autentificat, receptorul **oprește** OSNMA și cere material nou de la GSC ([SDD 1.0, §2.1.4](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).

### Cheile publice și rotația lor

- Cheia publică ECDSA are un **PKID pe 4 biți** ([SIS ICD 1.1, §3.2.3.2](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SIS-ICD_in_force.pdf)). Se ia din semnal (DSM-PKR, verificată prin arborele Merkle) sau de la GSC, în XML, cu certificat și listă de revocare ([SDD 1.0, §2.1.3.2](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).
- **PKID 2** e în vigoare din **10 decembrie 2025, 10:00 UTC**: `Applicability Begin 2025-12-10T10:00:00Z` în fișierul Merkle al GSC din clona OSNMAlib (`galileo/.runs/OSNMA_MerkleTree.xml`). Aceeași dată apare și într-o [prezentare EUSPA](https://www.euspa.europa.eu/sites/default/files/documents/OSNMA%20definition%2C%20status%20and%20future%20developments.pdf) [doar în căutare].
- Arborele Merkle are 16 frunze, deci până la 16 chei publice (`<N>16</N>` în același fișier). Se reînnoiește „foarte rar, de obicei după mai mult de 10 ani”, iar rădăcina nouă se publică **cu cel puțin 2 ani înainte** ([SDD 1.0, §2.1.3.3](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).
- Lanțul TESLA are un ID pe 2 biți (CID 0–3, apoi o ia de la capăt). Stările CPKS includ End of Chain, Chain Revoked, New Public Key, Public Key Revoked și New Merkle Tree ([SIS ICD 1.1, §3.1.2–3.1.3](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SIS-ICD_in_force.pdf)).
- Rotațiile se anunță prin NAGU de tip PK_RENEWAL, TESLA_CHAIN_RENEWAL, MT_RENEWAL și revocările lor ([SDD 1.0, anexa C](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).

### Timpul în evenimentele noastre

- `UTC = GST − 18 s` e corect: GST nu are secunde intercalare și nu s-a adăugat niciuna din 2017. IERS a anunțat că **nici la 31 decembrie 2026** nu se adaugă una (Bulletin C 72, iulie 2026, [repostat pe lista IANA](https://lists.iana.org/hyperkitty/list/tz@iana.org/thread/QXCI2R2IOCR6XHSWBBTYXXE4WT2LEY3R/)) [doar în căutare].

---

## 3. EGNOS

### Sateliții geostaționari (GEO), azi

| GEO | PRN | Poziție | Starea din 5 sept. 2025 |
| --- | --- | --- | --- |
| ASTRA SES-5 (GEO-1) | 136 | 5° E | operațional |
| Eutelsat 5 West B (GEO-3) | 121 | 5° V | **operațional** din 25 aug. 2025 (înainte, test) |
| ASTRA 5B (GEO-2) | 123 | 23,5° E | **test** (înainte, operațional) |

- Sursa: [EGNOS Service Notice #33, august 2025](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-33.pdf). [Service Notice #34](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-34.pdf) confirmă că, din 1 septembrie 2025, versiunea ESR 2.4.3 e difuzată de PRN 136 și 121.
- **Sursele se contrazic, dar e o problemă de dată:** [EGNOS OS SDD 3.0 (2024), tabelul 2](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf) încă arată 123 și 136 operaționale, iar 121 de test, care emite MT0. Notificarea din 2025 e mai nouă.
- Regula generală: cel puțin două GEO-uri au semnal operațional, iar al treilea are semnal de test ([OS SDD 3.0, §3.3.1](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)). Un GEO de test emite MT0 în mod normal, deci `egnos/` trebuie să evalueze doar GEO-urile operaționale (cum face `--geo 121,136`).
- Segmentul de sol are **38 de stații RIMS** ([OS SDD 3.0, §3.3.2.1](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)).

### Tipurile de mesaje

Un mesaj SBAS are 250 de biți pe secundă (500 de simboluri cu codare convoluțională ½), cu un preambul de 8 biți și un CRC de 24 de biți ([Navipedia](https://gssc.esa.int/navipedia/index.php/The_EGNOS_SBAS_Message_Format_Explained)). Tipurile difuzate de EGNOS ([OS SDD 3.0, tabelul 4](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)):

| MT | Conținut |
| --- | --- |
| 0 | „Don't use”, mod de test: orice corecție și integritate de pe acel PRN se aruncă. EGNOS trimite de fapt MT0/2 (MT0 cu conținutul unui MT2) |
| 1 | masca PRN: pentru ce sateliți se dau date |
| 2–5 | corecții rapide și UDREI |
| 6 | integritate pentru toți sateliții (până la 51) |
| 7 | degradarea corecțiilor rapide |
| 9 | efemeridele GEO-ului (EGNOS nu oferă funcția de măsurare a distanței până la GEO) |
| 10 | parametri de degradare |
| 12 | offsetul timpului rețelei SBAS față de UTC |
| 17 | almanahul GEO |
| 18 | masca punctelor din grila ionosferică |
| 24, 25 | corecții mixte și de termen lung (orbită, ceas) |
| 26 | întârzieri ionosferice (GIVE) |
| 27 | mesajul de serviciu: zona de serviciu |
| 63 | mesaj gol |

- **MT28** (covarianța ceas-efemeridă) **nu** apare în lista EGNOS, deși standardul îl definește. Întrebarea „MT0–MT28” are deci răspunsul: EGNOS folosește 0, 1, 2–5, 6, 7, 9, 10, 12, 17, 18, 24–27 și 63.
- Un mesaj EGNOS L1 e difuzat și pe L5 (1176,45 MHz). SoL nu-l folosește (OS SDD 3.0, nota 7).

### UDRE și UDREI

- **UDRE** (User Differential Range Error): eroarea de distanță care rămâne după corecțiile de ceas și efemeridă ([OS SDD 3.0, §3.3.2.2](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)). **GIVE** e echivalentul pentru ionosferă.
- **UDREI** e indicele de 4 biți din MT2–5 și MT6 ([Navipedia](https://gssc.esa.int/navipedia/index.php/The_EGNOS_SBAS_Message_Format_Explained)):
  - 0–13: satelit utilizabil, iar UDREI se traduce într-o varianță;
  - 14: „Not Monitored”;
  - 15: „Don't Use”, alarmă (inconsistență sau corecție rapidă peste 256 m).
- În modul PA, UDREI expiră după **12 s** (aceeași sursă). Un IODF = 3 înseamnă alarmă.
- Avionica SBAS e afectată când sateliții GPS sunt marcați greșit „do not use” (UDREI = 15) ([SoL SDD 3.6, nota 24](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_sol_sdd_in_force.pdf)).

### Timpul de alertă și performanța

| Serviciu | Precizie | Timp de alertă | Altele | Sursa |
| --- | --- | --- | --- | --- |
| OS | 3 m orizontal, 4 m vertical (95%, cel mai rău loc) | (nedefinit pentru OS) | | [OS SDD 3.0, tabelul 6](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf) |
| SoL, NPA | 200 m orizontal | **< 6 s** | integritate 1 − 10⁻⁷/oră | [SoL SDD 3.6, §6](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_sol_sdd_in_force.pdf) |
| SoL, APV-I și LPV-200 | 3 m orizontal, 4 m vertical | **< 6 s** | integritate 1 − 2×10⁻⁷ pe apropiere; disponibilitate 0,99 în cea mai mare parte a ECAC | același document |
| ESMAS (maritim) | | **≤ 5,2 s** | disponibilitatea semnalului 99,8% (30 de zile, cel puțin un GEO operațional) | [ESMAS SDD 1.0, tabelele 5-1 și 5-2](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_esmas_sdd_in_force.pdf) |

### Zona de serviciu: acoperă Marea Neagră?

- Zona de serviciu din MT27 e **20°–70° N și 40° V–40° E** ([OS SDD 3.0, definiții](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)).
- **Constanța (≈ 28,6° E) e în interior.** Marea Neagră se întinde până la circa 41,5° E, deci **coasta de est (Georgia) e în afara** zonei definite [calcul pe coordonate geografice].
- **Atenție la sud-est:** [Service Notice #29](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-29.pdf), încă „în vigoare”, spune că stația RIMS de la Haifa a fost oprită din 18 octombrie 2023 și că performanța poate fi degradată în sud-estul zonei. Nu am găsit o hartă care să arate cât de mult e afectată Marea Neagră.
- **ESMAS** acoperă intrările în porturi, apropierea de porturi și apele de coastă ale **statelor membre UE** și ale Islandei, Norvegiei și Elveției ([ESMAS SDD 1.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_esmas_sdd_in_force.pdf)). Deci litoralul României și al Bulgariei, nu întreaga Mare Neagră.
- Exemplu de întrerupere reală: pe **13 octombrie 2025**, EGNOS a avut o pană. OS a revenit în aceeași zi, la 16:01 UTC, iar SoL și ESMAS abia pe **17 octombrie**, la 11:30 UTC. **EDAS nu a fost întrerupt** ([Service Notice #35](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-35.pdf)). Bun exemplu pentru pitch: o sursă poate cădea zile întregi, deci „tăcerea” trebuie tratată ca `unknown`, nu ca `ok`.

### Serviciile OS, SoL și ESMAS

- **OS:** gratuit, fără garanții. Nu e pentru siguranța vieții ([OS SDD 3.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)).
- **SoL (aviație):** NPA și APV-I din martie 2011, apoi LPV-200 ([SoL SDD 3.6, §5](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_sol_sdd_in_force.pdf)).
- **ESMAS (maritim):** spune dacă și cât se pot folosi corecțiile. Combinarea cu alți senzori e responsabilitatea producătorului receptorului ([ESMAS SDD 1.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_esmas_sdd_in_force.pdf)). Disponibil din 13 martie 2024 (`egnos/README.md`, din EDAS SDD 3.0).
- **Cum se folosește pe mare:** pentru evenimente care afectează serviciul, ESMAS trimite propuneri de avertizare (MSI) coordonatorilor NAVAREA. Le trimite **cu cel puțin 72 de ore înainte** pentru evenimentele planificate și **în cel mult 2 ore** pentru cele neplanificate. Contează doar indisponibilitățile de peste 15 minute. NAVAREA acoperite: I, Ib, II, III și XIX ([ESMAS SDD 1.0, tabelul 5-3](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_esmas_sdd_in_force.pdf)). Marea Neagră e în **NAVAREA III**: Mediterana de la 5°45′ V spre est, plus Marea Neagră și Marea Azov. Coordonatorul e Institutul Hidrografic al Marinei Spaniole, din Cádiz ([raport IHO NAVAREA III, 2024](https://iho.int/uploads/user/Inter-Regional%20Coordination/RHC/MBSHC/MBSHC24/MBSHC24_2024_06.5_EN_NAVAREA%20III%20Report.pdf)) [doar în căutare].

### EDAS: datele EGNOS prin internet

Din [EDAS SDD 3.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_edas_sdd_in_force.pdf):

| Serviciu | Ce dă | Disponibilitate lunară minimă | Latență (95%) |
| --- | --- | --- | --- |
| SL0 (ASN.1) | date brute de la RIMS, NLES și mesajele GEO | 98,5% | 1,3 s |
| SL2 (RTCM 3.1) | | 98,5% | 1,45 s |
| SISNeT | mesajele GEO prin internet | 98% | 1,15 s |
| FTP | arhivă (EMS, RINEX-B) | 98% | nu se aplică |
| Data Filtering | | 98% | 1,6 s (SL0), 1,75 s (SL2) |
| Ntrip | RTCM 2.1, 2.3, 3.1 (corecții DGNSS) | 98% | 1,75 s |

- Accesul: utilizatori înregistrați din UE, Norvegia, Elveția și Islanda. Alte țări doar cu aprobarea Comisiei. Cererea e verificată de helpdesk și aprobată de operator (§7.1).
- Starea EDAS în timp real: <https://edas-maritime.gsc-europa.eu/edas/edas-realtime-performance> (§7.4, cere cont).
- EDAS e „non-safety critical”: nu e un mijloc de navigație.

### EGNOS v3 și Galileo

- EGNOS v2 augmentează **doar GPS** pe L1 ([OS SDD 3.0, §3](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)). Galileo va fi augmentat „în viitor”.
- EGNOS v3 aduce **DFMC**: L1 și L5, GPS și Galileo. Primele poziții DFMC din semnalul de test au fost la **sfârșitul lui 2024**. Următoarele versiuni de sistem: Q4 2027, Q1 2029, Q4 2029 sau Q1 2030 (program fără marjă de risc). Pe grafic, serviciile DFMC și **„SBAS Authentication”** apar abia după 2030 ([EUSPA, atelierul EGNOS de la Berlin, 1 oct. 2025](https://egnos.gsc-europa.eu/sites/default/files/2025-10/1_EUSPA_JMP_EGNOS_program_status.pdf)).
- Concluzia: mesajele EGNOS de azi **nu sunt semnate**. CRC-ul prinde doar erorile de transmisie. Autentificarea SBAS e planificată, dar nu există încă.

---

## 4. Copernicus

### Ce sateliți zboară acum

- **Sentinel-1A și-a încheiat operațiunile pe 30 iunie 2026.** Operaționale sunt S1C și S1D ([CDSE, știrea 4026](https://dataspace.copernicus.eu/node/4026)). **Sursele diferă cu o zi:** o altă știre CDSE dă 29 iunie și spune că ciclul de 6 zile a revenit din 24 iunie ([CDSE, știrea 4010](https://dataspace.copernicus.eu/node/4010)).
- S1C a fost lansat pe 5 decembrie 2024, iar S1D pe 4 noiembrie 2025 ([SentiWiki S1](https://sentiwiki.copernicus.eu/web/s1-mission)). Datele S1D sunt deschise din 17 aprilie 2026 ([CDSE, știrea 3210](https://dataspace.copernicus.eu/node/3210)) [doar în căutare].
- **Sentinel-2:** perechea nominală e S2B și S2C. S2C l-a înlocuit pe S2A din 21 ianuarie 2025 ([documentația CDSE](https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel2.html)). S2A continuă o campanie extinsă **până la 31 decembrie 2026** ([CDSE, știrea 3911, mai 2026](https://dataspace.copernicus.eu/node/3911)). Un raport ESA mai vechi spunea „până în mai 2026” ([CEOS WGISS-61](https://ceos.org/document_management/Working_Groups/WGISS/Meetings/WGISS-61/2.3_ESA%20Agency%20report.pdf)) [doar în căutare].

### Sentinel-1 (radar)

| Parametru | Valoare | Sursa |
| --- | --- | --- |
| Bandă | C, 5,405 GHz (≈ 5,55 cm) | [SentiWiki S1](https://sentiwiki.copernicus.eu/web/s1-mission) |
| Orbită | 693 km, repetare la 12 zile pe satelit; doi sateliți la 180° dau 6 zile | același |
| Modul IW | 250 km lățime, rezoluție 5 × 20 m, VV + VH | același |
| Produsul IW GRDH | rezoluție ≈ 20 × 22 m, pixel 10 × 10 m, localizare absolută 7 m | [SentiWiki, produse S1](https://sentiwiki.copernicus.eu/web/s1-products) |
| Formatul | SAFE: un manifest XML plus folderele measurement, annotation, preview și support | același |
| Latență | NRT-3h și Fast24h au aceeași procesare din 23 februarie 2021. Eticheta depinde de zonă | [ESA, NRT-3h și Fast24h](https://sentinels.copernicus.eu/-/copernicus-sentinel-1-nrt-3h-and-fast24h-products) |

**Peste Constanța, ultima lună** [API live, 27.10–27.11.2026]: 10 produse IW GRDH, toate NRT-3h. Trec la fiecare 6 zile: o dată descendent (orbita relativă 36, ≈ 04:12 UTC) și o dată ascendent (orbita 58, ≈ 15:59 UTC). **Apar în CDSE la 40–77 de minute după achiziție.** Un produs are ≈ 1,8 GB.

- Notă de securitate: cele 4 cifre hexa de la finalul numelui unui produs S1 sunt un **CRC-16 al manifestului**, nu o semnătură ([SentiWiki, produse S1](https://sentiwiki.copernicus.eu/web/s1-products)).

### Sentinel-2 (optic)

| Parametru | Valoare | Sursa |
| --- | --- | --- |
| Benzi | 13. La 10 m: B2, B3, B4, B8. La 20 m: B5, B6, B7, B8a, B11, B12. La 60 m: B1, B9, B10 | [SentiWiki S2](https://sentiwiki.copernicus.eu/web/s2-mission) |
| Lățime | 290 km | același |
| Revizitare | 10 zile cu un satelit, 5 zile cu perechea nominală | același |
| Tile | 110 × 110 km, în UTM | [SentiWiki, produse S2](https://sentiwiki.copernicus.eu/web/s2-products) |
| Formatul | SAFE: `manifest.safe`, `GRANULE/` (imagini JPEG2000 în `IMG_DATA`, măști în `QI_DATA`), `DATASTRIP`, `AUX_DATA` | același |

**Peste Constanța, ultima lună** [API live]: tile-urile **T35TPJ și T35TPK**, orbita relativă R007, ≈ 09:00 UTC. Au fost 10 achiziții în 30 de zile, cu toți trei sateliții (S2A, S2B, S2C), la 2, 3 sau 5 zile distanță.
- **L1C apare după 2 h 40 min – 5 h, iar L2A după 3 h – 5 h 45 min.**
- Mărimea unui tile: L1C ≈ 610–790 MB, L2A ≈ 740–1080 MB.
- Clasele oficiale de latență S2 (pagina ESA cu definițiile nu s-a deschis): „Nominal” 3–24 h, „NRT” 100 min – 3 h ([ESA](https://sentinel.esa.int/web/sentinel/user-guides/sentinel-2-msi/definitions)) [doar în căutare].

### CDSE: catalogul și sumele de control

- **Catalogul OData:** `https://catalogue.dataspace.copernicus.eu/odata/v1/Products`, căutare fără cont ([documentația OData](https://documentation.dataspace.copernicus.eu/APIs/OData.html)).
- **Descărcarea:** `https://download.dataspace.copernicus.eu/odata/v1/Products(UUID)/$value`, cu token Bearer (același document).
- **Câmpul `Checksum`** e o listă cu **MD5 și BLAKE3**, fiecare cu dată de calcul. Apare la produsele S1 și S2 din 2026 [API live]. Documentația OData nu descrie câmpul.
  - Pe un produs S2B L2A din 27.11.2026, BLAKE3-ul din catalog e identic cu hash-ul `.SAFE.zip` din Traceability, iar mărimea e identică cu `ContentLength`. **Suma acoperă deci arhiva ZIP așa cum se descarcă** [API live]. Subagentul n-a descărcat arhiva, dar `copernicus/` a verificat asta pe produsul lui de 3,4 MB.
- **Tokenul** (Keycloak, `client_id=cdse-public`) e valabil **10 minute** și se poate reîmprospăta timp de 60 de minute. Maximum 100 de sesiuni active ([Quotas](https://documentation.dataspace.copernicus.eu/Quotas.html); [Token](https://documentation.dataspace.copernicus.eu/APIs/Token.html)).
- **Cote:** 4 conexiuni simultane, 20 MB/s pe conexiune, 12 TB pe 30 de zile ([Quotas](https://documentation.dataspace.copernicus.eu/Quotas.html)).

### Serviciul Traceability

- **Ce acoperă:** toate produsele distribuite prin CDSE. În aprilie 2025 erau **peste 1,6 miliarde de urme pentru peste 450 de milioane de produse** ([CDSE Traceability](https://dataspace.copernicus.eu/node/347)).
- **Tipuri de evenimente:** CREATE, COPY, DELETE, OBSOLETE (aceeași pagină).
- **Hash:** BLAKE3. Interfața web calculează hash-ul local, chiar și pentru o singură bandă (aceeași pagină).
- **API:** `https://trace.dataspace.copernicus.eu/api/v1/traces/name/<nume>.SAFE.zip`, fără cont ([documentația Traceability](https://documentation.dataspace.copernicus.eu/APIs/Traceability.html)).
- **Certificatele:** X.509, de la o autoritate publică sau de la CA-ul CDSE. Rădăcina CA-ului: `https://ca.cloudferro.com/certs/ca.crt` (aceeași documentație). Asta e o variantă mai bună decât fixarea cheii pe care o folosim acum (vezi secțiunea 7).
- **Ce se semnează** [API live]: un JSON cu `{contents, hash, name, size, event}`, unde `contents` e lista fișierelor din SAFE, fiecare cu BLAKE3-ul lui (46 de fișiere la un S2 L1C din 2024, 40 la un S2 L2A din 27.11.2026). Algoritmul e **`RSA-SHA256`**. Certificatul e inclus în urmă.
- **Certificatul de azi**, verificat de noi pe urma CREATE a produsului `S2B_MSIL2A_20261127T090229_N0513_R007_T35TPK_20261127T112210` [API live]:
  - `CN=trace.dataspace.copernicus.eu`;
  - emis de GeoTrust TLS RSA CA G1 (DigiCert);
  - valabil **19.12.2025 – 30.12.2026**;
  - semnătură de 512 octeți, deci cheie **RSA-4096**.
- Urma CREATE a apărut la 12:00:16 UTC, la circa 3 ore după achiziția de la 09:02 UTC [API live].
- **Urmele mai vechi diferă:** o urmă din iunie 2024 are o semnătură de 256 de octeți (RSA-2048) și un certificat **valabil doar până la 15 mai 2024**, deci expirat la semnare (constatarea noastră, [API live]). Cine verifică urme vechi trebuie să accepte mai multe certificate și să nu respingă automat un certificat expirat.
- **Incident:** în 13–14 ianuarie 2025 au apărut sume BLAKE3 greșite ([forumul CDSE](https://forum.dataspace.copernicus.eu/t/bad-blake3-checksums/3050)) [doar în căutare]. A urmat o campanie de recalculare, marcată „[Completed]” ([CDSE, știrea 2694](https://dataspace.copernicus.eu/node/2694)). E un argument pentru „o sumă diferită dă `alert`, dar cu verificare umană”, nu oprire automată.
- **[trace-cli](https://github.com/eu-cdse/trace-cli):** comanda `check` calculează BLAKE3 și iese cu eroare dacă produsul e învechit, nu are urmă sau semnătura e greșită.

### CAMS solar radiation time-series

| Parametru | Valoare | Sursa |
| --- | --- | --- |
| Variabile | GHI, BHI, DHI, BNI | [catalogul ADS](https://ads.atmosphere.copernicus.eu/api/catalogue/v1/collections/cams-solar-radiation-timeseries) |
| Acoperire clear-sky (McClear) | toată planeta | același |
| Acoperire all-sky | doar câmpul vizual Meteosat (MSG, 0°) și Himawari | același |
| De când | clear-sky din 1.01.2004; all-sky din 1.02.2004 (Meteosat) | același |
| Pas de timp | 1 min, 15 min, 1 h, 1 zi, 1 lună | formularul ADS |
| Rezoluția norilor | pixel de 3 km la nadir, la 15 minute (Meteosat). Valorile sunt interpolate în punctul cerut | [CAMS User Guide, 2023](https://confluence.ecmwf.int/download/attachments/266592908/CAMS2_73_2021SC2_D3.2.1_2023_UserGuide_v2.pdf) |
| Aerosoli, ozon, vapori | CAMS, la 3 ore, 0,4° | același |
| Licență | CC-BY-4.0, DOI 10.24381/5cab0912 | catalogul ADS |

- **Latența (sursele se contrazic):**
  - documentația ECMWF, modificată în martie 2026: „2026-02 v4.6: 1 day latency instead of 2 day” ([ECMWF](https://confluence.ecmwf.int/spaces/CKB/pages/266592908/CAMS+solar+radiation+time-series+data+documentation));
  - User Guide din 2023: „up to 2 days delay”;
  - pagina SoDa McClear: „up to current day-2” ([SoDa](https://www.soda-pro.com/web-services/radiation/cams-mcclear));
  - formularul ADS permitea pe 27.11.2026 data maximă 26.11.2026, adică **ieri**, inclusiv pentru clear-sky [API live]. Cel mai nou e D-1.
- **Cota (sursele se contrazic):** tabelul ECMWF spune 100 de cereri pe zi, dar jurnalul de modificări din februarie 2026 spune că a crescut la **500 pe zi pe utilizator** ([ECMWF](https://confluence.ecmwf.int/spaces/CKB/pages/266592908/CAMS+solar+radiation+time-series+data+documentation)). SoDa spune tot 500 ([SoDa CAMS Radiation](https://www.soda-pro.com/web-services/radiation/cams-radiation-service)).
- **Precizia:** documentele nu dau o singură cifră. Rapoartele de validare trimestriale au întârziere de circa 8 luni. O diferență de domeniu spectral față de stațiile BSRN adaugă +3 până la +8 W/m² la GHI ([User Guide](https://confluence.ecmwf.int/download/attachments/266592908/CAMS2_73_2021SC2_D3.2.1_2023_UserGuide_v2.pdf)).
- **Constanța e la marginea discului Meteosat.** Unghiul de vedere al MSG e de ≈ 58° [calcul], aproape de pragul de 60° peste care ghidul avertizează că detecția norilor se degradează, mai ales iarna, cu soarele jos (User Guide, §5.4). Asta explică de ce la noi pragurile CAMS trebuie să fie largi.

### Relevanța maritimă, pe scurt

- EMSA **CleanSeaNet** detectează pete de petrol și nave din imagini radar și trimite alerte aproape în timp real statelor de coastă. Pagina creditează date Sentinel-1 ([EMSA](https://www.emsa.europa.eu/csn-menu.html)).

---

## 5. Kineis și satelitul IoT

### Constelația

| Parametru | Valoare | Sursa |
| --- | --- | --- |
| Sateliți | **25 de nanosateliți**, în 5 planuri a câte 5 | [Kineis, tehnologia](https://kineis.com/en/technology-kineis-iot/) |
| Structura | Walker-Star (20,5,1) plus 5 sateliți AIS: în fiecare plan, 4 IoT și 1 AIS | [SpaceOps 2025, lucrarea 484 (Thales/Kineis)](https://publications.spaceops.org/2025/download_by_id.php?id=0484) |
| Orbita | ≈ 650 km, sincronă cu Soarele, ≈ 7,8 km/s | aceleași surse |
| Înclinația | ≈ 98° pentru o orbită heliosincronă la 650 km [calcul]. Lansările raportează 97–98° | [lista lansărilor Electron](https://en.wikipedia.org/wiki/List_of_Electron_launches) |
| Lansări | 5 lansări Electron din Noua Zeelandă: 20.06.2024, 20.09.2024, 25.11.2024, 8.02.2025, 18.03.2025 | aceeași listă; ultima confirmată de [Space.com](https://www.space.com/space-exploration/launches-spacecraft/rocket-lab-kineis-internet-of-things-high-five-launch) |
| În serviciu | „din începutul lui iunie 2025” | [FAQ Kineis](https://kineis.com/faq/) |
| Treceri | Kineis declară „80 de treceri pe zi deasupra oricărui punct” și 20 de stații de sol | [Kineis, tehnologia](https://kineis.com/en/technology-kineis-iot/) |

- **Latența (sursele diferă):**
  - FAQ-ul Kineis: „de obicei câteva minute”, fără o cifră ([FAQ](https://kineis.com/faq/));
  - CNES: datele se colectează „în circa 15 minute”, de la emițător la centrul de servicii, iar sateliții văd o stație de sol circa 45% din timp ([SpaceOps 2025, lucrarea 277](https://publications.spaceops.org/2025/download_by_id.php?id=0277)).
  - Nu am găsit o cifră oficială de tipul „sub 10 minute”.
- **Fișierul de treceri** din repo-ul organizatorilor (16–18 mai 2025, București) conține doar sateliții Argos vechi: 129 de treceri în 2,85 zile, circa 45 pe zi, de 2,3–13,1 minute fiecare. Mediana pauzelor dintre treceri e de 22 de minute, iar cea mai lungă pauză are 189 de minute ([cassini-hackathons](https://github.com/allthingstalk/cassini-hackathons), `extras/`) [calcul]. Nanosateliții Kineis nu apar în fișier.

### Modulul KIM1 și mesajul

Din [fișa tehnică KIM1 v2.0](https://static.helpjuice.com/helpjuice_production/uploads/upload/image/10644/direct/1658412966976-KINEIS-SP-20-0147%20KIM1%20Datasheet%20v2.0.pdf) și [manualul de integrare KIM1 v2.3](https://static.helpjuice.com/helpjuice_production/uploads/upload/image/10644/direct/1658413291767-KINEIS-NT-19-0018%20Kim1%20Integration%20Manual%20v2.3.pdf):

| Parametru | Valoare |
| --- | --- |
| Putere RF | **1 W (30 dBm)**, singura calibrată. 100, 250, 500 și 750 mW se pot seta, dar nu sunt garantate |
| Modulație | BPSK ±1,1 rad (Argos-2), **400 bit/s** |
| Frecvență | 399,910–401,680 MHz, dar sateliții Kineis **recepționează doar 401,620–401,680 MHz** |
| Alimentare | 5 V (4,5–5,5 V); UART la 3,3 V, 9600 8N1, comenzi AT |
| Curent la emisie (5 V) | 450–550 mA la 1 W; 200–270 mA la 250 mW |
| Curent în repaus | 3,5 mA în standby; 9 nA oprit |
| Înainte de fiecare mesaj | încălzirea oscilatorului TCXO, 5 s la 6,5 mA |
| Energie pe mesaj | ≈ 2,5 J la 1 W [calcul] |
| Formatul „Kineis standard” (`AT+AFMT=1,16,32`, cel din codul organizatorilor) | **maximum 23 de octeți (184 de biți) de date**, cu CRC-16/XMODEM și corecție de erori BCH(255,223,4). Un mesaj de 23 de octeți stă **920 ms** în aer |
| Formatul brut (`AFMT=0`) | până la 31 de octeți (248 de biți) |
| Pauza dintre mesaje | **niciodată sub 60 s**. Sub 120 s, satelitul primește mai multe mesaje pe trecere, ceea ce face posibilă **poziția Doppler** |
| Recepție | **niciuna**: KIM1 doar emite. Nu există confirmări, iar datele de prezicere a trecerilor (valabile circa 3 luni) se actualizează pe altă cale |
| ID | 28 de biți, fix în modul. Numărul zecimal de pe etichetă e altul |

- **Sursele diferă la lungime:** oferta de servicii Kineis din aprilie 2024 spune „un mesaj = 19 octeți”, cu până la 96 de mesaje pe zi ([Kineis, servicii](https://kineis.helpjuice.com/services-overview/connectivity-services)) [doar în căutare; pagina cere acum cont]. Manualul KIM1 și ghidul organizatorilor spun 23 de octeți.
- Manualul încă spune „7 sateliți disponibili azi”. Textul e de dinaintea constelației noi.

### Securitatea legăturii radio

- În fișa tehnică și în manualul KIM1, singurul rezultat pentru „crypt”, „authent”, „secur” și „signature” e o frază despre siguranța electrică (căutarea noastră).
- Cadrul conține purtătoarea, ID-ul de 28 de biți, datele, CRC-ul și BCH-ul. Oricine le poate calcula, deci **nu dovedesc cine a trimis mesajul**.
- **Sursele se contrazic:** FAQ-ul Kineis vorbește de comunicații „sécurisées de bout en bout”, confidențialitate și integritate, dar nu descrie mecanismul ([FAQ](https://kineis.com/faq/)).
- Formularea corectă pentru pitch: „Documentația publică a modulului nu descrie autentificare pe legătura radio, deci adăugăm semnătura noastră cap la cap.”

### Poziția Doppler

- **Cum funcționează:** satelitul măsoară frecvența fiecărui mesaj primit și îi pune un timp. Frecvența crește când satelitul se apropie și scade când se depărtează. Din curba de pe o trecere se calculează poziția, prin metoda celor mai mici pătrate (din 2007) sau cu un filtru Kalman (din 2011). Fiecare trecere dă două soluții, simetrice față de urma satelitului pe sol ([manualul Argos, CLS, §3.2](https://www.argos-system.org/cls-argos-system-user-manual)).
- **Clasele de precizie Argos** (raza la 1 sigma, același manual, §3.4):

  | Clasă | Rază | Condiție |
  | --- | --- | --- |
  | 3 | < 250 m | cel puțin 4 mesaje pe trecere |
  | 2 | 250–500 m | la fel |
  | 1 | 500–1500 m | la fel |
  | 0 | > 1500 m | la fel, doar la cerere |
  | A, B | fără estimare | 3 mesaje (A); 1–2 mesaje (B) |

  - **Sursele diferă:** benzile mai vechi, încă citate, sunt 3 < 150 m, 2: 150–350 m, 1: 350–1000 m, 0 > 1000 m ([Telonics](https://telonics.com/technotes/argosintro.php)) [doar în căutare].
  - Studiile pe teren găsesc erori mai mari decât cele din manual ([USGS](https://www.usgs.gov/publications/moderating-argos-location-errors-animal-tracking-data)) [doar în căutare].
- **Stabilitatea frecvenței** e o condiție: emițătorul Argos trebuie să fie pe 401,650 MHz ± 30 kHz și stabil, pentru că poziția vine din deplasarea Doppler ([manualul Argos](https://www.argos-system.org/cls-argos-system-user-manual)).
- **Serviciul Kineis de poziționare:**
  - 200 m – 1 km pentru un dispozitiv fix;
  - cere un emițător certificat pentru stabilitatea frecvenței;
  - e un supliment plătit la abonament;
  - dă circa o poziție la 4 mesaje recepționate;
  - e „insensibil la bruiajul GNSS”.
  - Sursa: [Kineis, Native positioning](https://kineis.helpjuice.com/services-overview/native-positioning-service) [doar în căutare; pagina cere acum cont].
- FAQ-ul Kineis: poziția e „calculată de sistemul satelitar și nu poate fi modificată de terminal” ([FAQ](https://kineis.com/faq/)). Asta o face o verificare de loc independentă de GNSS.
- **Pe platforma AllThingsTalk sau Verhaert: nu știm.** Repo-ul organizatorilor (README, sketch, bibliotecă, convertorul ABCL; ultimul commit pe 14.05.2025) nu pomenește poziția sau Doppler ([cassini-hackathons](https://github.com/allthingstalk/cassini-hackathons)). Documentația publică AllThingsTalk nu listează Kineis printre rețele ([docs.allthingstalk.com](https://docs.allthingstalk.com/)). Rămâne întrebarea pentru Discord.

---

## 6. Hardware-ul nostru

### Seeeduino Lotus (ATmega328P)

| Parametru | Valoare | Sursa |
| --- | --- | --- |
| Microcontroler | ATmega328P-MU, 5 V, 16 MHz | [Seeed wiki, Lotus](https://wiki.seeedstudio.com/Seeeduino_Lotus/) |
| Memorie | 32 KB flash, 2 KB SRAM, 1 KB EEPROM | același |
| Bootloader | 0,5 KB (Optiboot), deci 31,5 KB pentru program | [Wikipedia, Arduino Uno](https://en.wikipedia.org/wiki/Arduino_Uno) [doar în căutare] |
| Pini | 14 digitali (6 PWM), 7 analogici, 40 mA pe pin | Seeed wiki |
| Rezistența memoriei | **10.000 de cicluri flash, 100.000 EEPROM**; datele se păstrează 20 de ani la 85 °C și 100 de ani la 25 °C | [Microchip, fișa ATmega328P](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU08/ProductDocuments/DataSheets/ATmega48A-PA-88A-PA-168A-PA-328-P-DS-DS40002061B.pdf) |

- Contorul scris la 60 s în aceeași celulă EEPROM rezistă circa **69 de zile** [calcul: 100.000 min]. Ajunge pentru demo, nu pentru un produs. Pentru produs: rotația celulelor sau FRAM.

### Senzorii din Grove Beginner Kit

**Versiunea kitului contează.** Kiturile din octombrie 2025 au **DHT20** în loc de DHT11 și **SPA06-003** în loc de BMP280. Unele kituri mai vechi au deja DHT20 ([Seeed wiki, Beginner Kit](https://wiki.seeedstudio.com/Grove-Beginner-Kit-For-Arduino/)).

| Senzor | Conexiune | Domeniu și precizie | Sursa |
| --- | --- | --- | --- |
| DHT20 (temperatură, umiditate) | I2C 0x38 | umiditate ±3% RH tipic, 0–80% RH normal; temperatură **±0,5 °C** tipic, −40…80 °C; răspuns < 8 s | [fișa Aosong DHT20](https://ece-classes.usc.edu/ee459/library/datasheets/DHT20.pdf) |
| DHT11 (kituri vechi) | D3 | | Seeed wiki |
| BMP280 (presiune) | I2C 0x77 | 300–1100 hPa; ±1,0 hPa absolut (0–65 °C), ±0,12 hPa relativ | [fișa Bosch BMP280](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp280-ds001.pdf) |
| SPA06-003 (presiune, kituri noi) | I2C 0x77 sau 0x76 | 300–1100 hPa; **±0,3 hPa** absolut după Seeed, ±30 Pa absolut și ±3 Pa relativ după Adafruit | [Seeed wiki SPA06](https://wiki.seeedstudio.com/grove_barometer_sensor_spa06_003/); [Adafruit](https://learn.adafruit.com/adafruit-spa06-003-temperature-pressure-sensor) |
| Lumină | A6 | ieșire analogică prin LM358. Seeed spune că valoarea **„nu reprezintă exact” lumenii**. Vârful de sensibilitate e la 540 nm, răspunsul în 20–30 ms. Versiunile 1.1 și 1.2 au un fototranzistor LS06-S | [Seeed wiki, senzorul de lumină](https://wiki.seeedstudio.com/Grove-Light_Sensor/) |
| Sunet | A2 | microfon electret cu LM358, câștig 26 dB. Nu e un sonometru calibrat | [Seeed wiki, senzorul de sunet](https://wiki.seeedstudio.com/Grove-Sound_Sensor/) |
| Potențiometru | A0 | | Seeed wiki, Beginner Kit |
| Accelerometru LIS3DHTR | I2C 0x19 | ±2–16 g | același |

- Lumina se saturează la valori brute de 300 sau mai mult, adică circa 1,47 V [calculul nostru]. Scalarea noastră la 0–255 cu `constrain` (din `firmware/`) păstrează doar tiparul.
- **Problema găsită: barometrul poate minți fără să dea eroare pe un kit nou.** `BMP280::init()` din biblioteca Seeed încearcă de 5 ori să citească ID-ul 0x58, apoi **întoarce `true` oricum** ([Seeed_BMP280.cpp](https://github.com/Seeed-Studio/Grove_BMP280/blob/master/Seeed_BMP280.cpp); am verificat codul). SPA06-003 are ID-ul 0x11. Pe un kit cu SPA06, `firmware/TrueSignal/TrueSignal.ino:177` afișează „Sensor initialized!” și trimite o presiune greșită. **Decizia e pentru FW:** citește ID-ul cipului în ora cu kitul.

### Receptoare GNSS cu OSNMA pentru cutia de teren

Lista oficială EUSPA a receptoarelor cu OSNMA (declarată de producători și neverificată de EUSPA) include, printre altele ([GSC, Receivers implementing Galileo OSNMA](https://www.gsc-europa.eu/support-to-developers/galileo-compatible-devices/receivers-implementing-galileo-osnma)):
- **u-blox:** ZED-F9P, NEO-M9L, seria ZED-X20;
- **Septentrio:** mosaic-X5, Mosaic G5 T (timp, infrastructură critică), Mosaic G5 P8 (APNT, maritim, apărare), AsteRx-m3 Fg (maritim), PolaRx5;
- **Furuno:** GF-102, GF-103, GF-105S, GF-105G, GT-90, GT-100, GT-9001 (timp și sincronizare, infrastructură critică);
- **Quectel:** LC29H, LC79H, LC99T;
- **STMicroelectronics:** Teseo V;
- **Promarine:** proGPS 2002 (maritim).

| Model | Ce știm | Preț orientativ | Sursa |
| --- | --- | --- | --- |
| u-blox ZED-F9P (pe placa SparkFun GPS-RTK2) | OSNMA din firmware-ul HPG 1.50, doar la modelele L1/L2 după SparkFun. Holybro spune „toate ZED-F9P” cu HPG 1.51. Cheile se iau de la GSC | **259,95 USD** la SparkFun (varianta F9P de pe placă nu e specificată) | [SparkFun, forum](https://community.sparkfun.com/t/support-for-galileo-osnma-added-in-zed-f9p-hpg-1-50-firmware-l1-l2/59697); [Holybro](https://docs.holybro.com/gps-and-rtk-system/zed-f9p-h-rtk-series/galileo-osnma-support); [SparkFun, magazin](https://www.sparkfun.com/sparkfun-gps-rtk2-board-zed-f9p-qwiic-gps-15136.html) |
| u-blox NEO-F10T (modul de timp L1/L5) | OSNMA și secure boot; firmware de evaluare din Q2 2025 | | [u-blox NEO-F10T](https://www.u-blox.com/en/product/neo-f10t) |
| Septentrio mosaic-X5 | OSNMA din firmware 4.12.1, cu modurile off, loose și strict (strict cere timp NTP). Raportează și anti-bruiajul și anti-falsificarea AIM+ | **719,95 USD** placa SparkFun; **1.195 € fără TVA** kitul de dezvoltare | [driverul Septentrio](https://github.com/septentrio-gnss/septentrio_gnss_driver); [SparkFun](https://www.sparkfun.com/sparkfun-triband-gnss-rtk-breakout-mosaic-x5.html); [magazinul Septentrio](https://shop.septentrio.com/en/shop/mosaic-x5-devkit) |
| Septentrio mosaic-go | kit de evaluare | **695 € fără TVA** (un rezultat de căutare spunea 645 €) | [magazinul Septentrio](https://shop.septentrio.com/en/shop/mosaic-go-gnss-module-receiver-evaluation-kit) |

- **Semnalele de bruiaj și falsificare la u-blox (`UBX-SEC-SIG`)**, din [manualul DAN-F10N](https://content.u-blox.com/sites/default/files/documents/DAN-F10N_IntegrationManual_UBXDOC-963802114-13252.pdf):
  - `jammingState`: necunoscut, niciunul, avertizare (poziția încă bună) sau critic (fără poziție);
  - `spoofingState`: necunoscut, niciunul, indicat sau confirmat;
  - falsificarea **nu se poate detecta** dacă receptorul pornește deja sub atac.
  - Exact astea sunt intrările de care are nevoie verdictul nostru: OSNMA, plus starea de bruiaj și de falsificare, plus C/N0.
- **Nu am găsit dovadă de OSNMA** pentru NEO-F10N, MAX-M10S sau Quectel LG290P.

---

## 7. Verificarea afirmațiilor noastre

Am citit `docs/threat-model.md` și README-urile din `galileo/`, `egnos/`, `copernicus/`, `cams/`, `bridge/`, `firmware/` și `drill/`. **Nu am modificat niciunul.** Proprietarul fiecărui fișier decide.

### De corectat (greșit sau exagerat)

| # | Unde | Ce scrie | Problema | Corecția propusă | Sursa |
| --- | --- | --- | --- | --- | --- |
| 1 | `docs/strategy.md`, §5, tabelul scenariilor | „OSNMA în timp real” | OSNMA are oficial „Real time: NO”. Un tag se verifică abia după ce sosește cheia, în subcadrul următor (≥ 30 s; 5 minute la ADKD 12). Prima autentificare durează 130 s la cald și 300 s la pornirea caldă (95%) | „OSNMA verifică datele de navigație la fiecare subcadru de 30 s, cu o întârziere de cel puțin 30 s” | [OSNMA SDD 1.0, tabelele 1 și 7](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf) |
| 2 | `docs/strategy.md`, §4, tabelul „Ce există” | Satelitul IoT „nu are semnătură cap-coadă” | Kineis declară comunicații „sécurisées de bout en bout”. Nu putem spune că nu au. Putem spune doar că nu e descris niciun mecanism | „Documentația publică a modulului nu descrie autentificarea mesajului. Noi îl semnăm cap la cap, cu cheia noastră” | [FAQ Kineis](https://kineis.com/faq/); manualul KIM1 |
| 3 | `contracts/README.md`, sarcina CAMS | „Varianta clear-sky (McClear) e calculabilă și pentru momentul curent” | Prin ADS, nu: formularul permite cel mult ieri (D-1), inclusiv pentru clear-sky. SoDa spune D-2. Doar modelul local (pvlib) dă momentul curent, iar `cams/README.md` o spune deja corect | „Prin ADS, McClear și all-sky ajung cel mult până ieri. Pentru azi folosim calculul local” | [ECMWF, v4.6](https://confluence.ecmwf.int/spaces/CKB/pages/266592908/CAMS+solar+radiation+time-series+data+documentation); [SoDa](https://www.soda-pro.com/web-services/radiation/cams-mcclear) |
| 4 | `contracts/README.md`, sarcina CAMS | „Datele all-sky apar cu întârziere de zile” | Depășit: din februarie 2026, întârzierea e de 1 zi | „cu o zi întârziere” | [ECMWF](https://confluence.ecmwf.int/spaces/CKB/pages/266592908/CAMS+solar+radiation+time-series+data+documentation) |
| 5 | `egnos/README.md`, „Mesajele care arată pierderea integrității” | link la „EGNOS OS SDD 2.2” | În vigoare e **EGNOS OS SDD 3.0** (2024). Conținutul citat (MT0, UDREI) rămâne valabil | link spre `egnos_os_sdd_in_force.pdf` | [EGNOS, documente](https://egnos.gsc-europa.eu/library/technical-documents) |
| 6 | `egnos/README.md`, „Starea serviciului” | „Nu am verificat performanța pentru restul Mării Negre” | Se poate spune mai mult: zona de serviciu se oprește la 40° E, deci estul Mării Negre e în afară. Notificarea #29 (stația Haifa oprită, posibilă degradare în sud-est) e încă în vigoare | adăugat ca limită | [OS SDD 3.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf); [SN #29](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-29.pdf) |
| 7 | `galileo/README.md`, „Limite” | „OSNMAlib cere o sincronizare de timp (TS = 30 s)” | Imprecis: T_L = 30 s înseamnă o incertitudine a ceasului **sub 15 s** (B < T_L/2) pentru toate tag-urile și sub 165 s doar pentru ADKD 12. „TS” e în ICD numele câmpului pentru mărimea tag-ului | „cere ca ceasul să fie la mai puțin de 15 s de GST (T_L = 30 s)” | [Receiver Guidelines 1.3, §2.1 și anexa C](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf) |
| 8 | `cams/README.md`, „Limite” | ora recepției Kineis „poate întârzia ore” | Probabil exagerat: CNES dă circa 15 minute de la emițător la centrul de servicii, iar Kineis spune „câteva minute”. Un mesaj trimis când nu e niciun satelit deasupra se pierde (KIM1 nu are confirmări), nu întârzie | „poate întârzia câteva minute, până la circa 15” | [SpaceOps 2025, lucrarea 277](https://publications.spaceops.org/2025/download_by_id.php?id=0277); [FAQ Kineis](https://kineis.com/faq/) |
| 9 | `firmware/README.md` și codul FW | biblioteca „Grove - Barometer Sensor BMP280” | Pe un kit din octombrie 2025 cu SPA06-003, `init()` raportează succes și presiunea e greșită (secțiunea 6) | verificarea ID-ului cipului (0x58 la BMP280, 0x11 la SPA06) în ora cu kitul | [Seeed wiki, Beginner Kit](https://wiki.seeedstudio.com/Grove-Beginner-Kit-For-Arduino/); [Seeed_BMP280.cpp](https://github.com/Seeed-Studio/Grove_BMP280/blob/master/Seeed_BMP280.cpp) |
| 10 | `drill/README.md` și `copernicus/README.md` | produsul demo e tile-ul T16DDJ, care „ține locul imaginii portului” | Nu e greșit, dar e evitabil: Constanța are tile-urile **T35TPJ și T35TPK**. Produsele L1C au 610–790 MB, deci descărcarea durează mai mult decât la produsul de 3,4 MB | dacă e timp, verificarea pe un produs T35TPJ; altfel păstrăm nota | secțiunea 4 [API live] |

### Depășit în `docs/threat-model.md` (textul a rămas în urma codului)

| Riscul | Ce scrie | Ce e azi |
| --- | --- | --- |
| R1 | `TS_HMAC_KEY` e „`static const` fără `PROGMEM`, deci stă și în SRAM” | cheia e în PROGMEM și e copiată în RAM doar cât durează semnarea (`firmware/TrueSignal/TrueSignal.ino:141`, `firmware/README.md`) |
| R2, scenariul C | starea coruptă face decodorul să „pornească de la zero” | decodorul se oprește cu eroare (`bridge/README.md`, `bridge/decoder.py:119-126`) |
| R3, textul | limita de vechime are „implicit `0 = off`” | valorile implicite vin din `STALE_DEFAULT_MIN` (`dashboard/app.py:46-51`). Tabelul de rezumat spune deja „acoperit”, doar textul a rămas vechi |
| R5, textul | „nu lanțul până la o rădăcină”, fără alternativă | fixarea cheii e implementată. Există și varianta oficială: rădăcina CA-ului CDSE (`https://ca.cloudferro.com/certs/ca.crt`) din [documentația Traceability](https://documentation.dataspace.copernicus.eu/APIs/Traceability.html). Atenție: urmele din 2026 sunt semnate cu un certificat GeoTrust, nu cu CA-ul CDSE |

### Verificate și corecte

- OSNMA operațional din 24 iulie 2025 (`docs/strategy.md`) ([GSC](https://www.gsc-europa.eu/node/7200)).
- „OSNMA autentifică datele de navigație, nu semnalul” și nu prinde retransmiterea (strategy §9, `galileo/README.md`) ([OSNMA SDD 1.0, tabelul 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf); [InsideGNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)).
- PKID 2, în vigoare din 10.12.2025 (`galileo/README.md`) (fișierul Merkle al GSC).
- `UTC = GST − 18 s` (`galileo/README.md`): fără secundă intercalară până la sfârșitul lui 2026.
- Marea Neagră printre zonele cu bruiaj și falsificare (strategy §1) ([EASA SIB 2022-02R4](https://ad.easa.europa.eu/blob/EASA_SIB_2022_02R4.pdf/SIB_2022-02R4_1)).
- GEO-urile EGNOS: PRN 121 și 136 operaționale, 123 de test (`egnos/README.md`) ([SN #33](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-33.pdf), [SN #34](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-34.pdf)).
- UDREI 14 și 15, expirarea în 12 s, MT0 (`egnos/README.md`) ([Navipedia](https://gssc.esa.int/navipedia/index.php/The_EGNOS_SBAS_Message_Format_Explained); [OS SDD 3.0, tabelul 4](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf)).
- EGNOS v2 augmentează doar GPS L1, iar SBAS nu e autentificat (`egnos/README.md`) ([OS SDD 3.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf); [EUSPA 2025](https://egnos.gsc-europa.eu/sites/default/files/2025-10/1_EUSPA_JMP_EGNOS_program_status.pdf)).
- Catalogul CDSE are MD5 și BLAKE3 peste arhiva ZIP, iar Traceability semnează RSA-SHA256 (`copernicus/README.md`) [API live].
- Tokenul CDSE expiră în 10 minute; certificatul Trace de acum expiră pe 30.12.2026 (`copernicus/README.md`) ([Quotas](https://documentation.dataspace.copernicus.eu/Quotas.html); [API live]).
- Cota ADS de „câteva sute” de cereri pe zi (`cams/README.md`): 500 ([ECMWF](https://confluence.ecmwf.int/spaces/CKB/pages/266592908/CAMS+solar+radiation+time-series+data+documentation)).
- 184 de biți (23 de octeți) pe mesaj Kineis (`contracts/README.md`) ([manualul KIM1](https://static.helpjuice.com/helpjuice_production/uploads/upload/image/10644/direct/1658413291767-KINEIS-NT-19-0018%20Kim1%20Integration%20Manual%20v2.3.pdf)). Oferta comercială din 2024 spune însă 19 octeți [doar în căutare].
- Un mesaj la 60 s în firmware respectă pauza minimă din manualul KIM1 și permite și poziția Doppler (sub 120 s).
- 2 KB RAM și 100.000 de scrieri EEPROM, deci circa 69 de zile la un mesaj pe minut (`docs/threat-model.md`) ([Microchip](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU08/ProductDocuments/DataSheets/ATmega48A-PA-88A-PA-168A-PA-328-P-DS-DS40002061B.pdf)).
- HMAC de 64 de biți: 2⁶³ încercări la 10⁶/s înseamnă ≈ 292.000 de ani (`docs/threat-model.md`) [calcul refăcut].
- Senzorul de lumină nu e calibrat (strategy §9, `cams/README.md`) ([Seeed wiki](https://wiki.seeedstudio.com/Grove-Light_Sensor/)).

---

## 8. Întrebări tehnice probabile

**1. „Ce face OSNMA, concret?”**
Galileo semnează datele de navigație (orbită, ceas, stare și parametrii de timp). Receptorul verifică un MAC de 40 de biți cu o cheie dezvăluită 30 de secunde mai târziu, dintr-un lanț TESLA a cărui rădăcină e semnată ECDSA P-256. Azi, lanțul folosește HMAC-SHA-256 cu chei de 128 de biți ([OSNMA SDD 1.0](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf); [logurile noastre]).

**2. „Și ce nu face?”**
Nu autentifică distanța măsurată, deci nici poziția. Nu prinde retransmiterea semnalului autentic și nu ajută la bruiaj. SDD-ul o spune explicit: „Ranging: NO”. Autentificarea semnalului vine cu SAS pe E6 și cu OS-A pe a doua generație ([OSNMA SDD 1.0, tabelul 1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).

**3. „Cât durează până la primul ok?”**
În 95% din cazuri: 130 s cu cheile deja în memorie, 300 s doar cu cheia publică și până la 6 ore de la zero, pentru că cheia publică e difuzată la 6 ore. Noi o preîncărcăm, deci pornim „cald”. Pe galmon am măsurat circa un minut ([OSNMA SDD 1.0, anexa D](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf)).

**4. „Ce se întâmplă dacă cineva vă strică ceasul?”**
OSNMA cere ca ceasul să fie la mai puțin de 15 s de timpul Galileo, sau la mai puțin de 165 s pentru tag-urile lente. Altfel nu trebuie folosit. Ghidul recomandă un ceas extern sau NTP securizat, iar o lucrare din 2025 arată atacul care combină ceasul cu semnalul ([Receiver Guidelines 1.3](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf); [arXiv 2501.09246](https://arxiv.org/abs/2501.09246)).

**5. „Fără receptor, ce detectați de fapt?”**
La fața locului, nimic. Arătăm verificarea reală OSNMA pe date de la alt receptor și stratul care combină sursele. În cutia de teren intră un receptor din lista EUSPA, de exemplu ZED-F9P (≈ 260 USD placa) sau mosaic-X5 (≈ 720 USD placa). Acesta dă OSNMA și indicatori de bruiaj și falsificare ([lista GSC](https://www.gsc-europa.eu/support-to-developers/galileo-compatible-devices/receivers-implementing-galileo-osnma); [SparkFun](https://www.sparkfun.com/sparkfun-triband-gnss-rtk-breakout-mosaic-x5.html)).

**6. „Cum ați prinde retransmiterea?”**
Prin verificări în afara OSNMA, din lista oficială: AGC comparat cu C/N0, salturi de timp față de un ceas local, poziția comparată cu locul cunoscut al unui amplasament fix și o poziție independentă, Doppler Kineis ([Receiver Guidelines 1.3, anexa D](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf)).

**7. „Mesajele EGNOS sunt autentificate?”**
Nu. Au doar CRC-24 contra erorilor de transmisie. Autentificarea SBAS apare în planul EUSPA după 2030, odată cu EGNOS v3 ([EUSPA, 2025](https://egnos.gsc-europa.eu/sites/default/files/2025-10/1_EUSPA_JMP_EGNOS_program_status.pdf)). EGNOS ne spune dacă **sistemul** e de încredere, nu dacă semnalul din port e curat.

**8. „EGNOS acoperă Marea Neagră?”**
Zona de serviciu merge până la 40° E: Constanța da, coasta Georgiei nu. ESMAS acoperă doar apele de coastă ale statelor UE. O notificare în vigoare avertizează că performanța poate fi degradată în sud-est după oprirea stației Haifa ([OS SDD 3.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_os_sdd_in_force.pdf); [ESMAS SDD](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_esmas_sdd_in_force.pdf); [SN #29](https://egnos.gsc-europa.eu/sites/default/files/documents/service_notice-29.pdf)).

**9. „Cât de repede alertează EGNOS?”**
Sub 6 s în aviație și ≤ 5,2 s în serviciul maritim. Prin EDAS mai adăugăm circa 1,2 s, pentru că latența SISNeT e ≤ 1,15 s în 95% din cazuri ([SoL SDD 3.6](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_sol_sdd_in_force.pdf); [ESMAS SDD](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_esmas_sdd_in_force.pdf); [EDAS SDD 3.0](https://egnos.gsc-europa.eu/sites/default/files/documents/egnos_edas_sdd_in_force.pdf)).

**10. „Cum știți că imaginea Copernicus nu e modificată?”**
Avem trei verificări:
- sumele MD5 și BLAKE3 din catalog, peste arhiva descărcată;
- urma Traceability, semnată RSA-SHA256 cu un certificat pe `trace.dataspace.copernicus.eu`;
- BLAKE3 pentru fiecare fișier din produs, deci vedem exact ce bandă s-a schimbat.

Limita: toate trei vin de la CDSE ([CDSE Traceability](https://dataspace.copernicus.eu/node/347); [API live]).

**11. „Cât de proaspete sunt imaginile pentru Constanța?”**
Sentinel-1 (radar, ziua și noaptea, prin nori) trece de două ori la 6 zile și apare în CDSE după 40–77 de minute. Sentinel-2 (optic) trece la 2–5 zile, iar produsul apare după circa 2,5–6 ore (L1C de la 2 h 40 min, L2A până la 5 h 45 min) [API live, ultima lună].

**12. „De ce ajunge un HMAC de 64 de biți? Ce faceți cu duplicatele?”**
Fără cheie, fiecare încercare are o șansă de 2⁻⁶⁴, iar încercările trec una câte una prin satelit (un mesaj la cel puțin 60 s). Un contor semnat respinge repetarea. Exact același mesaj primit în 10 minute e tratat ca duplicat, nu ca atac: aceeași idee ca la webhook-urile semnate cu marcaj de timp ([manualul KIM1](https://static.helpjuice.com/helpjuice_production/uploads/upload/image/10644/direct/1658413291767-KINEIS-NT-19-0018%20Kim1%20Integration%20Manual%20v2.3.pdf); `bridge/README.md`).

**13. „Kineis nu e deja securizat?”**
Documentația publică a KIM1 descrie doar CRC-16 și BCH, adică detecție și corecție de erori. Nu descrie autentificare. Kineis declară securitate cap-coadă fără să publice mecanismul, iar platforma terță vede mesajul. De aceea semnăm noi, cu cheia noastră ([manualul KIM1](https://static.helpjuice.com/helpjuice_production/uploads/upload/image/10644/direct/1658413291767-KINEIS-NT-19-0018%20Kim1%20Integration%20Manual%20v2.3.pdf); [FAQ Kineis](https://kineis.com/faq/)).

**14. „Bugetul radio și energia?”**
KIM1 emite 1 W la 400 bit/s, 920 ms pentru 23 de octeți, cu 450–550 mA la 5 V. Cu încălzirea oscilatorului, iese circa 2,5 J pe mesaj. Emisia e doar în 401,620–401,680 MHz. Modulul nu poate recepționa, deci nu există confirmări ([fișa KIM1](https://static.helpjuice.com/helpjuice_production/uploads/upload/image/10644/direct/1658412966976-KINEIS-SP-20-0147%20KIM1%20Datasheet%20v2.0.pdf)).

**15. „Poziția Doppler e precisă?”**
Clasele Argos sunt 3 (< 250 m), 2 (250–500 m) și 1 (500–1500 m) și cer cel puțin 4 mesaje pe trecere. Kineis anunță 200 m – 1 km pentru un dispozitiv fix, ca serviciu plătit. Ajunge să vedem că o cutie fixă a fost mutată, nu pentru navigație. Încă nu știm dacă platforma hackathonului o oferă ([manualul Argos](https://www.argos-system.org/cls-argos-system-user-manual); [Kineis](https://kineis.helpjuice.com/services-overview/native-positioning-service) [doar în căutare]).

---

## Ce nu am putut verifica

- Puterea minimă GPS L1 C/A (−158,5 dBW): doar o sursă secundară; IS-GPS-200 nu s-a putut descărca.
- NAGU 2026007 (reînnoirea lanțului TESLA, 28.01.2026): doar în căutare. Schimbarea CIDKR din 0 în 1 se vede însă în logurile noastre.
- O hartă a performanței EGNOS pentru Marea Neagră, după oprirea stației RIMS de la Haifa.
- Data intrării în serviciu a EGNOS v3 (EUSPA dă doar un program fără marjă de risc).
- Clasele oficiale de latență Sentinel-2 (pagina ESA nu s-a deschis); o hartă oficială a revizitării pentru România.
- Precizia numerică CAMS all-sky (bias, RMSE) pentru zona noastră.
- Kineis: latența oficială în minute, revizitarea oficială la 44° N, precizia serviciului Doppler, dacă KIM1 se califică pentru el, dacă platforma Verhaert îl expune și cum funcționează „securitatea cap-coadă” declarată.
- 19 sau 23 de octeți în oferta comercială Kineis actuală.
- Ce versiune de senzor de lumină și ce barometru are kitul nostru. Se vede doar pe placă.
- OSNMA pe u-blox NEO-F10N, MAX-M10S și Quectel LG290P; dacă OSNMA sau AIM+ Premium e o licență plătită la Septentrio.
