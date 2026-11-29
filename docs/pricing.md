# TrueSignal pricing model for the pitch (built 28 Nov 2026 from the checked research)

Conventions:
- All prices are in EUR excluding VAT.
- Every source was read on 28 Nov 2026 unless another date is shown.
- **[estimate]** means we derived the number, and the working is shown next to it.
- "Quote-only" means the vendor publishes no price.
- Team cost is €4,000 per person per month. This is the working value I9 in `docs/business-design.md` §5.4, and it has no source.
- No repo file was edited.

---

## 1. Kit cost per unit

| Kit | Main parts and why | Parts | Unit cost incl. assembly and test |
|---|---|---|---|
| **Site, low-cost** ("Monitor") | **GNSS:** u-blox ZED-X20P on an ArduSimple simpleRTK4 kit, €275. It has OSNMA, all bands and CW jamming detection, at about 30% of the price of a Septentrio module.<br>**Compute:** Raspberry Pi 5, €88.<br>**Kineis:** Arribada SMD Standalone, €99.99, pre-certified by CLS.<br>**Enclosure:** Fibox IP66, €62. | ≈ €710 | **≈ €860–910** [estimate: labour 3–4 h at €40–50/h] |
| **Site, professional** ("Protect") | **GNSS:** Septentrio mosaic-T, €1,195. It adds a real spectrum analyser and AIM+, which make the jamming verdict defensible.<br>**Compute:** RevPi Connect 5, industrial, €581 ("as low as").<br>**Antenna:** IP67 survey antenna, €199.<br>Also a surge protector and a buffer UPS. | ≈ €2,580 | **≈ €2,850–3,000**; ≈ €3,200–3,300 with LTE (Teltonika RUTX11, €330) |
| + data gap closers (Protect) | Own AIS station, ≈ €400–550 [estimate]. Own ADS-B feeder, ≈ €80–120 [estimate]. Details in §2. | | **+ ≈ €480–670** |
| Off-grid add-on | Victron MPPT controller, 2 × 50 W panels, 20 Ah LiFePO4 battery | ≈ €480 | ≈ €480 |
| **Cargo box, low-cost** | ZED-X20P module, €165.98 (DigiKey, verified), on our own carrier board.<br>Arribada SMD Full Kit, €129.99.<br>3 Saft LS33600 cells, a reed hatch switch and an IP67 Fibox enclosure. | ≈ €650 | **≈ €750–800** |
| **Cargo box, professional** | Same GNSS module.<br>KIM2 module (quote-only, so €130 is budgeted).<br>6 cells, an accelerometer and an IP68 metal enclosure. | ≈ €875 | **≈ €1,025–1,075** |

Batteries are consumed on every voyage. They cost **≈ €95–200 per box per voyage** with the receiver running continuously.

