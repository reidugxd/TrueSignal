# Planul de răspuns și recuperare

Pornit din strategy.md (notă internă), secțiunea 8. Pentru fiecare tip de alertă: cine e anunțat, ce se face în primele 15 minute, cum se revine și ce dovezi se păstrează.

**Stare:** propunere pentru pilot, nevalidată cu un operator. Rolurile sunt generice: le înlocuiește operatorul cu oamenii și numerele lui. TrueSignal dă verdictul și dovada, iar decizia rămâne la om.

Dashboard-ul afișează secțiunile de mai jos lângă fiecare alertă. Marcajele `<!-- plan:... -->` le folosește dashboard-ul (`dashboard/plan.py`), deci nu le șterge.

Roluri folosite:
- **Dispecerul de serviciu**: vede dashboard-ul și pornește planul.
- **Responsabilul de securitate**: cel care răspunde de incidente și de raportarea NIS2 la operator.
- **Echipa de teren**: oamenii care pot ajunge fizic la loc (port sau parc eolian).

<!-- plan:galileo -->
## Galileo `alert`: navigația nu mai e autentică (OSNMA)

**Cine e anunțat:** dispecerul de serviciu, responsabilul de securitate. La terminalul din port: căpitănia și navele care manevrează, prin VHF. La parcul eolian: centrul de dispecerat al rețelei, dacă sincronizarea de timp depinde de GNSS.

**Primele 15 minute**
1. Se confirmă pe dashboard sateliții cu tag-uri eșuate (`sats_failed`) și dacă alerta e a locului sau globală.
2. Poziția și timpul din GNSS nu se mai folosesc pentru decizii. Se trece pe surse fără GNSS: ceasul local, radarul, VHF, pilotajul.
3. Se anunță navele și dispecerul că GNSS e suspect în zonă.
4. Se notează ora începutului și se salvează fișa verdictului.

**Revenire:** se revine pe GNSS după 30 de minute de `ok` continuu la locul afectat, cu acordul responsabilului de securitate.

**Dovezi:** fișa verdictului, logurile OSNMAlib ale perioadei, lista sateliților afectați.
<!-- /plan -->

<!-- plan:copernicus -->
## Copernicus `alert`: produsul Sentinel e modificat

**Cine e anunțat:** dispecerul de serviciu, responsabilul de securitate și cine folosește imaginea (raportul de stare, evaluarea pagubelor).

**Primele 15 minute**
1. Imaginea nu se folosește în niciun raport sau decizie.
2. Se notează fișierele modificate din eveniment (`files_changed`).
3. Se descarcă din nou produsul din Copernicus Data Space și se verifică cu `cop_verify.py verify`.
4. Copia modificată nu se șterge: se mută într-un loc protejat, ca probă.

**Revenire:** se folosește doar copia care dă `ok`. Se verifică pe unde a trecut copia modificată (stocare, e-mail, partajare).

**Dovezi:** copia modificată, sumele de control, fișa verdictului.
<!-- /plan -->

<!-- plan:kineis -->
## Kineis `alert`: mesaj modificat sau repetat de pe teren

**Cine e anunțat:** dispecerul de serviciu, responsabilul de securitate. Echipa de teren, dacă alerta se repetă.

**Primele 15 minute**
1. Mesajele respinse ale locului se ignoră. Valorile din ele nu sunt de încredere (`verified: false`).
2. Se vede tipul: semnătură greșită (modificat sau cheie greșită) ori contor repetat (mesaj vechi retrimis).
3. Mai multe eșecuri HMAC într-o oră înseamnă sondare posibilă. Echipa de teren e trimisă să verifice placa și sigiliul cutiei.
4. Senzorul se urmărește pe celelalte surse ale locului (CAMS, vizită).

**Revenire:** dacă placa a fost atinsă sau cheia poate fi compromisă: cheie nouă (`bridge/make_key.py --rotate`), placa reprogramată, starea decodorului resetată, cu procedura din `bridge/README.md`. Altfel, după primul mesaj autentic cu contor nou.

