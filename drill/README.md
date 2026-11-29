# Exercițiul de criză pe două locuri

Scenariul din `docs/strategy.md`, secțiunea 7, jucat pe terminalul din portul Constanța (`constanta-terminal`) și pe parcul eolian din Dobrogea (`dobrogea-wind`), cu lanțurile **reale** ale modulelor.

## Pornire

```bash
./dashboard/run.sh drill            # dashboard-ul (pagina HTML, http://127.0.0.1:8501) pe data/events-drill/, într-un terminal
drill/run_drill.sh                  # alt terminal: Enter între pași (prezentare live)
drill/run_drill.sh --pause 20       # pauză de 20 s între pași, fără Enter
drill/run_drill.sh --fast           # fără pauze (~25 s, din care Copernicus cere rețea)
drill/run_drill.sh --stop-after 2   # se oprește după pasul 2
drill/run_drill.sh --start 2026-11-26T10:00:00Z   # T0; implicit ieri, 10:00 UTC
```

Fără terminal interactiv, modul cu Enter devine `--fast`.

Cere mediile modulelor deja create (`galileo/.venv`, `copernicus/.venv`, `cams/.venv`, `egnos/.venv`, `maritime/.venv`, `dashboard/.venv`; `adsb/monitor.py` folosește doar biblioteca standard și rulează cu `dashboard/.venv`), plus produsul Copernicus și copia lui modificată în `copernicus/downloads/` (vezi `copernicus/README.md`).

## Ce scrie

- `data/events-drill/*.jsonl`: șterse și refăcute la fiecare rulare. `data/events/`, cu datele reale, nu e atins.
- `data/events-drill/.work/`: ieșirea brută a modulelor, înainte să fie pusă pe ceasul exercițiului.
- `data/bridge-state-sim.json`: starea simulărilor Kineis (aceeași ca în `bridge/README.md`).

**Cheia Kineis.** Scriptul generează la fiecare rulare o cheie HMAC doar pentru exercițiu. Cheia stă numai în mediul procesului: nu e afișată, nu e scrisă pe disc și nu atinge `.env`. Decodorul o ia din mediu înaintea celei din `.env`. Fiind nouă la fiecare rulare, decodorul pornește contorul simulării de la zero, deci rularea e repetabilă. Pe date simulate merge orice cheie. Pentru placa reală contează doar cheia din `.env`.

## Pașii

Ceasul exercițiului începe la T0. Dashboard-ul îl folosește ca „acum”, iar limitele de vechime rămân pornite.

