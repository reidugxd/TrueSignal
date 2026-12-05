<div align="center">

<img src="dashboard/web/logo.svg" alt="TrueSignal" width="96">

# TrueSignal

**GPS and timing integrity for energy and maritime cargo.**<br>
We alert you when satellite navigation is jammed or faked, and keep a signed record over a separate satellite path.

![Status: working prototype](https://img.shields.io/badge/status-working%20prototype-4C9C70)
![Galileo OSNMA](https://img.shields.io/badge/Galileo-OSNMA-1F2022)
![Copernicus](https://img.shields.io/badge/Copernicus-Sentinel%201%2F2%20%C2%B7%20CAMS-1F2022)
![Kinéis satellite IoT](https://img.shields.io/badge/K%C3%AEn%C3%A9is-satellite%20IoT-1F2022)
![Python 3.12](https://img.shields.io/badge/python-3.12-1F2022)
![License: all rights reserved](https://img.shields.io/badge/license-all%20rights%20reserved-B3261E)

Built at **CASSINI Hackathon #12**, Bucharest, 27–29 November 2026 · **Challenge #1: Cybersecurity for space-based strategic enablers**

[Demo video](#demo-video) · [Screenshots](#screenshots) · [How it works](#how-it-works) · [What is real](#what-is-real-and-what-is-simulated) · [Quick start](#quick-start-macos) · [Pitch deck](docs/TrueSignal-pitch.pdf)

<br>

<img src="docs/media/dashboard-hero.png" alt="TrueSignal dashboard during the crisis drill: map, timeline of every source and the 3D satellite globe" width="900">

</div>

> **Not open source. All rights reserved.** This repository is public as a proof of concept only. You may read it, but you may not use, copy, modify or distribute it without written permission. See [`LICENSE`](LICENSE).

## Overview

TrueSignal is an integrity monitor for critical sites on the Romanian Black Sea coast: a wind farm in Dobrogea, a terminal in the port of Constanța and the cargo ships leaving it. It tells the operator when GPS/GNSS at the site is jammed or spoofed, and it keeps tamper-evident evidence that does not depend on the site's own network.

Each site gets **one verdict** (`ok`, `warning`, `alert` or `unknown`), a response plan and a draft NIS2 incident report. Missing data is always `unknown`, never `ok`.

| | |
| --- | --- |
| **For** | Wind farm and substation operators, port and cargo stakeholders, insurers |
| **Detects** | GNSS time and position faked at a site; a site that goes silent while still running; a cargo hatch opened at sea during jamming |
| **Proves** | Signed, numbered messages over Kinéis satellite IoT (~400 MHz), on a path separate from the site network |
| **Delivers** | One verdict per site, a response plan, a draft NIS2 report (24 h, 72 h, final) |

## The problem

Energy and port infrastructure takes position and time from GNSS: substation clocks, vessel positions, timestamps on telemetry. Near the war in Ukraine, GNSS jamming over the Black Sea is routine. Windward attributes 30% of the jamming it observed worldwide in Q3 2026 to this region. A jammed or spoofed receiver usually does not warn anyone. If the site's monitoring link also goes down, the operator sees nothing at all. In February 2022, a cyberattack on the KA-SAT satellite network cut remote access to about 5,800 wind turbines in Germany (BSI). Sources are in [`docs/research/incidents.md`](docs/research/incidents.md).

## Demo video

<div align="center">

[![Watch the 83-second demo](docs/media/demo-poster.png)](docs/media/demo.mp4)

Two simulated stories, the crisis drill and the live 3D satellite view, in 83 seconds. [Open the video](docs/media/demo.mp4) · [direct file](https://github.com/reidugxd/TrueSignal/raw/main/docs/media/demo.mp4) (33 MB)

</div>

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/media/story-wind.png" alt="Wind farm story, step 3: detection"><br><sub><b>Wind farm, 3 a.m.</b> The monitoring link is down, the turbines keep running and GPS time is 12 µs off Galileo's authenticated time.</sub></td>
    <td width="50%"><img src="docs/media/story-cargo.png" alt="Grain at sea story, step 3: detection"><br><sub><b>Grain at sea.</b> Open hatch, jamming and a false AIS track add up to probable theft, with a signed alert over Kinéis.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/media/field-test-replay.png" alt="Replay of the real outdoor field test on 28 November"><br><sub><b>Real field test, replayed.</b> Kinéis passes over Bucharest and the box's transmissions on 28 November, on real orbits.</sub></td>
    <td width="50%"><img src="docs/media/satellites-live.png" alt="Live 3D view of Kinéis and Sentinel-1 satellites"><br><sub><b>Satellites overhead.</b> Kinéis and Sentinel-1 in real time, with the next passes over each site.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/media/watch-field-box.png" alt="Watch page for the field box: signature, counter and plausibility checks"><br><sub><b>Field box page.</b> Valid and rejected messages, the counter and a plausibility check against Copernicus CAMS.</sub></td>
    <td width="50%"><img src="docs/media/dashboard-drill.png" alt="Verdict per site at the end of the crisis drill"><br><sub><b>One verdict per site.</b> Correlated incidents, the evidence behind each alert and the NIS2 report drafts.</sub></td>
  </tr>
</table>

## How it works

TrueSignal is one product with three parts. The analysis software runs today; the field box runs on a real kit; the GNSS sensor is the 2027 pilot.

```mermaid
flowchart LR
  subgraph SITE["Critical site (wind farm, terminal, cargo hold)"]
    GNSS["GNSS sensor<br/>Galileo OSNMA + interference<br/><i>2027 pilot</i>"]
    BOX["Signed field box<br/>Arduino + Kinéis KIM1"]
  end
  BOX -- "23-byte message<br/>HMAC-SHA256 + counter" --> SAT(["Kinéis satellites<br/>~400 MHz"])
  SAT --> PLAT["IoT platform<br/>AllThingsTalk / Verhaert"]
  PLAT --> DEC["Decoder<br/>checks HMAC and counter"]
  subgraph ANALYSIS["Analysis (runs today)"]
    DEC --> V{{"Verdict engine<br/>one verdict per site"}}
    G["Galileo OSNMA<br/>galmon stream"] --> V
    C["Copernicus<br/>Sentinel-1/2 · CAMS"] --> V
    A["ADS-B + NOAA Kp"] --> V
    E["EGNOS<br/>simulated"] --> V
  end
  V --> OUT["Dashboard · response plan<br/>NIS2 report draft"]
```

| Part | What it does | Status |
| --- | --- | --- |
| **GNSS sensor** | An off-the-shelf receiver with Galileo OSNMA authentication and interference monitoring | **Pilot 2027**: not built. Today the Galileo check runs on the public galmon stream, not at the site. |
| **Signed field box** | Reads sensors and sends a 23-byte message over Kinéis satellite IoT. The message carries an HMAC-SHA256 signature and a counter kept in EEPROM. The decoder rejects tampered or replayed messages. | **Real kit**: Grove Beginner Kit + Kinéis KIM1. Signing and rejection were tested on the real board over USB. The kit confirmed every transmission, but **no message reached the platform yet**: satellite reception is unconfirmed. |
| **Analysis** | Each source writes JSON events ([`contracts/README.md`](contracts/README.md)). `dashboard/verdict.py` combines them into a verdict per site and correlates the sources into incidents. | **Running today** on live public data |

### Checks in the analysis

- **Galileo OSNMA** ([OSNMAlib](https://github.com/Algafix/OSNMA)): authenticates Galileo navigation messages from the live galmon stream.
- **Copernicus Sentinel-2 integrity**: checks a product downloaded from the Copernicus Data Space Ecosystem against the catalogue checksum and the signed Traceability record. A modified copy gives `alert`.
- **Copernicus CAMS plausibility**: compares the box's light sensor with CAMS solar radiation for the same place and time. A dark sensor in daylight means it is covered, moved or faked. This needs the field box, so it runs on simulated box data today.
- **ADS-B integrity** (adsb.lol): aircraft report how sure they are of their GNSS position (NIC/NACp). Several degraded aircraft in one area point to interference. NOAA Kp is used to flag natural causes.
- **Dark vessels** (Global Fishing Watch, Sentinel-1 SAR): finds ships seen by radar off Constanța that send no AIS. GFW data lags by about 5 days.
- **EGNOS**: the integrity-message decoder is built and tested. It runs on **simulated** data until our EDAS access is approved.

### The signed message

The box sends exactly **23 bytes** over Kinéis. The decoder checks the format, the version, the HMAC and the counter, and rejects anything modified or replayed.

| Bytes | Field |
| --- | --- |
| 0–1 | Temperature (×100, int16) |
| 2–3 | Humidity (%, int16) |
| 4–5 | Pressure (hPa, int16) |
| 6, 7, 8 | Light, sound, potentiometer |
| 9–12 | Message counter (uint32, kept in EEPROM) |
| 13–20 | HMAC-SHA256 tag, truncated to 8 bytes, over bytes 0–12 and 21–22 |
| 21 | Galileo OSNMA state (unknown, ok, failed) |
| 22 | Format version |

The C implementation on the board and the Python decoder are tested to produce byte-identical tags (`bridge/test_bridge.py`, which also checks the RFC 4231 vectors). Details: [`firmware/README.md`](firmware/README.md).

## What is real and what is simulated

- **Real:** the analysis on live public data (Galileo via galmon, Copernicus CDSE, ADS-B, GFW). The signing and replay protection on the real Kinéis board, verified over USB with a simulated attacker.
- **Real, but not confirmed end to end:** on 28 November the kit transmitted over 90 messages outdoors and the module acknowledged each one. The Kinéis platform shows no transmission from the module, so none of them reached the network. The module's acknowledgement (`+TX=0`) only means it sent the message.
- **Simulated:** both demo stories (wind farm, cargo theft) and the crisis drill. Simulated events carry `"simulated": true`, and the dashboard marks them. The verdict and decoder code they run through is the real code.
- **Not yet:** the on-site GNSS sensor (2027 pilot), confirmed satellite delivery of box messages, EGNOS live data, signing the position itself (the box signs whether the position was authenticated), and locating the jammer.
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

Two students from Bucharest, committed to continuing the project after the hackathon.

| | Focus |
| --- | --- |
| **Ștefan Radu** ([@reidugxd](https://github.com/reidugxd)) | Hardware and satellite link: the signed-message protocol, the Kinéis box firmware and its outdoor test, the decoder that reads the IoT platform, the data contract between modules |
| **Maria Luca** ([@lux664](https://github.com/lux664)) | EU data and dashboard: the Galileo and Copernicus checks, ADS-B jamming analysis, the dashboard with the 3D satellite globe, the NIS2 report, research |

The pitch deck is in [`docs/TrueSignal-pitch.pdf`](docs/TrueSignal-pitch.pdf).

## Next steps

1. **2027, Dobrogea wind pilot:** field validation with a commercial Galileo OSNMA receiver at a wind farm.
2. **Confirm satellite delivery** of the box's messages, using the official Kinéis pass predictions.
3. **Signed position** in message format v2, with a GNSS receiver on the box.
4. **2028, high-value cargo**, per voyage; later road freight, energy and other infrastructure.

We are looking for a pilot site and introductions to wind operators, grain traders and insurers.