**Dovezi:** mesajele brute (`raw`), contoarele, fișa verdictului.
<!-- /plan -->

<!-- plan:cams -->
## CAMS `alert`: senzorul de teren nu se potrivește cu cerul

**Cine e anunțat:** dispecerul de serviciu, echipa de teren.

**Primele 15 minute**
1. Senzorul e marcat suspect. Mesajul poate fi autentic (HMAC valid) și totuși fals: senzor acoperit, mutat sau citire falsă la sursă.
2. Se verifică cu o cameră a locului, dacă există, sau se programează o vizită.
3. Măsurătorile senzorului nu se folosesc în decizii până la verificare.

**Revenire:** după curățare sau reinstalare, se compară din nou cu CAMS. Se revine când citirile urmează iar curba cerului senin.

**Dovezi:** seria de lumină, valorile CAMS (`ghi_clear_wm2`), fișa verdictului, poza de la vizită.
<!-- /plan -->

<!-- plan:egnos -->
## EGNOS `alert`: poziția GPS augmentată nu e de încredere

Alerta vine dintr-un GEO EGNOS care emite MT0 („Don't use”) sau dintr-un satelit GPS vizibil marcat UDREI 15 („Do Not Use”). Datele sunt simulate până la aprobarea contului EDAS.

**Cine e anunțat:** dispecerul de serviciu. La terminalul din port: piloții, VTS și operatorii care folosesc poziție GPS de precizie (acostare, macarale automatizate, dragare).

**Primele 15 minute**
1. Se citește pe dashboard ce a declanșat alerta: MT0 pe un GEO (`geo_status`) sau UDREI 15 pe anumiți sateliți GPS (`geos`).
2. Corecțiile și integritatea EGNOS nu se mai folosesc: la MT0, pe acel GEO; la UDREI 15, pe sateliții afectați.
3. Manevrele de precizie trec pe mijloace independente: radar, AIS, repere vizuale, DGNSS de la balize sau Galileo autentificat (sursa `galileo`).
4. Se compară cu Galileo OSNMA. EGNOS în alertă și Galileo `ok` indică o problemă de sistem EGNOS sau GPS. Ambele verzi, dar cu poziții care nu se potrivesc, indică o problemă locală (bruiaj, spoofing), pe care EGNOS nu o vede.

**Revenire:** după ce GEO-ul nu mai emite MT0 și sateliții relevanți au din nou UDREI 0–13, cu `ok` continuu cel puțin 30 de minute. Valoarea e propunerea noastră, ca la Galileo.

**Dovezi:** fișierele EMS ale perioadei, `geo_status` și `geos` din evenimente, fișa verdictului.

**Limită:** EGNOS v2 augmentează doar GPS L1 și ajunge la noi prin internet (EDAS), nu de la un receptor din port. E o unealtă de supraveghere, nu de navigație. Pentru apropierea de port, cadrul oficial e ESMAS.
<!-- /plan -->

<!-- plan:maritime-warning -->
## Nave fără AIS `warning`: radarul vede nave care nu transmit AIS (Sentinel-1, GFW)

La o trecere Sentinel-1 peste port și radă, Global Fishing Watch a detectat nave pe care nu le-a putut potrivi cu nicio poziție AIS. Sursa nu dă niciodată `alert`: datele vin cu 3–5 zile întârziere și o singură sursă nu susține o alertă. **Nu e automat un atac:** AIS-ul poate fi oprit legal sau din greșeală, nava poate fi militară, de stat sau mică, potrivirea poate fi ratată, iar o geamandură sau o platformă poate fi detectată greșit.

**Cine e anunțat:** dispecerul de serviciu. Verificarea o face VTS-ul sau căpitănia portului. **Fără escaladare automată:** responsabilul de securitate e anunțat doar dacă verificarea nu explică detecția.

**Primele 15 minute**
1. Se notează trecerea (`pass_time`, cu întârzierea ei), numărul de nave fără AIS și pozițiile lor (`without_ais_positions`, centre de celule de 1 km, puncte mov pe hartă).
2. Se întreabă VTS-ul sau căpitănia portului: ce nave erau atunci în acele celule, conform jurnalului VTS și radarului de coastă.
3. Se verifică dacă detecția se repetă în aceeași celulă la mai multe treceri. Poate fi un obiect fix pe care GFW nu l-a filtrat.
4. Se compară cu celelalte surse ale terminalului (Galileo, EGNOS), pentru aceeași perioadă.

**Revenire:** detecția explicată (navă cunoscută cu AIS oprit, obiect fix) se notează în jurnal, cu explicația. Sursa revine la `ok` la prima trecere fără nave fără AIS. O detecție neexplicată, repetată, se trece responsabilului de securitate.

**Dovezi:** evenimentul trecerii (`detections`, `with_ais`, `without_ais`, `interval`, `dataset`), răspunsul VTS, fișa verdictului.

**Atribuire:** datele de detecție vin de la Global Fishing Watch („Powered by Global Fishing Watch”, CC BY-NC 4.0).
<!-- /plan -->

<!-- plan:gnss-interference -->
## Interferență GNSS probabilă: mai multe surse de navigație se degradează împreună

Dashboard-ul arată un banner de incident când, la același loc și în aceeași fereastră (implicit 30 de minute), cel puțin două surse independente din grupul GNSS se degradează: Galileo OSNMA, EGNOS și nave fără AIS (indiciu de navigație afectată). Două surse dau încredere medie, trei dau încredere ridicată. Luate separat, sursele pot părea explicabile. Împreună, seamănă cu Novorossiysk 2017, unde fiecare receptor spunea că totul e în regulă.

**Se tratează ca un singur incident, nu ca alerte separate.** Pașii de mai jos înlocuiesc, pe durata incidentului, pașii fiecărei surse (Galileo, EGNOS, nave fără AIS), fără să-i anuleze.

**Cine e anunțat:** dispecerul de serviciu și responsabilul de securitate, imediat. Autoritatea: la terminalul din port, VTS-ul și căpitănia portului; la parcul eolian, dispecerul energetic (centrul de dispecerat al rețelei).

**Primele 15 minute**
1. Se deschide un singur incident, cu ora primei surse degradate și lista surselor din banner. Se salvează fișa verdictului fiecărui loc afectat.
2. **Toate locurile din zonă** trec pe surse fără GNSS, nu doar locul cu banner: ceasul local sau sincronizarea prin rețea, radarul, VHF, pilotajul, reperele vizuale. Poziția și timpul din GNSS nu se mai folosesc pentru decizii.
3. Se anunță autoritatea (VTS sau căpitănia portului, ori dispecerul energetic): zona, ora de început, sursele care se degradează, încrederea.
4. Responsabilul de securitate pregătește **avertizarea timpurie NIS2 în 24 de ore** (vezi „Raportarea incidentelor” mai jos): ora primei alerte, sursele implicate și întrebarea dacă pare cauzat de acțiuni răuvoitoare.

**Revenire:** după ce toate sursele implicate dau `ok` continuu cel puțin 30 de minute și bannerul dispare, cu acordul responsabilului de securitate. Se revine loc cu loc, întâi la locul cu încrederea cea mai mică. Dacă interferența revine în aceeași zi, se rămâne pe surse fără GNSS până la analiza incidentului.

**Dovezi:** fișele verdictului tuturor locurilor afectate, cronologia surselor din fereastra incidentului, logurile OSNMAlib, fișierele EMS, trecerea Sentinel-1, răspunsul autorității și ora fiecărui pas.
<!-- /plan -->

<!-- plan:warning -->
## `warning`: verificare incompletă sau îndoielnică

**Cine e anunțat:** dispecerul de serviciu.

**Primele 15 minute**
1. Se citește motivul (`reason`): metadate din cache, cheie nefixată, senzor care nu răspunde, lumină neobișnuită.
2. Sursa nu se tratează ca `ok`. Datele ei se folosesc cu prudență.
3. Dacă `warning` durează peste o oră, se tratează ca alertă.

**Revenire:** când sursa dă din nou `ok`.
<!-- /plan -->

<!-- plan:unknown -->
## `unknown` prelungit: o sursă tăcută

**Cine e anunțat:** dispecerul de serviciu. Responsabilul de securitate, dacă tăcerea se suprapune cu alte alerte.

**Primele 15 minute**
1. O sursă tăcută e tratată ca problemă, nu ca `ok`. Bruiajul se poate vedea întâi ca tăcere.
2. Se verifică legătura: modulul pornit, rețeaua, serviciul extern (galmon, CDSE, ADS, platforma Kineis).
3. Pentru Kineis: se verifică orarul trecerilor satelitului înainte de a declara problema.

**Revenire:** când sursa trimite din nou evenimente.
<!-- /plan -->

## Raportarea incidentelor (NIS2 și CER)

Termenele de mai jos sunt citite în [OUG 155/2024, forma consolidată](https://legislatie.just.ro/Public/DetaliiDocument/293121) (modificată prin Legea 124/2025) și în [Directiva CER 2022/2557](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022L2557). Detaliile sunt în `docs/research/market.md`, secțiunea 3. Responsabilul de securitate decide dacă incidentul e „semnificativ” și îl raportează. TrueSignal nu raportează singur.

**Cine intră sub obligație:** întreprinderile mari din energie și transport sunt entități esențiale NIS2 (OUG 155/2024, art. 5). O entitate identificată drept critică după legea CER (Legea 294/2024) e automat entitate esențială NIS2, indiferent de mărime (art. 5 alin. 1 lit. c).

**NIS2, către CSIRT-ul național (DNSC), prin platforma PNRISC (OUG 155/2024, art. 15):**

| Termen | Ce se trimite | Ce dă TrueSignal |
| --- | --- | --- |
| **24 de ore** de la aflarea incidentului | avertizare timpurie: pare cauzat de acțiuni ilicite sau răuvoitoare? poate avea impact transfrontalier? | ora primei alerte și fișa verdictului, ca ciornă |
| **72 de ore** | raportarea incidentului: evaluarea inițială a gravității și impactului, indicatorii de compromitere, dacă există | sursele în alertă, dovezile (hash-uri, HMAC, contoare, sateliți OSNMA) |
| la cerere | raport intermediar | fișele noi ale verdictului |
| **cel mult o lună** de la raportarea de 72 h | raport final: descriere, tipul amenințării sau cauza, măsurile de atenuare, impactul transfrontalier | pașii din acest plan, cu ora fiecăruia |
| **6 ore** de la orice informație despre impact transfrontalier | informare (art. 15 alin. 3) | |

Sancțiunile pentru entitățile esențiale ajung la 10 milioane de euro sau 2% din cifra de afaceri anuală mondială, valoarea mai mare (art. 60 alin. 2).

**CER (Directiva 2022/2557, art. 15):** notificare inițială către autoritate **în cel mult 24 de ore**, raport detaliat **în cel mult o lună**. Directiva cere și rutine de alertă și exerciții (art. 13): exercițiul de criză (`drill/`) și acest plan sunt exact asta. Termenele din legea românească (Legea 294/2024) pentru evaluarea riscului și planul de reziliență **nu le-am citit în text**. Am folosit directiva și [DLA Piper](https://www.dlapiper.com/en/insights/publications/2026/07/deadline-approaching-for-identification-of-critical-entities-in-romania).

TrueSignal produce **dovezi pentru audit** și **ciorne pentru raportare** (fișa verdictului), nu conformitate NIS2 sau CER.

## După incident

- Fișele verdictului și dovezile se păstrează împreună, cu ora fiecărui pas.
- În maximum o săptămână: o analiză fără vinovați (ce a mers, ce nu, ce schimbăm în plan).