| Pas | Ceas | Loc | Ce rulează | Verdict așteptat (verificat de script) |
| --- | --- | --- | --- | --- |
| pregătire | | | `galileo/run_osnma.py sbf` (curat) și `sbf --tamper-svid 19`; `bridge/simulate.py demo --start T0`; `egnos/simulate.py` `normal` de la T0 și `lost` de la T0+25, apoi `egnos/monitor.py --site constanta-terminal`; `maritime/gfw.py --sample normal` și `--sample dark`; `adsb/monitor.py --site constanta-terminal --sample normal` și `--sample jammed`, puse pe ceas cu `replay.py adsb` (o citire la 5 min: normal T0..+25, bruiaj +29..+69) | |
| 0 | T0 .. +20 min | ambele | Galileo: subcadrele reale. `cop_verify.py verify` pe original. Mesajele Kineis 1–3 prin `bridge/decoder.py --site dobrogea-wind`. `cams/check.py` | Constanța `ok` (5 din 5: Galileo, Copernicus, EGNOS, nave fără AIS, ADS-B), Dobrogea `ok` (4 din 4, fără ADS-B) |
| 1 | +21 min | Constanța | tag-urile lui E19 nu se mai verifică | Constanța `alert` (Galileo), Dobrogea `ok` |
| 2 | +24 min | Constanța | `cop_verify.py verify` pe copia modificată (banda B04) | Constanța `alert` (Galileo, Copernicus), Dobrogea `ok` |
| 3 | +28 .. +30 min | Constanța | EGNOS (extra): GEO-ul PRN 136 emite MT0, apoi UDREI 15 pe sateliții GPS cu PRN par | Constanța `alert` (și EGNOS), ADS-B încă `ok`, Dobrogea `ok`, fără EGNOS |
| 3b | +29 min | Constanța | ADS-B (extra): 8 din 26 de avioane cu integritate raportează NIC/NACp 0 (`adsb/monitor.py --sample jammed`) | Constanța `alert` (și ADS-B), Dobrogea `ok`, fără ADS-B |
| 4 | +30 min | Constanța | nave fără AIS (extra): GFW publică o trecere Sentinel-1 de acum 3 zile, cu 2 nave fără AIS în radă | Constanța `alert`, nave fără AIS `warning` (sursa nu dă niciodată `alert`); Dobrogea `ok` |
| 4b | +21 .. +30 min | Constanța | corelarea: Galileo (de la +21), EGNOS (de la +28), ADS-B (de la +29) și navele fără AIS (trecerea publicată la +30) s-au degradat în aceeași fereastră de 30 de minute | corelare `gnss_interference` la Constanța, încredere `high`, cu Galileo, ADS-B și navele fără AIS; EGNOS apare ca explicație alternativă (`alt_cause: egnos_integrity`), nu ca vot (`replay.py correlate --expect constanta-terminal=gnss_interference:high:galileo+maritime+adsb`); verdictul nu se schimbă |
| 5 | +30 .. +40 min | Dobrogea | mesajul Kineis 4 (modificat) și 5 (vechi, retrimis) | Dobrogea `alert` (Kineis); CAMS devine `unknown`, vechi: mesajele respinse nu primesc verificare CAMS. Constanța: ADS-B rămâne `alert` |
| 6 | +50 .. +70 min | Dobrogea | mesajul 6 (bun), apoi `simulate.py day --covered`: mesaje autentice cu senzorul acoperit. `cams/check.py` | Dobrogea `alert` (CAMS: senzor întunecat ziua), Kineis `ok`; Constanța `alert` |
| 7 | | ambele | pașii din `docs/response-plan.md` pentru fiecare sursă în alertă | neschimbat |

După fiecare pas, scriptul calculează verdictul cu același cod ca dashboard-ul (`dashboard/verdict.py`). Dacă nu e cel așteptat, scrie `VERIFICARE ESUATA` și se oprește. La pasul 4b verifică la fel corelarea între surse (`correlate` din `dashboard/verdict.py`); `--stop-after 4` include pasul 4b. La sfârșitul exercițiului apare și o corelare `field_compromise` la Dobrogea (Kineis respins și CAMS neplauzibil în aceeași fereastră), care nu e verificată de script.

## Ce e real și ce e simulat

| Sursă | Real | Simulat | `site` |
| --- | --- | --- | --- |
| Galileo, global | OSNMAlib pe înregistrarea reală Septentrio (12 dec. 2025), verificare reală | doar ora: subcadrele (30 s) sunt puse pe ceasul exercițiului | global: joacă rolul fluxului galmon, intră la ambele locuri |
| Galileo, terminal | aceeași verificare reală | efemeridele lui E19 modificate (`--tamper-svid 19`), marcat `simulated` | `constanta-terminal` |
| Copernicus | `cop_verify.py verify` real, pe un produs Sentinel-2 real, cu catalogul și urma semnată CDSE | copia modificată (atac jucat, marcat `simulated`). Produsul e cel real peste Constanța: tile-ul T35TPJ din 24.11.2026 (`S2A_MSIL1C_20261124T090221_N0513_R007_T35TPJ_20261124T110208`, 673 MB, verificarea durează câteva secunde), cu copia lui modificată, ambele în `copernicus/downloads/` (vezi `copernicus/README.md`) | `cop_verify.py` pune `constanta-terminal` (amprenta acoperă terminalul; parcul eolian e în afara ei). În exercițiu, originalul e făcut global (`replay.py copernicus --global`), ca să țină locul imaginii ambelor locuri; copia modificată rămâne la `constanta-terminal` |
| Kineis | decodorul real (HMAC, contor) | toate mesajele (`simulate.py`), marcate `simulated` | `dobrogea-wind` |
| EGNOS (extra) | `egnos/monitor.py` real: decodarea MT0, MT1, MT2–5, MT6, CRC-24Q, vizibilitatea GPS la terminal | toate mesajele EMS (`egnos/simulate.py`), marcate `simulated`: nu avem încă cont EDAS | `constanta-terminal` |
| Nave fără AIS (extra) | `maritime/gfw.py` real: gruparea pe treceri, potrivirea cu AIS, statusul | răspunsurile GFW de probă (`--sample`, nave inventate), marcate `simulated`. Exercițiul nu cere rețea și nici token | `constanta-terminal` |
| ADS-B (extra) | `adsb/monitor.py` real: `summarize()` cu pragurile NIC/NACp și ponderea corectată, Kp | răspunsurile adsb.lol și NOAA de probă (`--sample`, avioane inventate `SIMxxx`), marcate `simulated`. Aceeași citire e repetată la 5 min pe ceasul exercițiului (`replay.py adsb`), ca monitorul cu `--interval 300`. Fără rețea | `constanta-terminal` (scris de monitor) |
| CAMS | `cams/check.py` real, cu CAMS ADS (McClear și all-sky) când e cheie și rețea, altfel pvlib local, marcat în `ref_source` | preia `simulated` de la mesajele Kineis | `dobrogea-wind`, copiat din mesajul Kineis |

