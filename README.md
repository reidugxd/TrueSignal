# TrueSignal

> **Not open source. All rights reserved.** Public as a proof of concept only: no permission to use, copy, modify or distribute (see [`LICENSE`](LICENSE)).

TrueSignal is an integrity monitor for critical sites on the Romanian Black Sea coast: a wind farm in Dobrogea, a terminal in the port of Constanța and cargo ships leaving it. It tells the operator when satellite navigation (GPS/GNSS) at the site is jammed or faked. It also keeps a signed record that does not depend on the site's own network. Each site gets one verdict (`ok`, `warning`, `alert` or `unknown`) plus a response plan and a draft NIS2 incident report. Missing data is always `unknown`, never `ok`.

Built at **CASSINI Hackathon #12, Bucharest (27–29 November 2026), Challenge #1: Cybersecurity for space-based strategic enablers.**

![Dashboard at the end of the crisis drill](dashboard/docs/screenshots/html-drill-1920x1080.png)

## The problem

Energy and port infrastructure takes position and time from GNSS: substation clocks, vessel positions, timestamps on telemetry. Near the war in Ukraine, GNSS jamming over the Black Sea is routine. Windward attributes 30% of the jamming it observed worldwide in Q3 2026 to this region. A jammed or spoofed receiver usually does not warn anyone. If the site's monitoring link also goes down, the operator sees nothing at all. In February 2022, a cyberattack on the KA-SAT satellite network cut remote access to about 5,800 wind turbines in Germany (BSI). Sources are in [`docs/research/incidents.md`](docs/research/incidents.md).

## How it works

TrueSignal is planned as one product with three parts. Only the analysis software runs today.

| Part | What it does | Status |
| --- | --- | --- |
| **GNSS sensor** | An off-the-shelf receiver with Galileo OSNMA authentication and interference monitoring | **Pilot 2027**: not built. Today the Galileo check runs on the public galmon stream, not at the site. |
| **Signed field box** | Reads sensors and sends a 23-byte message over Kinéis satellite IoT. The message carries an HMAC-SHA256 signature and a counter kept in EEPROM. The decoder rejects tampered or replayed messages. | **Real kit**: Grove Beginner Kit + Kinéis KIM1. Signing and rejection were tested on the real board over USB. The kit confirmed every transmission, but **no message reached the platform yet**: satellite reception is unconfirmed. |
| **Analysis** | Each source writes JSON events (`contracts/README.md`). `dashboard/verdict.py` combines them into a verdict per site and correlates the sources into incidents. | **Running today** on live public data (below) |

Checks in the analysis:

- **Galileo OSNMA** ([OSNMAlib](https://github.com/Algafix/OSNMA)): authenticates Galileo navigation messages from the live galmon stream.
- **Copernicus Sentinel-2 integrity**: checks a product downloaded from the Copernicus Data Space Ecosystem against the catalogue checksum and the signed Traceability record. A modified copy gives `alert`.
- **Copernicus CAMS plausibility**: compares the box's light sensor with CAMS solar radiation for the same place and time. A dark sensor in daylight means it is covered, moved or faked. This needs the field box, so it runs on simulated box data today.
- **ADS-B integrity** (adsb.lol): aircraft report how sure they are of their GNSS position (NIC/NACp). Several degraded aircraft in one area point to interference. NOAA Kp is used to flag natural causes.
- **Dark vessels** (Global Fishing Watch, Sentinel-1 SAR): finds ships seen by radar off Constanța that send no AIS. GFW data lags by about 5 days.
- **EGNOS**: the integrity-message decoder is built and tested. It runs on **simulated** data until our EDAS access is approved.

## What is real and what is simulated

- **Real:** the analysis on live public data (Galileo via galmon, Copernicus CDSE, ADS-B, GFW). The signing and replay protection on the real Kinéis board.
- **Simulated:** both demo stories (wind farm, cargo theft) and the crisis drill. Simulated events carry `"simulated": true`, and the dashboard marks them. The verdict and decoder code they run through is the real code.
- **Not yet:** the on-site GNSS sensor (2027 pilot), confirmed satellite delivery of box messages, EGNOS live data, and detecting the jamming type or locating the jammer.
- OSNMA is a non-safety-critical service. TrueSignal is a second witness, not a safety system: the operator decides and acts.

## Quick start (macOS)

Requires Homebrew. The setup script installs `uv`, Python 3.12 and a virtualenv per module, and is safe to re-run:

```bash
./scripts/setup-mac.sh            # or --check to list what is missing
```

**Demo (simulated, no network, no accounts):**

```bash
drill/run_stories.sh              # writes data/events-wind/ and data/events-cargo/ (~2 s)
./dashboard/run.sh                # http://127.0.0.1:8501 (listens on localhost only)
```

Then open <http://127.0.0.1:8501/story?case=wind> or <http://127.0.0.1:8501/story?case=cargo>. Use the arrow keys to step through.

**Crisis drill on two sites:** `./dashboard/run.sh drill` in one terminal, `drill/run_drill.sh` in another (see `drill/README.md`).

**Live data:**

```bash
./scripts/live.sh                 # galileo, adsb, maritime, copernicus + dashboard (Live mode)
./scripts/live.sh --status        # last event of each source
```

Live sources read credentials from a `.env` file at the repository root. Git ignores this file and it must never be committed. The variables are `GFW_API_TOKEN` (Global Fishing Watch), `CDSE_USERNAME`/`CDSE_PASSWORD` (Copernicus Data Space), `CDSAPI_URL`/`CDSAPI_KEY` (Atmosphere Data Store), plus for the field box `KINEIS_HMAC_KEY` (generated by `bridge/make_key.py`), `ATT_DEVICE_ID`/`ATT_TOKEN` (AllThingsTalk) and `DEVICE_LAT`/`DEVICE_LON`. Without them, a source reports `unknown`.

## Repository layout

Most module documentation is in Romanian. Some docs have English versions (`*.en.md`).

| Folder | What |
| --- | --- |
| `galileo/` | Galileo OSNMA authentication with OSNMAlib on the galmon stream |
| `copernicus/` | Integrity of a Sentinel-2 product from CDSE: checksum and signed Traceability record |
| `cams/` | Plausibility: field light sensor against Copernicus CAMS solar radiation |
| `adsb/` | GNSS integrity reported by aircraft (adsb.lol, NIC/NACp), with NOAA Kp |
| `maritime/` | Dark vessels off Constanța: Sentinel-1 SAR detections without AIS, via Global Fishing Watch |
| `egnos/` | EGNOS integrity messages (decoder ready; simulated data until EDAS access) |
| `firmware/` | Arduino sketch for Grove Beginner Kit + Kinéis KIM1: 23-byte signed message |
| `bridge/` | Decoder for the box's messages: HMAC and counter check, AllThingsTalk source, USB demo |
| `contracts/` | The event format shared by all modules, with sample lines per source |
| `dashboard/` | Local web dashboard: site verdicts, map, timeline, 3D satellite globe, Watch page, `/story` |
| `drill/` | Crisis drill on two sites and the two simulated use-case stories |
| `report/` | Draft NIS2/CER incident report from the verdict sheet |
| `security/` | gitleaks + semgrep scans, findings |
| `scripts/` | macOS setup and the live runner |
| `docs/` | Pitch, threat model, response plan, scenarios, licensing, research |

## EU space programme components used

- **Galileo**: Open Service navigation messages and **OSNMA** authentication.
- **Copernicus**: Sentinel-2 products and Traceability via the Copernicus Data Space Ecosystem. Sentinel-1 SAR vessel detections via Global Fishing Watch. **CAMS** solar radiation from the Atmosphere Data Store.
- **EGNOS**: integrity messages via EDAS (simulated until access is approved).
- **Kinéis** satellite IoT for the field box (a European constellation; not an EU programme component).

## Data, licences and attribution

Details and sources are in [`docs/licensing.md`](docs/licensing.md) (not legal advice).

- Contains modified **Copernicus Sentinel data** [2026].
- Generated using **Copernicus Atmosphere Monitoring Service** information [2026]. Neither the European Commission nor ECMWF is responsible for any use of this information.
- **Galileo** OS and OSNMA: free, non-safety-critical use, no service guarantee. EGNOS/EDAS: non-safety-critical.
- **Powered by Global Fishing Watch**: API data under CC BY-NC 4.0, **non-commercial use only**.
- **ADS-B data: adsb.lol, ODbL 1.0.** Kp index: NOAA SWPC.
- Galileo stream: [galmon](https://galmon.eu/). No data licence is stated.
- Satellite orbits (TLE): CelesTrak. Map tiles: Esri.
- Vendored in `dashboard/web/vendor/`: globe.gl and three.js (MIT; the bundle includes h3-js, Apache-2.0), satellite.js (MIT). Earth texture: **NASA** Blue Marble Next Generation (public domain, credit NASA). See `dashboard/web/vendor/README.md`.
- Not included and fetched by setup scripts: OSNMAlib (EUPL-1.2) and the organisers' Kinéis Arduino library.

**This is not open-source software.** TrueSignal's own code is **all rights reserved**: you may read it, but you may not use, copy, modify or distribute it without written permission. It is published only as a proof of concept; see [`LICENSE`](LICENSE). Third-party components keep their own licences.

## Team

- **Ștefan Radu**: signed message protocol, Kinéis box firmware, 3D satellite globe, ADS-B.
- **Luca Maria**: Galileo and Copernicus checks, dashboard, research.