Sources:
- [Septentrio shop](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna)
- [DigiKey ZED-X20P](https://www.digikey.ie/en/products/detail/u-blox/ZED-X20P-00B/26735947)
- [Arribada](https://arribada.org/arribada-smd/)
- [RevPi](https://revolutionpi.com/shop/en/revpi-connect-5)
- [Notebookcheck, RPi 5 pricing](https://www.notebookcheck.net/Raspberry-Pi-confirms-new-pricing-for-popular-single-board-computers.1264226.0.html)
- [ArduSimple](https://www.ardusimple.com/product/simplertk4-basic-starter-kit-zed-x20p/): search snippet only, the page returned HTTP 403 to the checker
- [Farnell LS33600](https://pt.farnell.com/en-PT/saft/ls33600-flc/battery-d-3-6v-17ah/dp/4558531): snippet

**Hardware model.** We keep ownership of the hardware and lease it inside the subscription, amortised over **36 months** [assumption], with spares adding 15% [estimate]. A customer who wants to buy the kit pays cost plus 15–20% [assumption], and the subscription drops by the amortisation line.

---

## 2. Recurring costs

### 2a. Data sources: what we pay for, what is free, how we close the gaps

| Need | Choice | Cost to us | Licence | Source |
|---|---|---|---|---|
| Dark ships (replaces GFW, which is non-commercial) | Our own Sentinel-1 detector on CDSE, starting from the Ai2 Skylight model (its licence still has to be checked) | Data €0 within 12 TB per 30 days. One Hetzner CCX23 server is €73–86/mo, so **€90–140/mo platform-wide** [estimate] | Copernicus licence, commercial use OK | [GFW FAQ](https://globalfishingwatch.org/faqs/can-i-use-global-fishing-watch-apis-for-commercial-purposes/), [CDSE quotas](https://documentation.dataspace.copernicus.eu/Quotas.html), [Hetzner](https://www.hetzner.com/cloud/general-purpose/) |
| Paid SAR imagery on demand | Umbra Spotlight, from **$675 per scene** | passed through at cost plus margin | commercial | [Umbra](https://umbra.space/pricing/) |
| AIS at a site | One own station unlocks **AISHub (free, commercial use OK, 1 request/min, no raw redistribution)**. Backup: **Datalastic Starter, €199/mo**, platform-wide | station ≈ €11–15/mo over 36 months [estimate] + €199/mo shared | AISHub: credit required. Datalastic: commercial | [AISHub](https://www.aishub.net/join-us), [Datalastic](https://datalastic.com/pricing/) |
| AIS on the open sea (voyages) | VesselFinder terrestrial AIS at €0.029–0.035 per record | **€21–25 per voyage** [estimate: 720 hourly records] | commercial | [VesselFinder](https://www.vesselfinder.com/vessel-positions-api) |
| Satellite AIS | Kpler/Spire, ORBCOMM | **quote-only, so not in the price** | contract | [Spire](https://spire.com/plans/) |
| Wide-area jamming picture | Our own NIC/NACp map from adsb.lol, plus our own feeder, which raises the quota to 7,200 requests/day | feeder ≈ €2–3/site/mo [estimate] | ODbL, attribution | [adsb.lol](https://www.adsb.lol/docs/open-data/api/) |
| ADS-B backup (the adsblol/api repo is archived) | **Flightradar24 API Essential, $90/mo (≈ €82)**, platform-wide | €82/mo | flagged commercial; the plan terms are not yet read | [FR24 API](https://fr24api.flightradar24.com/subscriptions-and-credits) |
| Rejected on price or licence | FlightAware AeroAPI (B2B needs Premium, **$1,000/mo minimum**). OpenSky (non-commercial). GPSJam (no licence). Spire, HawkEye and GPSwise feeds (quote-only) | – | – | [AeroAPI](https://www.flightaware.com/commercial/aeroapi/) |
| Free institutional data | Galileo OSNMA, EGNOS/EDAS (commercial use to be confirmed in writing), CAMS, NOAA SWPC, CelesTrak (internal use only) | €0 | see `licensing.md` | – |

**Platform-wide data cost: ≈ €170–225/mo**, or **≈ €370–425/mo with Datalastic**. At 10 sites that is ≈ €17–42 per site.

### 2b. Monthly cost per site, at 10 sites [estimate]

| Line | Monitor (low-cost kit) | Protect (pro kit + AIS + ADS-B) | Basis |
|---|---|---|---|
| Kit amortisation, 36 months, spares included | 25–30 | 80–95 | §1 |
| AIS station + ADS-B feeder amortisation | (feeder only, in data line) | 13–18 | data section |
| Hardware replacement, 5–10% of units per year | 4–8 | 12–25 | ops section [assumption] |
| Connectivity (Kineis ≤ 24 msg/day + 1NCE cellular) | 10–15 | 15 | [NAVISP](https://navisp.esa.int/actors-involved/details/300/show) €1–5/device/mo (undated); [1NCE](https://www.1nce.com/en-eu/1nce-connect/pricing) €12 for 10 years. **The Kineis tier price is quote-only** |
| Data, platform share + own feeder | 19–25 | 37–42 | §2a |
| Hosting (2× Hetzner CPX32, backups, object storage, PagerDuty) | 10–19 | 19–35 | [Hetzner](https://www.hetzner.com/cloud/regular-performance), [PagerDuty](https://www.pagerduty.com/pricing/incident-management/). €35 is the dedicated per-customer instance |
| Preventive visit | 25–40 (every 2 years) | 50–75 (every year) | 1 technician-day ≈ €660 ([BM CAT tariff, valid 1 Jan 2026](https://bm-cat.com/ro/wp-content/uploads/sites/5/2026/01/Tarife-Manopera-01-01-2026.pdf), a machinery-service proxy) |
| Insurance share | 5–15 | 5–15 | GL from €550/yr ([Business Review, 2024](https://business-review.eu/?p=260280)) |
| **Direct cost (COGS) per site per month** | **≈ €100–155** | **≈ €230–320** | |

Connectivity is about 1.5% of the price, and hosting is 2–3.5%. **Neither is a cost risk.**

### 2c. Cost per cargo voyage: 5 hatch boxes, low-cost box, the surveyor installs [estimate]

| Line | €/voyage | Basis |
|---|---|---|
| Box amortisation | 215 | 5 × €775 / 18 voyages [assumption: 6 voyages a year for 3 years] |
| Loss or damage | 80–195 | 2–5% of box value per voyage [assumption] |
| Batteries | 160–550 | Duty-cycled: 1 cell per box at €31.63. Continuous: 3 cells per box at €31.63–41.83 |
| Kineis airtime | 5–50 | 5 × €1–10 per device per month ([NAVISP](https://navisp.esa.int/actors-involved/details/300/show), [disk91 2021](https://www.disk91.com/2021/technology/internet-of-things-technology/satellites-iot-is-now-ready-for-use-with-kineis/)) |
| Terrestrial AIS | 21–25 | VesselFinder |
| Return of the boxes from the discharge port | 100–300 | **no source.** The cells come out before shipping [assumption: lithium dangerous-goods rules] |
| Analyst review + hosting | 50–100 | 2–4 h at €24/h (I9 €4,000 / 168 h) |
| **Total** | **≈ €630–1,435** (mid case ≈ €820) | |
| Option: our technician at the loading port | +€300–600 | ops section |
| Option: live tracking over Iridium IMT, one box | +€40–55 per voyage + €255 of hardware | [Ground Control IMT](https://groundcontrol.com/products/iridium-messaging-transport-imt-pricing/) ($34–50/mo, 3-month commitment), [SparkFun RockBLOCK 9704](https://www.sparkfun.com/rockblock-9704-sma.html) |

**Honest finding:** the €1,000 per voyage in business-design C1 is **below cost in the bad case** (continuous batteries, 5% loss).

---

## 3. Support tiers

**Decided by the team (28 Nov 2026): at the start, 24/7 phone availability run by the founders.**
- Detection and alerts run automatically 24/7 from day one.
- A support phone number is answered 24/7 by 2–3 founders in rotation (one week on call each), not a staffed desk.
- Targets [assumption, to test in the pilot]: answer within 15 minutes, confirm or dismiss the verdict within 60 minutes.
- Cost to us: phone forwarding + PagerDuty (≈ €0–95/month) and the founders' time. No night shifts, no extra hires.
- It holds while there are few sites (roughly up to 10–15). Beyond that, a partner SOC (from €3,000/month) takes the first line, and an in-house desk only from ≈ 17 sites on the 24/7 tier (see below).
- On stage: "A real person answers the phone 24/7 from day one; the system watches 24/7 on its own."

### Options compared

| Option | What the customer gets | Staffing | Cost to us | Source |
|---|---|---|---|---|
| **Business hours** (Monitor) | Detection and alerts run 24/7 automatically. A human answers Mon–Fri 8:00–18:00 | core team | ≈ €0 extra. The PagerDuty Free plan (5 users) is enough | [PagerDuty](https://www.pagerduty.com/pricing/incident-management/) |
| **24/7 on-call engineer** (Protect) | Automatic 24/7. An engineer confirms the verdict within an agreed time [assumption: 30–60 min] | rotation of **3 engineers** | 10–20% allowance on 3 × €4,000 = **€1,200–2,400/mo** fixed, + PagerDuty Pro ≈ €95 | ops section. The allowance is an assumption; no Romanian standard was found |
| **24/7 staffed desk via MSSP** (24/7 tier) | A human does first-line triage 24/7 from our runbook, and we handle escalation | outsourced | **from €3,000/mo** fixed | [Opsio](https://opsiocloud.com/de/soc-security-services/) (page updated Nov 2026). Romanian MSSPs are quote-only |
| In-house 24/7 desk | 1 seat staffed around the clock | 5 FTE (8,760 h ÷ ~1,776 h) | **≈ €16,800/mo**: 5 × €3,110 median employer cost, + 8% night premium | [folositor.ro salaries](https://folositor.ro/ghid/cat-castiga-un-specialist-securitate-cibernetica); Labour Code art. 126 (+25% at night) |

**Rule [estimate].** The 24/7 tier earns €1,000 per site above Protect.
- The MSSP pays for itself from **3 sites** on that tier.
- An in-house desk pays for itself only from **≈ 17 sites** on that tier.
- So we do not promise our own staffed SOC from site 1. A generic MSSP has no GNSS skills, so it only does first-line triage.

---

## 4. Proposed prices

**Tiers decided by the team (28 Nov 2026):** Monitor and Protect have business-hours support (automatic detection runs 24/7). The 24/7 phone line by the founders is the **24/7 Advising** tier. The cost rows below that mention a 24/7 on-call engineer for Protect now belong to 24/7 Advising; at the start the founders' rotation replaces the paid on-call allowance.

The tiers match the 500 / 1,000 / 2,000 € calculation values in business-design P3. **They hold up against the cost check.**

| Tier | Includes | Price/site/mo | COGS at 10 sites | Gross margin |
|---|---|---|---|---|
| **Monitor** | Low-cost kit leased (or software only, on the customer's OSNMA receiver), Kineis path, verdict, NIS2 report, signed log, business-hours support | **€500** | €100–155 | **69–80%** |
| **Protect** | Pro kit, own AIS and ADS-B, response plan, SIEM/SCADA feed, business-hours support | **€1,000** | €230–320 | **68–77%** |
| **24/7 Advising** | Protect + a support phone answered 24/7 by the founders in rotation; later an MSSP first line with our escalation | **€2,000** | €530–620 at 10 sites on this tier; €830–920 at 5 sites | **69–74%** at 10; **54–59%** at 5; 27–32% at 3 |
| Off-grid add-on | Solar and battery | +€50/mo or €750 one-off | €13/mo (€480 / 36) | – |

**Setup fee per site**

Our engineer costs ≈ €190 per day (€4,000 / 21 working days) [estimate].

| Case | Our cost [estimate] | Price | Margin |
|---|---|---|---|
| Monitor, Romania | ≈ €750–900: 1 technician-day ≈ €660 (BM CAT) + ½ day of remote commissioning | **€1,500** | 40–50% |
| Protect, Romania | ≈ €1,700–2,550: 2 technicians on an HV site ≈ €1,230–1,800 + 2.5–4 days of our engineer for the site profile and SIEM/SCADA hand-off | **€3,000** | 15–43% |
| Protect, Western EU | ≈ €3,000–4,300: [NTS](https://www.nts.eu/en/hourly-rates/) €140/h × 2 people + travel at €180 per hour driven + €200 per overnight stay | **€4,500** | 4–33% |

**Per voyage (cargo)**
- **€1,500 per voyage** for up to 5 boxes, installed by the surveyor. **+€500** if we install.
- Margin: ≈ 45% in the mid case; 4–58% across the cost range.
- €1,000 per voyage works only with duty-cycling and at most 3 boxes. Use it as the **pilot price**.

**Pilots**
- **Site pilot: €5,000 for 3 months**, Protect tier, installation included. The hardware stays ours. 50% is credited against year 1 if the customer converts. This is the top of P3's 3–5k range.
  - Cash out ≈ €5.5–6.6k: a new kit with AIS and ADS-B ≈ €3.3–3.7k, plus installation.
  - Economic cost ≈ €2.3–3.2k once the kit is redeployed.
- **Cargo pilot: 10 voyages at €1,000 = €10,000.** That is roughly break-even in the mid case (€8.2k).

**Break-even [estimate]**
- **Fixed costs ≈ €15,500/mo:**
  - team of 3 × €4,000 = €12,000 [I9, no source]
  - 15% on-call allowance: €1,800
  - platform data and hosting ≈ €600
  - tools and insurance base ≈ €100
  - travel, legal and accounting ≈ €1,000 [assumption, from I10]
- **Contribution per site**, without platform shares:
  - Monitor ≈ €420 (€500 − ~€80)
  - Protect ≈ €800 (€1,000 − ~€200)

| Mix | Sites to break even |
|---|---|
| All Protect | **≈ 20** |
| 50/50 Monitor and Protect | ≈ 25 |
| All Monitor | ≈ 37 |
| Today's 2-person team, all Protect (fixed ≈ €10.9k) | ≈ 14, but 2 people cannot carry a credible on-call rotation |

This matches business-design §5.4, which gives ≈ 19–20 sites at €1,000.

---

## 5. Against competitors

| Our price | Benchmark | Reading |
|---|---|---|
| Monitor, €500 (€6k/yr) | Ship-owner security budgets of $300–1,000/mo, ≈ €270–899 ([Maritime Executive, 8 Jun 2026](https://maritime-executive.com/index.php/article/op-ed-maritime-cybersecurity-is-a-financial-investment)) | **Inside the range** that budget holders already spend |
| Protect, €1,000 (€12k/yr) | Windward commercial plan: $29k per user per year, ≈ €26.1k ([AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-poyecpezfq2ee)). Windward's 2023 average contract was ≈ $67k/yr [estimate from the annual report] | **≈ 0.46× one Windward seat**, and ≈ 11% above the top of the owner budget range. Credible mid-market |
| 24/7 Advising, €2,000 | Generic SOC-as-a-service from €3,000/mo ([Opsio](https://opsiocloud.com/de/soc-security-services/)) | Below a generic SOC entry price, and it includes the GNSS expertise |
| Pro kit, ≈ €3k (ours to buy, leased to the customer) | GNSS monitors and time servers, one-off: Chronos CTL3520 $2,539 (L1 only, [NavtechGPS](https://www.navtechgps.com/ctl3520_handheld_directional_gps_jammer_detector_and_locator/)); Microchip S650 $4,867; Safran SecureSync $6.0–8.2k (resale, snippets) | In the same range, and ours comes with the service |
| Voyage, €1,500 | Pole Star single-vessel screen ≈ $250 [unverified]; Tive tracker $29 (2019); Globalstar SmartOne $11–30/mo | **Premium** (≈ 6–7× a screen). Justified only as signed evidence for the cargo owner or insurer, not as tracking |
| – | GPSPatron, PntGuard, Spirent and Safran BroadShield are all **quote-only** | No direct price comparison is possible. Ask GPSPatron and PntGuard for one quote each |

**Verdict:**
- **Sites:** cheaper than maritime intelligence platforms, and close to what owners already spend on security. This is credible.
- **Cargo:** premium, and it must be validated.

---

## 6. For the pitch

**Three sentences**
1. "A site costs €500 to €2,000 a month, depending on whether you want monitoring, an engineer on call or a 24/7 desk, plus a one-off setup of about €3,000."
2. "The sensor, satellite link and data cost us under €320 a month per site, so the price pays for people and response, not hardware."
3. "We break even at about 20 sites; a 3-month paid pilot costs €5,000, and half of it counts towards the first year."

**Q&A**
- **"Why €1,000 a month?"** "It is less than half of one seat on a maritime risk platform like Windward, which lists at $29,000 a year. And it includes the sensor, the satellite path and an engineer on call."
- **"Isn't the hardware expensive?"** "A professional kit costs us about €3,000, which is in line with a GNSS time server. We lease it inside the subscription over three years, so there is no capital spend for you."
- **"Can you really do 24/7?"** "Detection is automatic 24/7 from day one, and an engineer is on call. A staffed 24/7 desk runs through a partner security centre from €3,000 a month, and we bring it in-house once enough sites justify it."

---

## 7. Assumptions and risks

**Verified sources:**
- [verified] Septentrio mosaic-T dev kit: €1,195 excl. VAT.
- [verified] DigiKey: ZED-X20P €165.98; mosaic-X5 €554.81, 12-week lead time.
- [verified] Arribada SMD: €49.99 / €99.99 / €129.99. VAT is not stated, and certification needs the CLS IQ validation.
- [verified] GFW is non-commercial.
- [verified] AISHub allows commercial use with a contributing station.
- [verified] Datalastic €199/mo; VesselFinder credit packs; FR24 $90/mo; AeroAPI B2B minimum $1,000/mo.
- [verified] Hetzner, PagerDuty, BM CAT and NTS rates; Opsio from €3,000/mo.
- [verified] Windward $29k on AWS; the Marlink VP's budget quote of $300–1,000/mo.

**Assumptions:**
- [assumption] Team cost of €4,000 per person per month (I9) has no source. Break-even is very sensitive to it.
- [assumption] 36-month hardware life; 5–10% replaced per year; spares add 15%.
- [assumption] The Kineis price falls inside the €1–10 per device per month range.
  - The real tiers are quote-only.
  - The top published tier is 1 message per hour, with 19-byte messages, while our payload is 23 bytes. **This is the biggest open cost item.**
- [assumption] One AISHub key covers all our sites (1 request/min limit).
- [assumption] Datalastic's 20,000 credits cover about 10 sites.
- [assumption] On-call allowance of 10–20%.
- [assumption] The response time of the on-call engineer.
- [assumption] Voyage economics: 6 voyages per box per year, 2–5% loss, €100–300 to return the boxes. None of these has a source.
- [assumption] The surveyor installs the boxes at the customer's cost.

**Risks:**
- [assumption] **ATEX/IECEx** may apply to boxes in grain cargo areas. It is not priced and could change the box cost substantially.
- [assumption] **CE/RED + Kineis certification:** about €8–20k once, from consultancy ranges.
- [assumption] **HV-site installation:** a qualified installer may charge more than the machinery-service proxy we used.
- [assumption] **MSSP:** a generic SOC cannot judge GNSS events, so we remain the escalation.
- [assumption] **ADS-B dependency:** adsb.lol is a single source (its API repo is archived). The FR24 plan terms are not yet read.
- [assumption] **Dark-ship detection:** the Ai2 Skylight licence is unchecked, and our own Sentinel-1 detector is not built.
- [assumption] **Validation:** none of these prices has been tested with a buyer, and there are zero interviews so far. Start with the price reaction at 500 / 1,000 / 2,000.

**Quotes to request now:**
- Kineis connectivity
- GPSPatron
- PntGuard
- Kpler/ORBCOMM satellite AIS
- a Romanian MSSP
- an HV-qualified installer
- a Romanian professional indemnity premium

Related docs:
- [`business-design.md`](business-design.md)
- [`licensing.md`](licensing.md)