Ce schimbă `replay.py` în ieșirea modulelor, și nimic altceva: `time` (ora originală rămâne în `details.drill.original_time`), `site`, iar la Copernicus `lat`/`lon` (amprenta reală a produsului rămâne în `details.drill.product_footprint`).

**EGNOS.** Evenimentele au deja ora pe ceasul exercițiului (`simulate.py --start`). `replay.py window` doar le dozează pe pași, fără să le schimbe. Scenariul `lost` merge până la sfârșitul exercițiului, ca EGNOS să nu devină `unknown`, vechi (limita e 5 minute).

**Nave fără AIS.** `replay.py maritime` păstrează distanța dintre treceri și întârzierea GFW: ultima trecere e pusă cu 3 zile înaintea minutului pasului. Ora originală stă în `details.drill.original_time`. Limita de vechime a sursei e 7 zile.

**ADS-B.** `replay.py adsb` ia citirea scrisă de `adsb/monitor.py --sample` și o pune pe ceasul exercițiului, la fiecare 5 minute. Ora originală stă în `details.drill.original_time`. Bruiajul ține până la +69, ca ADS-B să nu devină `unknown`, vechi (limita e 15 minute). Proba `jammed` are Kp 2,67, fără furtună: în exercițiu nu apare „cauză posibil naturală” (o arată datele `mock`). Citirea poartă și caracterizarea (`details.characterization`: zonă de ~65 km la 129 km NE de terminal, 8/26 avioane cu poziția pierdută, „compatibil cu bruiajul”), afișată de monitor la pregătire și de dashboard în panoul ADS-B, în incidentul GNSS și ca cerc pe hartă. Durata o reface dashboard-ul din toate citirile repetate pe ceas („continuu din T0+29”), nu din citirea originală. Tipul de bruiaj (spot/sweep/barrage) nu se vede din ADS-B.

**Decizia pentru Galileo.** Alerta Galileo are `site: constanta-terminal`, nu e globală. O falsificare globală ar fi dus și parcul eolian în `alert`, contrar scenariului. Modificarea modelează ce ar vedea un receptor OSNMA din port. Nu avem un asemenea receptor, de aceea alerta e marcată `simulated`. Fluxul global rămâne `ok`, iar dashboard-ul nu lasă un `ok` global să ascundă alerta locului.

## Ce nu e testat

- Modul cu Enter și `--pause` nu au fost rulate (doar `--fast` și `--stop-after`).
- Fără rețea, `cop_verify.py` folosește metadatele din cache și dă cel mult `warning`, iar CAMS trece pe pvlib. Scriptul s-ar opri atunci cu `VERIFICARE ESUATA` la pasul 0.
- Un `--start` noaptea face CAMS să nu dea `alert` la pasul 4 (pe întuneric, un senzor întunecat e normal).

