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
| 2. Customer | **Two use cases (28 Nov, after the second mentor conversation; full detail in [`use-cases.md`](use-cases.md)):** (1) **energy**: a wind or solar farm whose remote monitoring is jammed or spoofed; (2) **cargo stolen at sea, ship to ship (STS)** (final version, 28 Nov, evening: a bulk carrier with wheat from Constanța, AIS off then faked, GNSS jamming on board, transfer to a crane ship; calibrated on the 2022–2024 Black Sea "grain laundering" cases). The **port** is where the cargo leaves from (terminals as fixed sites). Defence after a civil case study; telecom/timing out of scope. |
| 3. Problem | The highest-scoring problems are linked: "I don't know whether my site is being jammed right now" and "I must prove to NIS2 auditors what I checked and when". **Focus, on a mentor's advice: one attack vector, GNSS jamming.** Time spoofing appears as a second threat, seen by the same piece (OSNMA); signal replay comes after. |
| 4. Product | **Repositioned (28 Nov, evening):** the product is a **network of GNSS sensors at customers' sites**: a receiver with Galileo OSNMA authentication and interference monitoring, plus the Kineis field box where there is no network or as a second path. Our analysis layer sits on top. The customer learns in under a minute [target] that *their* GNSS is jammed or spoofed, which systems are affected and what to do, with the NIS2 report and evidence attached. **Public data** (ADS-B, OSNMA via galmon, Copernicus, GFW) is the free tier, the regional context and today's proof of concept. The sensors **do not exist yet**. |
| 5. Business | **One product, two revenue lines:** a monthly subscription per site (energy) and a fee per voyage (cargo, paid by the cargo owner or grain trader); plus a free tier on public data and integration. 37/70 on the 7 questions. The 3-year forecast reaches 14 sites, 60 voyages and about €180,000 a year in 2029; break-even is about 19–20 paid sites [assumption]. |
| 6. Pitch | **The pitch to use: [`pitch.md`](pitch.md)** (3 minutes, 6 slides, owned by `reidu`): hook the BSI 2022 case; the wind farm, then grain stolen at sea ship to ship; demo: the `/story` page on simulated data (`?case=wind`, `?case=cargo`, four steps each). [`pitch-proposal.md`](pitch-proposal.md) is the long version, kept for Q&A. |
| Proposals | **For the team to approve** (review of 28 Nov, evening): use case 2 reframed, the insurance channel, a phased scaling plan with a funding ask, validation by Sunday: [Proposals](#proposals-for-the-team-to-approve-review-of-28-nov-evening). |
| Gaps | Small team. No customer interviews yet. The sensor is not built. The price is a calculation value. GFW and galmon need an agreement or a replacement ([`licensing.md`](licensing.md)). |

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

| Criterion | S1 Energy (wind and solar farms, substations; offshore later) | S2 Cargo stolen at sea, ship to ship (the cargo owner or grain trader pays; the cargo insurer is the channel; the charterer influences; authorities as users) | S3 Port terminals: where they meet | S4 Defence / dual use |
| --- | --- | --- | --- | --- |
| Market value | 4: 40–80 sites in Dobrogea [assumption, from strategy] | 3: the pattern is documented: in 2022–2024 grain on the Black Sea was moved with AIS off and transferred ship to ship ([Windward via gCaptain](https://gcaptain.com/windward-flags-dark-activity-and-ship-to-ship-transfers-to-launder-ukrainian-grain), [Lloyd's List](https://www.lloydslist.com/LL1141291/Russia-accused-of-shipping-stolen-Ukrainian-grain-via-Crimea)); 18.5 Mt of grain through Constanța in Jan–Oct 2026 (Baird Maritime); value of thefts and exposed voyages **unknown** | 3: 20–45 sites [assumption] | 3: few sites, budget |
| Market access | 4: NIS2 Annex I 1(a), CER; official precedent (BSI 2022) | 3: competitors watch ships from outside: Windward, Kpler and Spire analyse AIS and dark vessels; our difference is an authenticated position (OSNMA) and signed evidence from on board, not another vessel map; the cargo insurer is the channel: it recommends or discounts (NorthStandard model) [assumption]; the charterer influences; authorities (Border Police, harbour master) as users | 4: NIS2 Annex I 2(c); one port | 2: long procurement |
| Our expertise | 4: **the demo runs** (Dobrogea drill), Kineis box | 4: **the STS demo is built** (`/story?case=cargo`, site `cargo-1`, simulated); signed box on the real Kineis kit; Sentinel-1 via GFW (`maritime/`) | 3: port jamming demo | 2: no sales contacts |
| **Total /15** | **12** | **10** | **10** | **7** |

**Decision (after the second mentor conversation):** energy is the first revenue line (demo runs, NIS2 obligation, official precedent);
cargo stolen at sea, ship to ship, the second (final version, 28 Nov, evening; [`use-cases.md`](use-cases.md), §3), with the same product
mounted on the hatch covers; the cargo owner or grain trader pays, the cargo insurer is the channel, the charterer influences, authorities are users; terminals are where
the cargo leaves from (fixed sites with a subscription); defence after a civil case study. Telecom/timing is out. Starting with terminals remains an alternative if interviews show
better access in the port.

**Persona D [hypothetical]: the grain trader or shipowner.** A logistics lead exporting wheat from Constanța on a chartered handysize bulk
carrier (~30,000 t). Frustration: AIS can be switched off (documented in the 2022–2024 cases) or faked (documented for oil outside the Black Sea; an
assumption here); an ordinary tracker just "loses signal"; without TrueSignal a shortfall of ~3,000 t (~10%) [assumption] shows up only at
discharge; it is no measuring error (a draft survey explains only a few percent), but without evidence the dispute drags on for
months and nobody can show where the cargo went; and the risk of being linked to stolen or sanctioned cargo. Payer: the cargo owner or grain trader
[assumption]; the cargo insurer is the channel. Influencers: the charterer, the shipowner's P&I club, the authorities (Border Police, harbour master).
Pricing: per voyage.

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
| 8 | Bulk cargo is stolen at sea, ship to ship, with AIS off or faked and GNSS jammed (updated 28 Nov, evening) | 4 | 3 | 4 | 4 | **15** |

I = Important, T = Tangible, U = Unsatisfied, L = Lucrative; 1–5 [team score]. Problems 1 and 2 are one story told by two people: the
dispatcher wants to know what to trust, the CISO must prove it. The pitch opens with 2 and closes with 1. No documented case of a
tampered Copernicus product was found, so 7 is a feature, not a selling point.

**Focus (28 Nov, on a mentor's advice): one attack vector, GNSS jamming.** It is the most frequent and best documented on the Black
Sea (124,235 ships jammed in Q3 2026, Windward), and its witnesses (aircraft, ships) already exist without our hardware. Time spoofing
is the second threat, seen by the same piece (OSNMA shows the time is no longer authentic; that is the wind story: jamming first, then
the pulled clock). Meaconing (replay) comes later: OSNMA alone does not catch it. Problems 4, 5 and 7 stay in the product, in the background: two of them are Challenge #1
scenarios (Copernicus monitoring, contingency drill), and relevance to the challenge breaks ties.

Online evidence: Windward (30% of observed jamming in the Black Sea, Q3 2026); EASA lists FIR Bucharest among the top 6 regions
(25 Nov 2026); IMCA IN 1730; the Border Police OSNMA procurement. Keyword searches: **not done yet**. Patent and Copernicus/Galileo Masters search (**web search, 28 Nov evening, ~10 min; not a direct
Google Patents or Espacenet query**): no Masters winner found for on-site jamming or OSNMA monitoring; no patent found combining OSNMA
authentication, jamming and an on-site alert; closest is Thales [US 9,423,501 B2](https://patentimages.storage.googleapis.com/cd/44/29/3835795674a500/US9423501.pdf)
(a reference station checking for jamming and spoofing sources; **search only**). New ESA NAVISP-funded competitors: Dimetor (GNSS
receivers on telecom towers) and onocoy (community monitoring with AI) ([ESA](https://www.esa.int/Applications/Satellite_navigation/No_signal_left_behind_new_ways_to_detect_jamming_and_spoofing), **search only**). "Not found", not "does not exist".
From [`research/buyers.md`](research/buyers.md), pages read: **insurers already pay** (NorthStandard, since 23 Sept 2026, gives members
15% off PntGuard, a jamming and spoofing detection product: [Maritime Executive](https://maritime-executive.com/corporate/northstandard-partners-with-pntguard-to-help-members-combat-gnss-jamming-and-spoofing));
**the cost of risk** (since 16 Sept 2026 the London market lists the whole Black Sea as a war-risk area, premiums add "hundreds of
thousands of dollars" to a 7-day voyage, and a ship sank about 13 nm off Constanța on 23 Oct 2026, cause not independently confirmed:
[gCaptain/Reuters](https://gcaptain.com/londons-marine-insurers-widen-black-sea-high-risk-zone-as-shipping-attacks-surge/),
[Insurance Business](https://www.insurancebusinessmag.com/uk/news/marine/its-worse-than-the-second-world-war--but-not-everywhere-596604.aspx));
**grain stolen at sea** (2022–2024: grain moved with AIS off and transferred ship to ship, sometimes with crane vessels; Lloyd's List
counted at least 10 bulk and cargo ships, all with AIS off; accusations mostly from Ukraine, no final ruling found:
[Windward via gCaptain](https://gcaptain.com/windward-flags-dark-activity-and-ship-to-ship-transfers-to-launder-ukrainian-grain),
[Lloyd's List](https://www.lloydslist.com/LL1141291/Russia-accused-of-shipping-stolen-Ukrainian-grain-via-Crimea));
**local exposure** (a naval drone with explosives destroyed near the Neptun Deep platform on 20 Aug 2026; work continued:
[AGERPRES](https://agerpres.ro/english/2026/08/20/marine-drone-destroyed-in-area-of-neptun-deep-platform---defmin-miruta--1586456)).

## Step 4: Product

### Positioning: why public sources are not enough

**The question:** what would stop an operator from opening the 3–4 public sources themselves? **Honest answer: nothing.** Aggregating
public sources is not something anyone pays for. So:

| Layer | What it is | Status (28 Nov) |
| --- | --- | --- |
| **The product: the on-site sensor** | a GNSS receiver with Galileo OSNMA authentication and interference monitoring (jamming indicator, AGC, spectrum); where there is no network, or as a second path when the main one is attacked, the Kineis field box (signed satellite messages) | **not built**; Kineis box: code and simulator |
| **The analysis layer** | correlates site data with public and space data; site verdict, affected systems, plan, signed timeline, NIS2 report | the engine runs today on public data |
| **The free tier** | regional context from public data: ADS-B, OSNMA via galmon, Copernicus, GFW | runs today; GFW and galmon cannot go commercial without agreement |

**The line:** "Today, on public data, the prototype shows the engine: correlation, verdict, response, report. The product is the sensor
network at customers' sites."

**Why customers pay:** (1) data nobody else has, with a network effect: every new sensor improves the regional map for every customer;
(2) spoofing is only visible locally, with authentication (OSNMA alone does not catch signal replay); (3) the link to the customer's
systems: what depends on GNSS and what it falls back to; (4) a signed timeline as evidence for the authority and the insurer.
"Under a minute" is a **target**: receiver interference indicators react fast [to measure]; OSNMA needs at least 30 s per tag and
130–300 s at start-up.

### Second segment: energy (time and data)

"At the port the problem is position; at energy, time and data; same engine." Updated after the second mentor conversation: energy is the first use case ([`use-cases.md`](use-cases.md)).

- **Time.** NIST: synchrophasor applications need time "on the order of 1 µs and better" (IEEE C37.118-2011, TVE under 1%); protective
  relays "tens of microsecond to one millisecond"; relays "rely on GNSS synchronization"; "the increasing prevalence of jamming and the
  potential for spoofing" drives the search for alternatives; DHS tests found "all receivers tested are vulnerable to jamming"
  ([NIST SP 1500-08, *Timing Challenges in the Smart Grid*, Jan 2017](https://doi.org/10.6028/NIST.SP.1500-08)). CISA recommends "at
  least two or more traceable time sources" ([CISA Time Guidance](https://www.cisa.gov/sites/default/files/2023-02/time_guidance_network_operators_cios_cisos_508.pdf)).
  Jamming makes the clock drift; spoofed time is accepted silently. The sensor compares authenticated GNSS time with a local clock (not built).
- **Forged data.** The field box sends independent, signed measurements on a path separate from SCADA. Plausibility from space: CAMS solar
  radiation for solar farms (built, on simulated sensor data); **Sentinel-1 OCN** ocean wind for offshore wind (not built). OCN's OWI
  component gives "an ocean surface wind vector (speed and direction)" on a grid "normally set to 1km", with a coast and land mask
  ([ESA SentiWiki](https://sentiwiki.copernicus.eu/web/s1-processing)). **Unverified:** accuracy, reference height, mask distance,
  revisit and current CDSE availability. It applies only at sea; the Dobrogea farms are onshore.
- **Offshore.** Vessels on dynamic positioning depend on GNSS, and several GNSS references are not real redundancy ([IMCA IN 1730](https://www.imca-int.com/resources/technical-library/in-1730-gnss-jamming-and-spoofing-operational-impacts-and-mitigation-for-dynamic-positioning-dp/)).

### GNSS jamming: what we see, what we don't, what comes next

| Question | Honest answer |
| --- | --- |
| What we see | jamming **effects** on receivers, from independent witnesses: aircraft (ADS-B NIC/NACp, real, live, radius up to 250 NM), ships (Sentinel-1 radar detections without AIS, via GFW, 3–5 days late), Galileo OSNMA (pilot: on-site receiver; today: a real recording), EGNOS (whether the system itself is healthy, so a cause is local; simulated until EDAS). Plus Kp (NOAA) for a natural cause. |
| How we confirm | at least 2 independent witnesses degraded at the same site within 30 min → incident "probable GNSS interference"; 3 or more → high confidence. In the drill, all 4 degrade at the terminal. |
| Bands | **L1/E1 only**: aircraft mostly use GPS L1, OSNMA is on Galileo E1, EGNOS on L1. Not L2, L5 or E5. |
| Type (spot, sweep, barrage, pulsed) | **not seen**: we don't listen to the spectrum. |
| Source location | **not found**. |
| Jamming vs spoofing | a hint from ADS-B: jamming drops both integrity values; spoofing shows good integrity on a wrong position. Characterisation (area, duration, intensity, hint) is being added to `adsb/` by another session; claim it only if it runs. |
| Roadmap | (1) **a ground sensor** per site (receiver with interference monitoring and on-site OSNMA, which already makes spoofing visible) → jamming type and bands; (2) **2–3 sensors** → source location; (3) **replay detection**, which OSNMA alone does not catch, plus timing checks. |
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
OSNMA had a planned outage: a system treating missing proof as fine would have shown green); (4) **evidence at claim time**: the
Association of Average Adjusters says a spoofing grounding would normally be covered by hull insurance, and an insurer applying the cyber
exclusion must show the spoofing was used "as a means of causing harm", which is difficult from the mere fact of spoofing
([WPO, 08.08.2025](https://www.worldports.org/gps-spoofing-and-groundings-are-shipowners-still-covered-asks-the-aaa/); AAA paper not
opened). Nobody has trustworthy data today; a signed, independent log is that evidence.

**New competitors and partners:** **PntGuard** (SGM Technology; ship backup position via Iridium PNT and interference alerts, distributed
by NorthStandard): a precedent and a competitor at sea; it does not cover fixed sites, grid time or signed cargo logs [inference from its
description]. **GMV Innovating Solutions Romania, RIPTIDE** (ESA NAVISP "Monitor & Protect" demonstrator for the Black Sea and Lower
Danube, TRL 6, 20 Jan 2026: [ESA NAVISP](https://navisp.esa.int/news/article/final-presentation-riptide-phase-2)): a possible partner
or a direct local competitor.

### MVP for a pilot

Critical: per-site verdict, response plan, verdict sheet and NIS2 draft, correlation, **ADS-B integrity** (real, live, in the
terminal's verdict and in the correlation; it cannot see at ground level). Technical must-haves still missing: **a ground sensor at
the site** (receiver with interference monitoring or SDR: jamming type and bands; on-site OSNMA), **accounts, roles and customer
hosting** (the server now listens only on 127.0.0.1); the Kineis box for the energy pilot (not yet tested over satellite). Later:
localisation with 2–3 sensors; timing checks against replay/meaconing (OSNMA alone does not catch it).
Secondary: CAMS, Copernicus provenance, EGNOS (simulated until EDAS access), dark vessels (GFW data is **CC BY-NC 4.0, non-commercial**: a paying customer needs a
GFW agreement), SIEM/CAP export, Kineis Doppler position.

## Step 5: Business

**Revenue model:** (1) a free or low-cost tier on public data (regional context, the acquisition channel; GFW and galmon excluded
commercially); (2) the core: a monthly **subscription per site with sensor** (hardware at cost + service: verdict, affected systems, plan,
signed timeline, NIS2 report); (3) **integration** with the customer's systems (SIEM, SCADA, terminal system); (4) **cargo**: a fee per voyage or per
vessel for the hatch-cover boxes, the signed alarm at the next satellite pass, the "hatch open + jamming + fake AIS" correlation, the last
authenticated position, the signed timeline and a Sentinel-1 image as delayed evidence; plus crisis drills (CER, art. 13). A new customer is a new site profile, not a new product. No public price exists
for per-site GNSS monitoring, so we use the strategy's calculation values of €500, €1,000 and €2,000 per site per month; the
forecast uses €1,000.

### The 7 questions (0–10, [team score])

| Question | Score | Why |
| --- | --- | --- |
| Switching costs | 7 | installed sensor linked to the customer's systems, tailored plan, signed timeline and audit history; but no contract yet |
| Recurring revenue | 8 | monthly per-site subscription; box and drills are one-off |
| Earning before spending | 2 | sensor bought and installed before the first invoice; free or funded pilots |
| Cost structure | 4 | free EU data, no receiver R&D, but hardware and installation per site; no competitor cost data |
| Others doing the work | 6 | EU funds Galileo, Copernicus, CAMS; receiver makers; adsb.lol. Limit: GFW and galmon not usable commercially without agreement |
| Scalability | 5 | same software, but a sensor and an installation per site; each new sensor improves the map for all |
| Protection | 5 | our own sensor data, growing with each site (network effect), plus system links and signed timelines; but the network is still zero and sensor vendors are close |
| **Total** | **37/70** | vs 36/70 without sensors: switching costs and protection rise; cash timing, cost and scalability fall |

### Go-to-market

Dec 2026: 10 interviews, APM operator list, Techcelerator "Defender" access if we win locally. Jan 2027: CASSINI Business Accelerator
application (€75,000 voucher, requires traction). H1 2027: one terminal and one wind-farm pilot, 3–6 months. H2 2027: case study,
first paying customer. 2028: more Constanța operators, Danube ports, Dobrogea energy, first steps in Bulgaria. 2028–2029: next NATO
DIANA call ("Operational Resilience in Contested Environments"; the 2027 call closed on 3 July 2026). Channels: direct to CISO and
operations; **insurers as a channel, not the first buyer** (after a cargo pilot, the NorthStandard model: a member discount in a
loss-prevention programme; no insurer requires such a product today); NIS2 auditors and integrators [assumption]; receiver and tracker
makers as partners [assumption]; public programmes.

**Pilot targets** (from the ranking in [`research/buyers.md`](research/buyers.md); **targets, not customers**; budgets not public).
**The list we say everywhere (pitch, TAIKAI): wind operators in Dobrogea (PPC, Hidroelectrica) and grain traders shipping from Constanța.**
OMV Petrom and Oil Terminal stay as reserve targets, not in the pitch:

| # | Target | Score /30 | Pilot | First step |
| --- | --- | --- | --- | --- |
| 1 | PPC, Fântânele-Cogealac (600 MW) | 22 | use case 1 at a substation; SCADA vs box | one-page proposal to PPC Romania; meeting with the OT or asset lead |
| 2 | OMV Petrom, Neptun Deep | 22 | box and sensor at an isolated site; later support vessels | register via Neptun Deep expressions of interest; ask CASSINI organisers for an introduction |
| 3 | Oil Terminal, Constanța | 22 | fixed site: NIS2 report + cargo handover log | letter to the board; ask how they buy |
| 4 | Grain traders shipping through Constanța (e.g. TTS and Cargill via Canopus Star; Comvex's customers) | 20 | use case 2: signed boxes on the holds of one chartered bulk carrier, 10 voyages | meeting with the trader (the terminal as introduction); who carries the shortfall risk at discharge? |
| 5 | Hidroelectrica, Crucea Nord (108 MW) | 20 | use case 1 at a state operator | meeting with the security directorate; watch SEAP |

Partner, not customer: NorthStandard (after the first cargo pilot). Reserve: Constanța South Container Terminal (DP World), only if a container variant returns (not in the pitch).

**Traction today: zero customers, zero interviews.**

### 3-year forecast [assumption]

Assumptions: €1,000/site/month (strategy calculation value); meeting → pilot 20%; pilot → paid 50%; 1.5 sites per customer; box sold at
cost (no margin counted); sensor at cost too, with the €1,195 OSNMA receiver kit as a **lower bound** (a receiver with interference
monitoring and spectrum may cost more [unverified]; Kineis is paid, no public price); "meetings" include operators coming from the free tier;
no churn; drills and integration not counted; €4,000/month full cost per person **[working parameter, no source]**;
hosting, data, travel and legal €10k/€20k/€30k **[working parameter]**; about €1,200 hardware per pilot (the €1,195 receiver).
**Cargo line:** €1,000 per voyage **[assumption: calculation value, no public benchmark]**; the value of a ~3,000 t
shortfall (~€0.6–0.7 m at €200–230/t) is **unverified** and not used in the pitch; sensitivity €500 and €2,000; 2028: one pilot
customer, 10 voyages; 2029: 2 customers, 60 voyages; mobile box €500 **[working parameter, no source]**, about 5 per vessel (one per
hold), 20 boxes in 2028 and 100 in 2029, reused across voyages.

| | 2027 | 2028 | 2029 |
| --- | --- | --- | --- |
| Meetings → pilots → new customers | 10 → 2 → 1 | 30 → 6 → 3 | 50 → 10 → 5 |
| Customers / sites at year end | 1 / 1 | 4 / 6 | 9 / 14 |
| Share of the 66–141 Romanian sites | 1–2% | 4–9% | 10–21% |
| Subscription revenue (€) | 6,000 | 42,000 | 120,000 |
| Cargo revenue (€) | 0 | 10,000 | 60,000 |
| **Total revenue (€)** | **6,000** | **52,000** | **180,000** |
| Subscriptions only, at €500 / €2,000 per month (sensitivity, no cargo) | 3,000 / 12,000 | 21,000 / 84,000 | 60,000 / 240,000 |
| People | 2 | 3 | 4 |
| Cargo boxes (€) | 0 | 10,000 | 50,000 |
| Total costs (€) | 108,400 | 181,200 | 284,000 |
| Result (€) | −102,400 | −129,200 | −104,000 |
| Possible funding, **not won** | CASSINI Accelerator €75,000; local prize €2,000 | next DIANA call, €100,000 | EUSPA / Horizon calls, in consortium |

**Break-even:** at 2029 costs with cargo boxes (about €23,700/month) and 2029 cargo revenue (about €5,000/month), about 19 paid sites at
€1,000; without the cargo line, about 20 sites, or about 10 at €2,000. One vessel's boxes (about 5 × €500) pay back after about 3
voyages at €1,000, before connectivity. Sites needed: 14–30% of the estimated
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

## Proposals, for the team to approve (review of 28 Nov, evening)

**Nothing here is decided.** Strategy decisions for `reidu` and `coleg`. Full version: [`business-design.md`](business-design.md), „PROPUNERI”.

- **P1. Reframe use case 2.** The documented 2022–2024 cases are grain (allegedly taken from Ukraine) moved by complicit carriers, not cargo
  stolen from a paying trader's chartered ship. Lead with **signed proof that the chartered ship did NOT make a hidden ship-to-ship
  transfer**, for the trader, cargo insurer or financing bank (sanctions guidance already asks for AIS and STS checks: OFAC/State/USCG
  global maritime advisory, 14 May 2020, [PDF](https://ofac.treasury.gov/system/files/126/05142020_global_advisory_v1.pdf), **to verify**).
  "Theft in progress" becomes the second benefit. New Q&A, "Who installs the box?": "The cargo owner, not the crew; the independent
  surveyor seals it on the hatch cover at loading. A removed or covered box goes silent or reports light, and silence is itself an alarm."
  Scored in [`research/use-case-options.md`](research/use-case-options.md), option (i): 21/30 as theft, 23/30 reframed.
- **P2. The right insurance channel.** NorthStandard is a P&I club (shipowner liability) and PntGuard is backup positioning (ship safety);
  cargo losses are paid first by cargo underwriters. Proposed slide-5 line: "Marine insurers already pay members to adopt jamming
  detection: NorthStandard, 15% off, since September 2026. After a pilot, we'll offer the same loss-prevention discount model to cargo
  underwriters and P&I clubs." Channel (2): cargo underwriters for cargo; P&I clubs for ship safety and claim evidence (AAA). Q&A: "P&I covers
  the shipowner, cargo insurance covers the cargo owner; we talk to both."
- **P3. Phased scaling plan** (all prices **[assumption]**):

  | Phase | When | What | Build | Funding | Exit metric |
  | --- | --- | --- | --- | --- | --- |
  | 0. Interviews, LOIs | Dec 2026 – Feb 2027 | 10 interviews: PPC, Hidroelectrica, 2 more wind/solar OT leads; 2–3 grain traders via Constanța; 2 cargo underwriters or P&I loss-prevention leads; 1 turbine service contractor | nothing new | local prize; Techcelerator Defender; CASSINI Accelerator application mid-January | 2 letters of intent |
  | 1. Two pilots | Q2–Q4 2027 | one wind substation (pilot fee €3–5k covering hardware) and one grain trader, 5–10 voyages | receiver integration (jamming indicator, C/N0); message v2 signing the position; signed wind timeline; accounts and hosting; own Sentinel-1 detection on CDSE | Accelerator voucher (€75,000, if won); pilot fees | measured attack-to-alert latency; false-alarm rate; one case study; one paid conversion |
  | 2. Romania and Bulgaria | 2028 | 6–15 sites via partners who reach many sites (turbine service contractors, NIS2 auditors) and the insurer discount | tiers: €500 software-only on the customer's OSNMA receiver; €1,000 with our sensor; €2,000 with the Kineis box; cargo €1,000 per voyage | first revenue; next NATO DIANA call | paid sites, recurring revenue |
  | 3. Other EU regions | 2029 → | EU regions with documented interference (read EASA before naming any); receiver-maker partnerships | — | DIANA; EUSPA or Horizon calls in consortium | break-even (~19–20 sites) |

  **The ask:** "~€340k to reach break-even by 2030: accelerator, DIANA and first revenue" (cumulative losses 2027–2029: €335.6k
  [assumption]; all funding **not won**). Show cost next to revenue on the financials slide.
- **P4. Validation by Sunday 13:30:** 3–5 short conversations with mentors or industry people using [`validation-kit.md`](validation-kit.md)
  (cards 1 and 3), plus the price reaction at €500/€1,000/€2,000 and "which use case would you buy?"; one quote each; the result as
  "This weekend we spoke with N people; X said …" in `pitch.md` (`reidu`'s call) and the TAIKAI summary. Fewer than 3: say "we start
  interviews in December", never an invented number. The patent/Masters search is done as a web search (above).

## Honest gaps

- 2 people instead of 3–5; no CBO.
- No customer interviews yet: personas, scores and prices are assumptions. Validation starts today ([`validation-kit.md`](validation-kit.md)).
- **The sensor (the product) is not built.** Today the engine runs only on public data; OSNMA on galmon or a recording. Never imply we have sensors.
- "Under a minute" is a target, not a measurement.
- We don't see the jamming type, bands other than L1/E1, or the source location: that needs the ground sensor (roadmap).
- ADS-B does not see at ground level; EGNOS is simulated until EDAS access is approved; the demo's Copernicus product is not of Constanța.
- The pilot targets' budgets are not public; we don't estimate them.
- GFW and galmon need an agreement or a replacement ([`licensing.md`](licensing.md)); protection is 5/10 only once sensors are installed; no forecast number is validated.
