# TrueSignal: Business Design Playbook, applied

Saturday, 28 November 2026. The Verhaert "Business Design Playbook" for CASSINI hackathons (6 steps), applied to TrueSignal.
Condensed English version of [`business-design.md`](business-design.md), which has the full tables and sources.

**How to read the numbers.** A number with a link comes from that source (most are in [`strategy.md`](strategy.md) and
[`research/market.md`](research/market.md)). **[assumption]** is our estimate, with its reasoning. **[working parameter]** is an internal
value used only to make the model run; the team replaces it. **[team score]** is our own rating, before any customer interview.

## 0. Summary

| Playbook step | Result |
| --- | --- |
| 1. Team | 2 people instead of the recommended 3–5. CEO, CTO, CMO and CDO are covered by combining roles; CBO is the real gap. |
| 2. Customer | First segment: terminal operators in the Port of Constanța. Second: coastal and offshore energy in Dobrogea. Defence follows a civil case study. Telecom/timing stays out of the first 3 years. |
| 3. Problem | The highest-scoring problems are linked: "I don't know whether my site is being jammed right now" and "I must prove to NIS2 auditors what I checked and when". **Focus, on a mentor's advice: one attack vector, GNSS jamming.** Spoofing and signal replay come after. |
| 4. Product | GNSS jamming detected per site from independent witnesses without hardware on site (aircraft ADS-B, ships, OSNMA, EGNOS), confirmed by correlation, with a response plan and a NIS2 draft. The same engine already checks Copernicus, Kineis telemetry and CAMS. |
| 5. Business | Subscription per monitored site plus a field box. 36/70 on the 7 questions. The 3-year forecast reaches 14 sites and about €120,000 a year in 2029; break-even is about 20 paid sites [assumption]. |
| 6. Pitch | The playbook's 10 slides, jamming first, live demo in slide 4, "same engine, other signals" in slide 5: [`pitch-proposal.md`](pitch-proposal.md). |
| Gaps | Small team. No customer interviews yet. The price is a calculation value, not a validated price. |

## Step 1: Team

| Playbook role | Who | Coverage |
| --- | --- | --- |
| CEO (leadership, business development) | `reidu` | partial |
| CTO (EO technology: Galileo, Copernicus, CAMS, EGNOS, correlation, security) | `coleg` | yes |
| Hardware CTO (firmware, Kineis satellite IoT, field box) | `reidu` | yes |
| CMO (marketing, pricing, sales) | `reidu`, combined | weak |
| CDO (UI/UX) | `coleg`, combined | yes, for the demo |
| CBO (business model, value engineering) | nobody | **gap** |

Mentors (chief, product, design, marketing, IP lawyer, investor, EO expert): to be filled in today. We ask mentors for technical feedback
only, never for a partnership.

**Team goals:** (1) complete TAIKAI submission on 29 Nov, 15:00, with a working end-to-end demo; (2) at least 5 validation conversations
today; (3) 10 operator interviews in December with at least 2 pilot candidates; (4) apply to the CASSINI Business Accelerator spring
series in January 2027; (5) one terminal pilot and one wind-farm pilot in H1 2027, with an on-site OSNMA receiver; (6) a third
member with a business profile in 2027; (7) the dream: the European trust layer for the space data that coastal critical infrastructure
depends on.

## Step 2: Customer

### Personas (hypothetical, not real people, not interviewed)