## Poveștile celor două use case-uri (`run_stories.sh`)

Pentru pitch: două scenarii **simulate**, fiecare în patru pași (normal → atac → detecție → răspuns), afișate de pagina `/story` a dashboard-ului. Nu sunt rulate pe scenă: datele se generează dinainte, în ~2 s, fără rețea.

```bash
drill/run_stories.sh            # ambele: data/events-wind/ și data/events-cargo/ (șterse și refăcute)
drill/run_stories.sh wind       # doar una
./dashboard/run.sh              # apoi http://127.0.0.1:8501/story?case=wind  și  /story?case=cargo
```

Mesajele cutiei se construiesc în formatul real v1 (`bridge/ts_payload.py`) și trec prin decodorul real (`bridge/decoder.py`, doar importat), cu o cheie HMAC generată la fiecare rulare (ca la drill). La fiecare pas, scriptul verifică verdictul cu `dashboard/verdict.py`, la ora pasului (`replay.py verdict --at`). Dacă diferă, scrie `VERIFICARE ESUATA`. Totul are `details.simulated: true`.

| Fișier | Ce face |
| --- | --- |
| `story_common.py` | ceasul, scrierea, decodorul real cu stare proprie în `.work/` |
| `story_wind.py` | „noaptea lui Mihai”: `scada`, `kineis`, `galileo` (verificarea timpului) la `dobrogea-wind` |
| `story_cargo.py` | grâul Anei, furat de la navă la navă: `kineis`, `cargo` și o trecere Sentinel-1 (`maritime`, cu `available_at`) la `cargo-1` (loc mobil) |
| `cargo_check.py` | regulile mărfii (temperatură, ușă, poziție), testate în `test_cargo_check.py` |

### Povestea 1: noaptea lui Mihai (`data/events-wind/`, T0 implicit ieri, 02:00 UTC)

| Pas | Ora | Ce se întâmplă | Verdict verificat |
| --- | --- | --- | --- |
| normal | 02:55 | SCADA raportează la fiecare minut 12/12 turbine, ~12 MW; cutia trimite semnat la 10 min ~12 MW; timpul GPS e la câteva sutimi de µs de timpul Galileo autentificat | `ok` (scada, kineis, galileo) |
| atac | 03:03 | SCADA tace de la 03:00; de la 03:03 ceasul GPS al stației e tras cu ~1 µs/min | încă `ok`: tăcerea are sub 5 min, decalajul e sub 1 µs |
| detecție | 03:15 | SCADA `unknown` (tace > 5 min), cutia `ok`, timpul la 12 µs → `alert` | `alert`; corelarea `monitoring_blind` (scada + kineis) |
| răspuns | 03:33 | ceasul stației pe rezervă (holdover) de la 03:20; decalajul ajunge la 30 µs | `alert`; exportul NIS2 merge pe `mode=wind` |

**Calibrare.** BSI 2022: ~5.800 de turbine au pierdut mentenanța de la distanță și au mers singure; deci turbinele produc în continuare, iar operatorul e doar orb. Parcul [exemplu]: 12 × 2,5 MW = 30 MW, vânt de noapte ~40 %. Timpul: avertizare peste 1 µs (precizia PTP din IEC 61850-9-3), alertă peste 10 µs; 30 µs ≈ 1 % TVE la 50 Hz (calculul nostru: 0,01 rad / (2π·50 Hz) ≈ 32 µs). Rata de ~1 µs/min e ipoteza noastră. Tragerea lentă a ceasului unui PMU e arătată de Shepard, Humphreys și Fansler (2012), dar cifra lor n-am citit-o. În formatul v1 de 23 de octeți, câmpul „potențiometru” ține locul puterii exportate (`details.stands_for`).

### Povestea 2: grâul Anei, furat pe mare (`data/events-cargo/`, T0 implicit acum două zile, 18:00 UTC)

