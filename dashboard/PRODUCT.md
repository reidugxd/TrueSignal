# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Demo audience**: watches the dashboard on a 1920×1080 projector during a live crisis drill, reading from a distance.
- **Duty dispatcher** at a critical-infrastructure operator (the story the product tells): watches the dashboard on a laptop through a shift, starts the response plan when a site degrades.

Both are served equally (confirmed 28 Nov): big, legible verdicts first; dense operator detail one step below.

## Product Purpose

TrueSignal is an integrity monitor for two Black Sea critical sites, the Constanța port terminal (`constanta-terminal`) and a Dobrogea wind farm (`dobrogea-wind`). It cross-checks six independent space-based sources (Galileo OSNMA, Copernicus product integrity, CAMS light plausibility, Kineis HMAC-signed field telemetry, EGNOS integrity, vessels without AIS from Sentinel-1 via Global Fishing Watch) and gives each site a verdict with the evidence and the response steps. The first screen must answer: **is each site safe?** (confirmed 28 Nov).

## Positioning

Layered verification: each source alone can look normal (Novorossiysk 2017), so the value is in sources that degrade together. Correlations ("Probable GNSS interference", "Possible field compromise") raise per-source alerts to one incident. TrueSignal gives the verdict and the evidence; a human decides.

## Operating Context

- Live demo on one Mac, served only on 127.0.0.1 (hackathon Wi-Fi). Modes: live (`data/events/`), drill (`data/events-drill/`, played attack on the drill clock), mock (`dashboard/mock/`).
- The crisis drill (`drill/run_drill.sh`) walks Constanța to `alert` (Galileo, Copernicus, EGNOS, vessels), a high-confidence GNSS-interference correlation, then Dobrogea to `alert` (Kineis, CAMS).
- Response plans come from `docs/response-plan.md` (RO) and `docs/response-plan.en.md` (EN).

## Capabilities and Constraints

- Status vocabulary: `ok`, `warning`, `alert`, `unknown`. Missing or stale data is `unknown`, never shown as ok/green. Site verdict = worst source.
- Simulated data (`details.simulated`) must always be visibly marked.
- EN/RO switch; event reasons use `details.reason_en` in English, else `reason`.
- Logic (verdict, correlation, plans, i18n) lives in Python (`verdict.py`, `events.py`, `plan.py`, `i18n.py`) with tests; the page only renders it.
- No CDN scripts at runtime; vendored libraries only. Map basemap (CARTO) may load online.
- Event text comes from local files anyone can write: always rendered as plain text.

## Brand Commitments

- Name: TrueSignal. Tagline in UI: "Integrity monitor".
- Dark operations console, professional, no emoji (user requirement).
- GFW attribution "Powered by Global Fishing Watch" wherever vessel data appears. Basemap © CARTO, © OpenStreetMap contributors.

## Evidence on Hand

Real event streams from the modules and the drill; sample data in `dashboard/mock/`. Several sources are simulated (Kineis messages, EGNOS, vessels in the drill) and must be labelled as such. No customers, operators or validation claims exist: the response plan is a pilot proposal.

## Product Principles

1. Unknown is never green.
2. Show the evidence behind every verdict, down to file and line.
3. Correlation explains the verdict; it never changes it.
4. Honest about limits: simulated is labelled, delayed data says so.
5. The human decides; the tool shows the verdict and the steps.