| | A: Head of Security / OT, Constanța terminal operator (buyer) | B: Operations manager, Dobrogea wind farm or offshore site | C: Maritime operations officer, Border Police or defence (second client, dual use) |
| --- | --- | --- | --- |
| Context | large transport company, so an essential NIS2 entity ([GEO 155/2024](https://legislatie.just.ro/Public/DetaliiDocument/293121), art. 5); large operators earn RON 200–560 m a year ([USM](https://en.usm.media/cargo-turnover-at-the-port-of-constanta-fell-by-28-amid-a-decrease-in-ukrainian-transit/)) | remote sites, sometimes without GSM; reference: a Fântânele-Cogealac-type farm, 600 MW, 240 turbines | the state already buys authenticated position: OSNMA required in new patrol vessels ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/eu-patrol-vessels-adopt-galileo-osnma-secure-positioning)) |
| Goals | pass the NIS2 audit; report on time (24 h, 72 h, one month); no operational stoppage | site availability; remote monitoring that does not fail | trusted maritime picture; continuity under jamming |
| Needs | a log of what was checked, when, with what result (art. 11(4)); clear alert with steps; few false alarms | know whether field data is authentic and plausible; telemetry over a second path | cross-checked position, as IMCA recommends; data that stays on their network |
| Frustrations | IT/OT tools assume GNSS is correct; receivers say "safe" (Novorossiysk 2017) | Viasat KA-SAT 2022: 5,800 turbines lost remote monitoring; Poland, Dec 2025: 30+ wind and solar farms attacked | interference "almost weekly" (Romanian Chief of Defence, 2025) |
| Influencers | DNSC, auditor, operations director, group security, insurer [assumption] | TSO (Transelectrica), owner group, O&M contractor [assumption] | ministry, procurement, Frontex, EUSPA |
| Would ask for [assumption] | SIEM export; Romanian NIS2 draft; one dispatcher screen | SCADA integration; phone alerts; no-works installation | on-premise, no cloud; open-format export (CAP 1.2); later PRS |

### Segment selection (1–5, [team score])

| Criterion | S1 Port terminals | S2 Coastal and offshore energy | S3 Defence / dual use | S4 Telecom / timing |
| --- | --- | --- | --- | --- |
| Market value (size, growth, margins) | 3: 20–45 sites in Romania [assumption] | 4: 45–95 sites [assumption]; new renewables, Neptun Deep 2027 | 3: few sites, budget, certification costs | 2: not researched; price pressure |
| Market access (competitors, channels, regulation) | 4: one port, named operators, NIS2 Annex I 2(c) | 3: NIS2 Annex I 1(a); OT incumbents | 2: long procurement; Techcelerator then DIANA | 2: Safran, VIAVI, Septentrio timing servers |
| Our expertise (money, network, capability) | 3: cheap pilot (€1,195 receiver), demo site | 3: demo site, Kineis box | 2: no sales contacts; we do not replace PRS | 1: needs receiver timing checks we have not built |
| **Total /15** | **10** | **10** | **7** | **5** |

**Decision:** start with S1 (already decided, named operators, single port), S2 right after on the same platform, S3 after a civil case
study, S4 out of scope for 3 years.

## Step 3: Problem

| # | Customer problem | I | T | U | L | Total |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Prove to NIS2/CER what was checked and report within 24 h / 72 h | 4 | 5 | 3 | 5 | **17** |
| 2 | Is my site being jammed right now, how badly, and what do I do? | 5 | 3 | 4 | 4 | **16** |
| 3 | Several sources degrade together; nobody joins them | 4 | 2 | 5 | 3 | **14** |
| 4 | Remote-site telemetry goes silent or is forged | 4 | 4 | 3 | 3 | **14** |
| 5 | Field sensor covered or moved while the message is authentic | 3 | 3 | 4 | 2 | **12** |
| 6 | Dark vessels near the port | 3 | 3 | 2 | 3 | **11** |
| 7 | Satellite image altered in transit | 2 | 2 | 4 | 2 | **10** |

I = Important, T = Tangible, U = Unsatisfied, L = Lucrative; 1–5 [team score]. Problems 1 and 2 are one story told by two people: the
dispatcher wants to know what to trust, the CISO must prove it. The pitch opens with 2 and closes with 1. No documented case of a
tampered Copernicus product was found, so 7 is a feature, not a selling point.

**Focus (28 Nov, on a mentor's advice): one attack vector, GNSS jamming.** It is the most frequent and best documented on the Black
Sea (124,235 ships jammed in Q3 2026, Windward), and its witnesses (aircraft, ships) already exist without our hardware. Spoofing and
meaconing come next on the same engine. Problems 4, 5 and 7 stay in the product, in the background: two of them are Challenge #1
scenarios (Copernicus monitoring, contingency drill), and relevance to the challenge breaks ties.

Online evidence: Windward (30% of observed jamming in the Black Sea, Q3 2026); EASA lists FIR Bucharest among the top 6 regions
(25 Nov 2026); IMCA IN 1730; the Border Police OSNMA procurement. Keyword and patent searches: **not done yet**.

## Step 4: Product

### GNSS jamming: what we see, what we don't, what comes next

| Question | Honest answer |
| --- | --- |
| What we see | jamming **effects** on receivers, from independent witnesses: aircraft (ADS-B NIC/NACp, real, live, radius up to 250 NM), ships (Sentinel-1 radar detections without AIS, via GFW, 3–5 days late), Galileo OSNMA (pilot: on-site receiver; today: a real recording), EGNOS (whether the system itself is healthy, so a cause is local; simulated until EDAS). Plus Kp (NOAA) for a natural cause. |
| How we confirm | at least 2 independent witnesses degraded at the same site within 30 min → incident "probable GNSS interference"; 3 or more → high confidence. In the drill, all 4 degrade at the terminal. |
| Bands | **L1/E1 only**: aircraft mostly use GPS L1, OSNMA is on Galileo E1, EGNOS on L1. Not L2, L5 or E5. |
| Type (spot, sweep, barrage, pulsed) | **not seen**: we don't listen to the spectrum. |
| Source location | **not found**. |
| Jamming vs spoofing | a hint from ADS-B: jamming drops both integrity values; spoofing shows good integrity on a wrong position. Characterisation (area, duration, intensity, hint) is being added to `adsb/` by another session; claim it only if it runs. |
| Roadmap | (1) **a ground sensor** per site (receiver with interference monitoring, or SDR) → jamming type and bands; (2) **2–3 sensors** → source location; (3) **spoofing and replay**: on-site OSNMA plus timing checks. |
| Limits | ADS-B does not see at ground level; coverage over the sea east of Constanța is thin; few aircraft at night. Minutes, not real time. |

### Value proposition

| Rank | Job to be done | Promise | Features | Status (28 Nov) |
| --- | --- | --- | --- | --- |
| 1 | "Is my site being jammed right now, and can I trust its data?" | one per-site verdict and a jamming incident with confidence, within minutes; missing data is never `ok` | the witnesses above, worst-state verdict, staleness limits, correlation | done; ADS-B real; on-site OSNMA only in the pilot |
| 2 | "When something is wrong, what do I do?" | a response plan next to each alert | `docs/response-plan.en.md` on each alert | done |
| 3 | "I must prove it to the auditor and report on time." | verdict sheet and NIS2 report draft | `/api/sheet`, `report/nis2.py` | done, as a draft |
| 4 | "I don't want to depend on one signal." | an attacker must fool Galileo, Copernicus and the sensor at once | OSNMA, Copernicus provenance, signed Kineis, CAMS; extra EGNOS, dark vessels, ADS-B | partial: no receiver in port; EGNOS simulated |
| 5 | "My site has no GSM." | signed, replay-protected satellite message | 23-byte Kineis payload, HMAC-SHA256, EEPROM counter | code and simulator; not tested over satellite |
| 6 | "No false alarms." | explainable rules; a human decides | reason, evidence and "what we don't know" per source | done |

### USPs against real competitors

| | TrueSignal | OSNMA receivers (Septentrio, u-blox) | Interference monitors (GPSPatron, GMV, R&S; timing: Safran, VIAVI) | AIS/GNSS analytics (Windward, Spire, HawkEye 360) | OT monitoring (Nozomi, Claroty, Dragos) |
| --- | --- | --- | --- | --- | --- |
| Per-site verdict from several sources | **yes** | no | no | no (regional) | no |
| Copernicus provenance, signed field telemetry, CAMS plausibility | **yes** | no | no | no | no |
| Response plan + NIS2 draft | **yes** | no | reports | no | for IT/OT |
| Public price | not yet | kit €1,195 | on request | not public | Nozomi: $218,880/yr for 5,000 assets |

On jamming specifically: anti-jam receivers and antennas protect one device and tell nobody; interference sensors (GPSPatron, GMV,
Rohde & Schwarz) see the emitter but need hardware at each site; AIS analytics and public maps (Windward, Spire, GPSJam, EASA) show
regional jamming. We give a per-site jamming verdict from day one without hardware, and plug their devices in as witnesses in the pilot.

"No" means we did not find the feature in public material. USPs we defend: (1) the per-site verdict from independent sources (for
jamming: aircraft, ships, OSNMA, EGNOS), as IMCA recommends, with receivers and sensors as our sources; (2) NIS2 evidence made from the same data; (3) "unknown" is never green (on 24 Nov 2026
OSNMA had a planned outage: a system treating missing proof as fine would have shown green).

### MVP for a pilot

Critical: per-site verdict, response plan, verdict sheet and NIS2 draft, correlation, **ADS-B integrity** (real, live, in the
terminal's verdict and in the correlation; it cannot see at ground level). Technical must-haves still missing: **a ground sensor at
the site** (receiver with interference monitoring or SDR: jamming type and bands; on-site OSNMA), **accounts, roles and customer
hosting** (the server now listens only on 127.0.0.1); the Kineis box for the energy pilot (not yet tested over satellite). Later:
localisation with 2–3 sensors; timing checks against replay/meaconing (OSNMA alone does not catch it).
Secondary: CAMS, Copernicus provenance, EGNOS (simulated until EDAS access), dark vessels (GFW data is **CC BY-NC 4.0, non-commercial**: a paying customer needs a
GFW agreement), SIEM/CAP export, Kineis Doppler position.

## Step 5: Business

**Revenue model:** monthly subscription per monitored site (verdict, alerts, plan, evidence report); field box sold or rented at cost;
crisis-drill services (CER, art. 13, requires exercises); a new customer is a new site profile, not a new product. No public price exists
for per-site GNSS monitoring, so we use the strategy's calculation values of €500, €1,000 and €2,000 per site per month; the
forecast uses €1,000.

### The 7 questions (0–10, [team score])

| Question | Score | Why |
| --- | --- | --- |
| Switching costs | 5 | installed box, tailored plan, audit history; but no contract yet |
| Recurring revenue | 8 | monthly per-site subscription; box and drills are one-off |
| Earning before spending | 3 | free or funded pilots; box bought before first invoice |
| Cost structure | 5 | free EU data, no receiver R&D; no competitor cost data to claim 30% lower |
| Others doing the work | 7 | EU funds Galileo, Copernicus, CAMS; receiver makers; public networks. Limit: GFW non-commercial licence |
| Scalability | 6 | same software, new site profile; each site still needs a box and installation |
| Protection | 2 | public components; protection only from integration, data history, local relationships |
| **Total** | **36/70** | recurring and cheap to run, fragile early on |

### Go-to-market

Dec 2026: 10 interviews, APM operator list, Techcelerator "Defender" access if we win locally. Jan 2027: CASSINI Business Accelerator
application (€75,000 voucher, requires traction). H1 2027: one terminal and one wind-farm pilot, 3–6 months. H2 2027: case study,
first paying customer. 2028: more Constanța operators, Danube ports, Dobrogea energy, first steps in Bulgaria. 2028–2029: next NATO
DIANA call ("Operational Resilience in Contested Environments"; the 2027 call closed on 3 July 2026). Channels: direct to CISO and
operations; NIS2 auditors and integrators [assumption]; receiver makers as partners [assumption]; public programmes.
**Traction today: zero customers, zero interviews.**

### 3-year forecast [assumption]

Assumptions: €1,000/site/month (strategy calculation value); meeting → pilot 20%; pilot → paid 50%; 1.5 sites per customer; box sold at
cost (no margin counted); no churn; drills not counted; €4,000/month full cost per person **[working parameter, no source]**;
hosting, data, travel and legal €10k/€20k/€30k **[working parameter]**; about €1,200 hardware per pilot (the €1,195 receiver).

| | 2027 | 2028 | 2029 |
| --- | --- | --- | --- |
| Meetings → pilots → new customers | 10 → 2 → 1 | 30 → 6 → 3 | 50 → 10 → 5 |
| Customers / sites at year end | 1 / 1 | 4 / 6 | 9 / 14 |
| Share of the 66–141 Romanian sites | 1–2% | 4–9% | 10–21% |
| Subscription revenue (€) | 6,000 | 42,000 | 120,000 |
| Revenue at €500 / €2,000 per month | 3,000 / 12,000 | 21,000 / 84,000 | 60,000 / 240,000 |
| People | 2 | 3 | 4 |
| Total costs (€) | 108,400 | 171,200 | 234,000 |
| Result (€) | −102,400 | −129,200 | −114,000 |
| Possible funding, **not won** | CASSINI Accelerator €75,000; local prize €2,000 | next DIANA call, €100,000 | EUSPA / Horizon calls, in consortium |

**Break-even:** at 2029 costs (about €19,500/month), about 20 paid sites at €1,000, or about 10 at €2,000: 14–30% of the estimated
Romanian sites; Bulgaria not counted. At €500 it rises to about 40 sites, so **price is the first number to validate**, then the
meeting → pilot conversion. This forecast is more cautious than the strategy's "Prudent" scenario (30 sites), which falls after 2029.

## Step 6: Pitch

See [`pitch-proposal.md`](pitch-proposal.md): 10 slides, 5 Ps, story spine, CAST, demo placement, likely jury questions, rehearsal plan.
Pitch length is not stated in the 12th-edition Participant Playbook or in the EUSPA Rules of Contest, so we assume 5 minutes plus
questions. Submission checklist and TAIKAI texts: [`taikai-submission.md`](taikai-submission.md).

### Official award criteria (EUSPA Rules of Contest, § 4.5; formally for editions 7–10, to confirm for the 12th)

| Criterion (0–5 each, max 15; ties: relevance, then innovation) | Answered by | Missing |
| --- | --- | --- |
| Relevance of the prototype **and business idea** to the theme/challenge | steps 3, 4 and 5; 4 of the 5 Challenge #1 example scenarios | physical-damage imagery not built; no jammer localisation; say the Ukraine link explicitly (Constanța is Ukraine's main seaport since 2022) |
| Innovativeness and value for future users and customers | step 4 | user evidence (zero interviews so far); a measured attack-to-alert time |
| Quality of the team | step 1 | 2 people (no minimum in the rules); real names, roles, bios; coordinator named on TAIKAI |

## Honest gaps

- 2 people instead of 3–5; no CBO.
- No customer interviews yet: personas, scores and prices are assumptions. Validation starts today ([`validation-kit.md`](validation-kit.md)).
- No GNSS receiver at the port: OSNMA runs on the public galmon feed or a recording, which shows the mechanism, not on-site detection.
- We don't see the jamming type, bands other than L1/E1, or the source location: that needs the ground sensor (roadmap).
- ADS-B does not see at ground level; EGNOS is simulated until EDAS access is approved; the demo's Copernicus product is not of Constanța.
- GFW data is non-commercial; protection from competition is weak (2/10); no forecast number is validated.