Schimbată pe 28.11 seara, la cererea utilizatorului: furt de la navă la navă, nu marfă frigorifică stricată (pentru atacul acela n-am găsit niciun caz documentat). Cutia stă pe capacul magaziei 3 a unui vrachier cu 30.000 t de grâu [exemplu] și trimite la fiecare trecere Kineis (:08, :23, :38, :53).

**Furtul probabil** (`cargo_check.py`, `details.theft_probable`) cere toate trei semnele din contract (`contracts/README.md`): trapa deschisă pe mare, bruiaj GNSS la cutie și AIS oprit sau falsificat. Trapa deschisă pe mare cu un singur alt semn rămâne `alert` („deschisă în afara unei opriri planificate”), dar nu „furt probabil”: bruiajul e des în Marea Neagră, iar o deschidere legitimă (aerisire, fumigație) în timpul lui nu e furt.

**Cum se vede trapa noaptea [ipoteză, senzor v2].** Trapa se deschide la 23:40, pe întuneric: un senzor de lumină sub capac ar vedea deschiderea doar cu reflectoarele de punte aprinse. În poveste, câmpul `light` din formatul v1 ține locul unui **contact magnetic (reed) pe capacul trapei** (0–3 închis, 95–140 deschis, prag 40), scris și în `details.stands_for` al fiecărui mesaj. Kitul de azi nu are acest senzor; pe scenă se spune „contact pe trapă, senzor v2”.

| Pas | Ora | Ce se întâmplă | Verdict verificat |
| --- | --- | --- | --- |
| normal | 19:23 | nava pleacă spre Bosfor; trapa închisă, poziția autentificată, AIS concordant, C/N0 ~45 dB-Hz | `ok` |
| atac | 23:30 | 19:30 iese de pe rută spre est; 22:40 AIS oprit; 23:05 AIS fals (nava „merge” spre sud); 23:10 bruiaj GNSS la bord; 23:30 o navă cu macara, fără AIS, alături, la ~40 NM est de Constanța | `warning` (bruiaj; AIS suspect după contradicția de la 23:08) |
| detecție | 23:55 | AIS-ul la ~50 NM de poziția autentificată (23:08); C/N0 ~10 dB-Hz, indicator ~230/255, fără fix; trapa deschisă pe mare, raportată la 23:53 | `alert`; corelarea `probable_theft` (trapă + bruiaj + AIS, toate trei), încredere `high` |
| răspuns | 06:08 | trapa închisă la 04:40 (raportat 04:53), bruiajul se oprește la 05:00, AIS-ul adevărat revine la 05:30; Sentinel-1 de la 04:25 e publicat abia după 4 zile (`available_at`), deci nu intră încă în verdict | `warning` (trapa deschisă pe mare: sigiliul și cantitatea de verificat) |

**Calibrare.** Tiparul (AIS oprit, transbordare pe mare, nave-macara) e cel documentat în Marea Neagră în 2022–2024 (Windward, Lloyd's List, WSJ, AP; `docs/use-cases.md` §3.1), mutat în larg de Constanța [exemplu]. AIS-ul falsificat e documentat mai ales la petrol și e combinat aici la cererea utilizatorului. **Ipoteze:** C/N0 normal 42–46 dB-Hz, sub bruiaj 8–12; indicatorul de bruiaj 10–25 normal, 205–235 sub bruiaj (scara u-blox `jamInd`, 0–255); pragurile 100 și 20 dB-Hz; AIS „contrazice” peste 5 NM; „în afara rutei” peste 5 NM; trecerile Kineis la 15 min (revizita reală peste România e neconfirmată); 3.000 t în ~5 h cu macaralele; prețul de 200–230 €/t e de verificat. În formatul v1, `light` ține locul trapei, `sound` al indicatorului de bruiaj și `potentiometer` al C/N0 (`details.stands_for`). Poziția nu e semnată, doar indicatorul OSNMA.

### Ce nu e testat

- Pagina `/story` a fost verificată în browserul intern și în Chrome headless (capturile din `dashboard/docs/screenshots/story-*`), nu pe un proiector.
- Linia de coastă (pentru „pe mare”) e grosieră (~2 km) și acoperă doar 42,5–45,2° N.
