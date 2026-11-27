# Planul de răspuns și recuperare

Pornit din [strategy.md](strategy.md), secțiunea 8. Pentru fiecare tip de alertă: cine e anunțat, ce se face în primele 15 minute, cum se revine și ce dovezi se păstrează.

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
## EGNOS `alert`: integritatea EGNOS pierdută (extra, planificat)

**Cine e anunțat:** dispecerul de serviciu. Pentru navele care folosesc serviciul maritim: căpitănia.

**Primele 15 minute**
1. Corecțiile și mesajele de integritate EGNOS nu se folosesc.
2. Se trece pe GNSS fără augmentare, cu marjele mai mari, sau pe surse fără GNSS.

**Revenire:** după ce integritatea e anunțată din nou.

**Dovezi:** mesajele EDAS ale perioadei, fișa verdictului.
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

## Raportarea incidentelor (NIS2)

Raportarea către DNSC, autoritatea competentă în România, se face după regulile NIS2 transpuse prin OUG 155/2024. **De verificat** în textul OUG 155/2024: dacă operatorul intră sub obligație, ce termene se aplică și ce conține raportul. Nu dăm termene aici până nu sunt verificate.

TrueSignal produce **dovezi pentru audit** (fișa verdictului), nu conformitate NIS2.

## După incident

- Fișele verdictului și dovezile se păstrează împreună, cu ora fiecărui pas.
- În maximum o săptămână: o analiză fără vinovați (ce a mers, ce nu, ce schimbăm în plan).
