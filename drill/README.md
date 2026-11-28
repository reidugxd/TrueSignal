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
| 4b | +21 .. +30 min | Constanța | corelarea: Galileo (de la +21), EGNOS (de la +28), ADS-B (de la +29) și navele fără AIS (trecerea publicată la +30) s-au degradat în aceeași fereastră de 30 de minute | corelare `gnss_interference` la Constanța, încredere `high`, cu toate cele 4 surse (`replay.py correlate --expect constanta-terminal=gnss_interference:high:galileo+egnos+maritime+adsb`); verdictul nu se schimbă |
| 5 | +30 .. +40 min | Dobrogea | mesajul Kineis 4 (modificat) și 5 (vechi, retrimis) | Dobrogea `alert` (Kineis); CAMS devine `unknown`, vechi: mesajele respinse nu primesc verificare CAMS. Constanța: ADS-B rămâne `alert` |
| 6 | +50 .. +70 min | Dobrogea | mesajul 6 (bun), apoi `simulate.py day --covered`: mesaje autentice cu senzorul acoperit. `cams/check.py` | Dobrogea `alert` (CAMS: senzor întunecat ziua), Kineis `ok`; Constanța `alert` |
| 7 | | ambele | pașii din `docs/response-plan.md` pentru fiecare sursă în alertă | neschimbat |

După fiecare pas, scriptul calculează verdictul cu același cod ca dashboard-ul (`dashboard/verdict.py`). Dacă nu e cel așteptat, scrie `VERIFICARE ESUATA` și se oprește. La pasul 4b verifică la fel corelarea între surse (`correlate` din `dashboard/verdict.py`); `--stop-after 4` include pasul 4b. La sfârșitul exercițiului apare și o corelare `field_compromise` la Dobrogea (Kineis respins și CAMS neplauzibil în aceeași fereastră), care nu e verificată de script.

## Ce e real și ce e simulat

| Sursă | Real | Simulat | `site` |
| --- | --- | --- | --- |
| Galileo, global | OSNMAlib pe înregistrarea reală Septentrio (12 dec. 2025), verificare reală | doar ora: subcadrele (30 s) sunt puse pe ceasul exercițiului | global: joacă rolul fluxului galmon, intră la ambele locuri |
| Galileo, terminal | aceeași verificare reală | efemeridele lui E19 modificate (`--tamper-svid 19`), marcat `simulated` | `constanta-terminal` |
| Copernicus | `cop_verify.py verify` real, pe un produs Sentinel-2 real, cu catalogul și urma semnată CDSE | copia modificată (atac jucat, marcat `simulated`). Produsul e tile-ul T16DDJ (3,4 MB), nu portul Constanța: ține locul imaginii portului. Constanța e pe tile-urile T35TPJ și T35TPK, de 610–790 MB în L1C (vezi `copernicus/README.md`, Limite) | original global; copia la `constanta-terminal` |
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
