<!-- Research verificat (5 directii + verificare), 28.11.2026. Modelul: docs/pricing.md. -->


# hardware

# TrueSignal hardware BOM: one site kit and one cargo box (research 2026-11-28, checked 2026-11-28)

**How far to trust this.** On 2026-11-28 the checker opened these pages: the Septentrio shop (mosaic-go, mosaic-T), Arribada SMD, Notebookcheck (Raspberry Pi 5 MSRP), SparkFun (mosaic-X5 breakout), DigiKey IE (ZED-X20P-00B and mosaic-X5 410546), the RevPi shop and the ESA NAVISP Kinéis profile. **Two DigiKey prices in the first draft were wrong and are corrected below.** Every other price comes from search-engine snippets of distributor pages. Re-check those live before they go on a slide.

**Conventions.**
- Prices are in EUR excluding VAT, unless marked "incl. VAT" or "VAT n/s" (the page does not say).
- Exchange rates are **[estimate]** and not verified for Nov 2026: 1 USD ≈ 0.86 EUR, 1 GBP ≈ 1.15 EUR, 1 SGD ≈ 0.66 EUR.
- "Quote-only" means no public list price was found.
- No repo files were edited.

---

## 1. Which GNSS receivers do OSNMA and interference monitoring

| Receiver | Galileo OSNMA | Jamming / interference data | Bands | Source |
|---|---|---|---|---|
| **u-blox ZED-F9P** (HPG 1.50 / 1.51) | Yes, since HPG 1.50 (Jul 2024); HPG 1.51 fixed OSNMA bugs. Keys come from registering with the GSC (free) | UBX-MON-RF: jamming indicator (CW/narrow-band) and AGC. UBX-MON-SPAN: coarse spectrum | **L1/L2 only, no E5/E6** | [HPG 1.50 RN](https://content.u-blox.com/sites/default/files/documents/ZED-F9P_FW100HPG150_RN_UBXDOC-963802114-12826.pdf), [HPG 1.51 RN](https://content.u-blox.com/sites/default/files/documents/ZED-F9P-FW100HPG151_RN_UBXDOC-963802114-13110.pdf), [Holybro OSNMA](https://docs.holybro.com/gps-and-rtk-system/f9p-h-rtk-series/galileo-osnma-support), [PX4 MON-RF](https://docs.px4.io/main/en/msg_docs/SensorGnssRf.html) [unverified by checker] |
| **u-blox ZED-X20P** | Yes (product summary) | CW jamming detection and spoofing detection. Jammertest 2025 results are vendor-reported | All-band: L1/L2/L5/E6 | [X20P product summary](https://cdn.sparkfun.com/assets/d/2/e/e/1/ZED-X20P_ProductSummary_UBXDOC-304424225-18238.pdf), [u-blox Jammertest 2025](https://www.u-blox.com/en/blogs/tech/gnss-jamming-spoofing-detection-jammertest-2025-andoya) [unverified by checker] |
| u-blox ZED-F9T / NEO-F10T (timing) | F9T: TIM 2.24, firmware only through a u-blox FAE. F10T: TIM 3.02 (Mar 2025) | Same UBX-MON family | F9T L1/L2; F10T L1/L5 | [NEO-F10T update](https://www.u-blox.com/en/latest-update-for-neo-f10t), [ZED-F9T](https://www.u-blox.com/en/product/zed-f9t-module) [unverified by checker] |
| **Septentrio mosaic family** (X5, T, H) | Yes, the whole family (2022). Needs firmware ≥ 4.12.1; 4.14.4 handled the Dec 2023 OSNMA change | AIM+ interference mitigation and anti-spoofing. **Built-in spectrum analyser** | Multi-band incl. E5/E6 | [Satnews 2022](https://satnews.com/2022/04/19/osnma-anti-spoofing-security-incorporated-into-septentrios-gnss-receiver-modules/), [ROS driver](https://docs.ros.org/en/jazzy/p/septentrio_gnss_driver/), [Septentrio notice 2023-12](https://www.septentrio.com/sites/default/files/2023-12/Customer%20Notification%202023-12-01%20OSNMA%20Authentication%20change.pdf), [Septentrio APNT](https://www.septentrio.com/en/applications/other/assuredpnt) [unverified by checker] |
| NovAtel, Trimble, GPSPatron | Not researched in depth | GPSPatron GP-Probe has no public price | – | quote-only |

**What this means for the kits.**
- **Low-cost receiver: ZED-X20P.** It has OSNMA, all bands, CW jamming detection and spoofing flags. As a bare module it costs about 30% of a Septentrio mosaic-X5 bare module (€166 vs €555).
- **Professional receiver: Septentrio mosaic.** It adds a real spectrum analyser and AIM+, which give better evidence for an interference verdict.
- **Weakness of u-blox:** the jamming indicator covers CW (narrow-band) interference only, so broadband jammers are a gap.

---

## 2. GNSS receivers: prices

| Item | Price | Type | Source / date |
|---|---|---|---|
| ArduSimple simpleRTK4 Optimum board (ZED-X20P) | €225 (was €249), VAT n/s | list | [ArduSimple](https://www.ardusimple.com/product/simplertk4-optimum-zed-x20p), page banner 30/10/2026 (snippet). DigiKey lists the same board (AS-RTK4-X20P-L1256-NH) at about €293–321 (snippet) |
| ArduSimple simpleRTK4 starter kit (X20P + ANN-MB2 antenna) | €275 (was €299), VAT n/s | list | [ArduSimple](https://www.ardusimple.com/product/simplertk4-basic-starter-kit-zed-x20p/), banner 07/08/2026. **Checker got HTTP 403**; the figure is confirmed only by a search snippet, and older ArduSimple pages show €274 or €289 |
| SparkFun Flex module ZED-X20P | $274.95 (≈ €236) | list | [SparkFun](https://www.sparkfun.com/sparkpnt-gnss-flex-module-zed-x20p.html) (snippet) |
| **u-blox ZED-X20P-00B bare module** | **€165.98 at 1 pc; €135.61 at 250** (€204.16 incl. VAT); 529 in stock | list | [DigiKey IE](https://www.digikey.ie/en/products/detail/u-blox/ZED-X20P-00B/26735947), fetched 2026-11-28. *Corrected from €152.58 / €126.71* |
| ArduSimple simpleRTK2B basic kit (ZED-F9P + ANN-MB-00, L1/L2) | €156 (was €175) | list | [ArduSimple](https://www.ardusimple.com/?p=1708) (snippet) |
| Septentrio mosaic-go X5 evaluation kit (metal housing, USB-C, no antenna) | **€695 excl. VAT** | list | [Septentrio shop](https://shop.septentrio.com/en/shop/mosaic-go-gnss-module-receiver-evaluation-kit), fetched 2026-11-28 |
| Septentrio mosaic-T dev kit (triple-band + L-band magnetic antenna, carrier boards, cables, PSU) | **€1,195 excl. VAT** | list | [Septentrio shop](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna), fetched 2026-11-28 |
| Septentrio mosaic-X5 dev kit with antenna | €1,195 (VAT n/s on that listing) | list | same shop page |
| **Septentrio mosaic-X5 bare module (410546)** | **€554.81 at 1 pc** (€682.42 incl. VAT); 2,177 in stock; **12-week** standard lead time | list | [DigiKey IE](https://www.digikey.ie/en/products/detail/septentrio-inc/410546/28244912), fetched 2026-11-28. *Corrected from €481.77 and 18 weeks* |
| SparkFun Triband breakout mosaic-X5 | $719.95 (≈ €619); $611.96 at 100+; antenna not included (suggested antenna $169.95) | list | [SparkFun](https://www.sparkfun.com/sparkfun-triband-gnss-rtk-breakout-mosaic-x5.html), fetched 2026-11-28 |

The business plan's "€1,195 receiver kit" is confirmed. It is the mosaic-T dev kit, excluding VAT.

---

## 3. Antennas, cable, surge protection (all snippets, not opened by the checker)

| Item | Price | Type | Source / date |
|---|---|---|---|
| u-blox ANN-MB2-00 (L1/L2/L5/E6/L-band, magnetic, 5 m SMA) | 61 (currency not shown, likely €) | list | [ArduSimple](https://ardusimple.com/product/u-blox-gnss-tripleband-antenna-ann-mb2-00), [u-blox](https://www.u-blox.com/en/product/ann-mb2-antenna) |
| ArduSimple calibrated survey antenna IP67 (L1/L2/L5/E6, TNC) | 199 | list | [ArduSimple](https://www.ardusimple.com/product/calibrated-survey-gnss-multiband-antenna-ip67/), page 21/12/2024 (old) |
| Tallysman TW7972 (L1/L2/L5 + L-band, **no E6**) | S$532.44 (≈ €351) | list | [element14 SG](https://sg.element14.com/tallysman-wireless/33-7972-07/gnss-patch-antenna-1-557-1-606ghz/dp/3255491) |
| Septentrio PolaNt-x MF / Choke Ring | – | quote-only | [Navtech](https://www.navtechgps.com/?p=12891), [ixblue](https://ixblue.com/store/gnss-antenna-septentrio-polant-x-mf) |
| Cable, SMA–TNC 10 m (SparkFun CAB-21740) | $42.95 (≈ €37) | list | [SparkFun](https://www.sparkfun.com/reinforced-interface-cable-sma-male-to-tnc-male-10m.html) |
| LMR-400 15 m with N connectors | ~€80 | **[estimate]**, no source | – |
| Surge arrester L-com LCSP1039 (N f/f, DC pass, IP67) | $16.59 (≈ €14) | list | [L-com](https://www.l-com.com/surge-protector-type-n-f-f-in-out-rf-surge-protector-dc-3ghz-and-1ghz-3ghz-dc-pass-90w-ip67-gas-discharge-tube) |
| Furuno TVA-05V GNSS surge protector | – | quote-only; budget ~€80 **[estimate]** | [Mouser](https://www.mouser.bg/new/kaga-electronics/furuno-tva-05v-gnss-surge-protector/) |

The first draft said PolyPhaser IS-B50 parts are DC-blocking and cannot power an active antenna ([Newegg](https://www.newegg.com/p/2VH-02S3-00115)). That is **[unverified]**: check the datasheet before ruling the part out.

---

## 4. Compute and storage

| Item | Price | Type | Source / date |
|---|---|---|---|
| Raspberry Pi 5 MSRP: 4 GB / 8 GB | **$105 / $175** (were $85 / $125) | list (MSRP) | [Notebookcheck](https://www.notebookcheck.net/Raspberry-Pi-confirms-new-pricing-for-popular-single-board-computers.1264226.0.html), published 2026-04-01, updated 2026-10-05; fetched and confirmed |
| Raspberry Pi 5 4 GB | €88.30 incl. VAT | list | [Bürklin](https://www.buerklin.com/en/p/raspberry-pi/single-board-computer/raspberry-pi-5-4gb/64S4710), 2026-02 (snippet; this may predate the April rise) |
| Industrial microSD 64 GB or NVMe, case, RTC | ~€40 | **[estimate]** | – |
| Revolution Pi RevPi Connect 5 (CM5, DIN rail, 24 V) | **"as low as" €581** (a higher €691.39 also appears, likely the pre-discount price; VAT n/s; includes a RAM surcharge); €674–707 at DigiKey (snippet) | list | [RevPi shop](https://revolutionpi.com/shop/en/revpi-connect-5), fetched 2026-11-28; [DigiKey](https://www.digikey.fr/en/products/detail/kunbus-gmbh/PR100417/26266700) |
| Teltonika RUTX11 LTE router (optional) | €329.99 incl. VAT | list | [Bechtle AT](https://www.bechtle.com/at-en/shop/teltonika-rutx11-lte-cat6-iot-router--4445638--p) (snippet) |

---

## 5. Kineis module and antenna (hardware only)

| Item | Price | Type | Source / date |
|---|---|---|---|
| Kinéis KIM1 / KIM2 module / KIM2 shield | – | **quote-only** | [Ground Control KIM2](https://www.groundcontrol.com/product/kim2-module/), [CLS KIM1](https://telemetry.groupcls.com/argos-solutions/argos-products/modems/kim1-interface-board/), [Arduino lib](https://www.arduino.cc/reference/en/libraries/kim/) |
| Typical cost reference | "modems (15-30 euros)", airtime €1–5 per month per device | undated, indicative | [ESA NAVISP Kinéis profile](https://navisp.esa.int/actors-involved/details/300/show), fetched and confirmed; the page carries no date |
| Arribada SMD Module (STM32WL55 + GR5504 PA, up to 26 dBm, 20×20 mm, needs a power supply) | €49.99, VAT n/s | list | [Arribada](https://arribada.org/arribada-smd/), fetched 2026-11-28 |
| Arribada SMD Standalone (30×30 mm, embedded ESP32, GPIO broken out) | €99.99, VAT n/s | list | same |
| Arribada SMD Wing (module for a Feather board; board, battery and antenna not included) | €99.99, VAT n/s | list | same |
| Arribada SMD Full Kit (SMD Wing + pre-programmed Adafruit nRF52840 Feather; called "The fully certified kit") | €129.99, VAT n/s | list | same |
| SparkFun ARGOS 401 MHz wire antenna (3 dBi, u.FL) | $14.95 (≈ €13); €14.57 incl. VAT at Robot-Italy | list | [SparkFun](https://www.sparkfun.com/argos-omnidirectional-antenna-401mhz.html), [Robot-Italy](https://robot-italy.com/en/products/wrl-17523-argos-omnidirectional-antenna-401mhz) (snippets) |
| Taoglas I-Bar 400–470 MHz | €28.01 | list | [Farnell NL](https://nl.farnell.com/en-NL/taoglas/isa-01-a-301111/i-bar-antenna-400-470mhz/dp/2919800) (snippet) |
| Outdoor UHF 400 MHz N whip | €60–120 | **[estimate]** | – |

**Certification.**
- The Arribada page calls the module "pre-certified" by CLS for all Kinéis modulations (LDA2, VLDA4, LDK). The certification holds only once the integrator sends IQ records to CLS (via EMULSAT and an ADALM-PLUTO) so CLS can confirm the power amplifier runs correctly. The page lists no antenna with any product.
- Treating this IQ validation as a **one-time cost per design rather than per unit is an [estimate]**. The page does not say.

---

## 6. Enclosure, power, solar, cargo parts (all snippets, not opened by the checker)

| Item | Price | Source |
|---|---|---|
| Fibox PC 162509 IP66/67, 250×160×90 | €62.25 | [RS IE](https://ie.rs-online.com/web/p/general-purpose-enclosures/2190060) |
| Fibox PCT 162513 shielded, 250×160×125 | €85.21 | [RS IE](https://ie.rs-online.com/web/p/general-purpose-enclosures/2207326) |
| Fibox IP67, 200×120×75 (cargo) | €50.46 | [RS IE](https://ie.rs-online.com/web/p/general-purpose-enclosures/2190076) |
| Mean Well HDR-30-12 | €12.78 | [DigiKey](https://www.digikey.ie/en/products/detail/mean-well-usa-inc/HDR-30-12/7703797) |
| Victron SmartSolar MPPT 75/10 | €56.85 (€69.93 incl. VAT) | [Atria Europe](https://www.atria-europe.com/mppt-solar-controller-victron-energy-smartsolar-75-10/) |
| Solar panel 50 W 12 V (Seeit) | €99.90 | [RS IE](https://ie.rs-online.com/web/p/solar-panels/2651103) |
| Victron Lithium SuperPack 12.8 V 20 Ah | €169.66 | [voltimax.de](https://voltimax.de/en/Victron-Lithium-SuperPack-12.8V-20Ah-LiFePO4-battery/VLS20) |
| Saft LS33600 D cell (3.6 V, 17 Ah) | €41.83 at 1; €31.63 at 10+ | [Farnell PT](https://pt.farnell.com/en-PT/saft/ls33600-flc/battery-d-3-6v-17ah/dp/4558531) |
| Standex-Meder IP67 stainless reed switch | £12.01 (≈ €14) | [RS UK](https://uk.rs-online.com/web/p/reed-switches/2858437) |
| RS PRO IP67 reed sensor | £2.99 (≈ €3.4) | [RS UK](https://uk.rs-online.com/web/p/magnetic-proximity-switches/2892099) |
| Glands, DIN rail, mast bracket, vent, seals | €40–80 **[estimate]** | – |

---

## 7. Bill of materials per variant

### A. Site kit, low-cost (mains power and a LAN)

| Component | Model | € |
|---|---|---|
| GNSS receiver + all-band antenna | ArduSimple simpleRTK4 starter kit (snippet price) | 275 |
| Extension cable 10 m | SparkFun SMA–TNC 10 m | 37 |
| Surge arrester + adapters | L-com LCSP1039 + adapters (~€10 **[estimate]**) | 24 |
| Compute | Raspberry Pi 5 4 GB | 88 |
| Storage, case, RTC | **[estimate]** | 40 |
| Kineis transmitter | Arribada SMD Standalone (certified only after the CLS IQ validation) | 100 |
| Kineis antenna | SparkFun ARGOS 401 MHz | 13 |
| Enclosure | Fibox PC 162509 | 62 |
| PSU + 12→5 V 5 A buck | HDR-30-12 + buck (~€15 **[estimate]**) | 28 |
| Glands, DIN rail, mount | **[estimate]** | 40 |
| **Parts total** | | **≈ €710** |
| Assembly, configuration, 48 h burn-in, Kineis test | 3–4 h at €40–50/h (**[estimate]**; the rate is assumed, not sourced) | 150–200 |
| **Unit cost** | | **≈ €860–910** |

### B. Site kit, professional (wind or energy substation, port terminal)

| Component | Model | € |
|---|---|---|
| GNSS receiver (timing, OSNMA, AIM+, spectrum) | Septentrio mosaic-T dev kit (verified €1,195 excl. VAT) | 1,195 |
| Fixed IP67 multi-band antenna incl. E6 | ArduSimple calibrated survey antenna | 199 |
| Low-loss cable 15 m | LMR-400 (**[estimate]**) | 80 |
| GNSS surge protector | Furuno TVA-05V or equivalent (**[estimate]**) | 80 |
| Industrial compute | RevPi Connect 5 ("as low as" €581, VAT n/s) | 581 |
| Kineis transmitter | Arribada SMD Standalone, standing in for KIM2 (quote-only) | 100 |
| Kineis outdoor antenna | UHF 400 MHz whip (**[estimate]**) | 90 |
| Enclosure | Fibox PCT 162513 | 85 |
| PSU and DIN-rail buffer/UPS | HDR-30 class (€13) + buffer (~€80 **[estimate]**) | 93 |
| Glands, mast bracket, grounding | **[estimate]** | 80 |
| **Parts total** | | **≈ €2,580** |
| Optional LTE backhaul | Teltonika RUTX11 | +330 |
| Assembly, RF/OSNMA acceptance, 72 h burn-in | 6–8 h at €40–50/h (**[estimate]**) | 250–400 |
| **Unit cost** | | **≈ €2,850–3,000 (≈ €3,200–3,300 with LTE)** |

**Volume note [estimate].** The bare mosaic-X5 module costs **€554.81** at DigiKey, against €1,195 for the kit. That is €640 less on the receiver line. After our own carrier board, the net saving is roughly **€400–550 per unit**. Getting there needs a board design (NRE, not costed). The module is in stock, with a 12-week standard lead time.

### C. Off-grid add-on (remote site, either variant)

| Component | € |
|---|---|
| Victron SmartSolar MPPT 75/10 | 57 |
| 2× 50 W panel | 200 |
| Victron LiFePO4 12.8 V 20 Ah | 170 |
| Frame and mount (**[estimate]**) | 50 |
| **Add-on total** | **≈ €480** |

**Sizing [estimate].**
- The Raspberry Pi 5 plus GNSS draws about 3.5 W, which is about 84 Wh per day.
- The 20 Ah pack stores about 256 Wh, which is about 3 days of autonomy.
- A Romanian winter gives 1–1.5 peak-sun hours, so one 50 W panel yields only 50–75 Wh per day. That is why the add-on uses two panels.
- The professional variant's RevPi draws more, so plan for a 40 Ah pack there.

### D. Cargo box, per voyage (battery, sealed, on the hatch cover)

**Choice of receiver.**
- The ZED-X20P is the realistic multi-band OSNMA receiver for a battery box. It draws about 55–60 mA at 3.0 V, roughly 0.18 W ([product summary](https://cdn.sparkfun.com/assets/d/2/e/e/1/ZED-X20P_ProductSummary_UBXDOC-304424225-18238.pdf), [unverified by checker]).
- The mosaic-X5 draws about 0.6 W ([UST](https://www.unmannedsystemstechnology.com/company/septentrio/mosaic-x5/), [unverified by checker]).

**Energy over a 30-day voyage [estimate].**
- Running the X20P continuously uses about 4.3 Wh per day, so about 130 Wh per voyage.
- One LS33600 cell holds about 61 Wh, so continuous running needs 3 cells.
- Duty-cycling cuts this sharply. Each on-period must last long enough for the receiver to collect OSNMA keys, which takes minutes.

| Component | Low-cost € | Professional € |
|---|---|---|
| GNSS module (OSNMA, all-band) | ZED-X20P-00B, **166** | same, **166** |
| Own carrier PCB, assembled (**[estimate]**) | 60 | 80 (conformal coating) |
| MCU + Kineis | Arribada SMD Full Kit (nRF52840 Feather + SMD Wing), 130 | KIM2 or STM32WL design (quote-only), budget 130 (**[estimate]**) |
| GNSS antenna (magnetic) | ANN-MB2, 61 | same, 61 |
| Kineis antenna | SparkFun ARGOS, 13 | Taoglas I-Bar, 28 |
| Batteries | 3× LS33600, ≈ 110 | 6× LS33600 (≈ 60 days continuous), ≈ 200 |
| Hatch contact | Standex-Meder reed, 14 | + accelerometer (**[estimate]** €5), 19 |
| Tamper switch | RS PRO reed, 3 | reed + light sensor (**[estimate]**), 8 |
| Enclosure | Fibox 200×120×75, 50 | IP68 aluminium or stainless (**[estimate]**), 120 |
| Magnets, straps, vent, desiccant, seals (**[estimate]**) | 40 | 60 |
| **Parts total** | **≈ €650** | **≈ €875** |
| Assembly, sealing, test (**[estimate]** 2–3 h) | 100–150 | 150–200 |
| **Unit cost** | **≈ €750–800** | **≈ €1,025–1,075** |

**Batteries.** The Li-SOCl2 cells are consumed on every voyage, at about €95–200 each time. The box itself is reusable.

**Unpriced risk: ATEX approval for grain cargo.** Grain dust can make the hold area an ATEX/IECEx zone. If the box needs that certification, cost and lead time rise substantially. Not verified.

---

## 8. Summary for the pitch

| Kit | Parts | With assembly/test |
|---|---|---|
| Site, low-cost (X20P + Raspberry Pi 5) | ≈ €710 | **≈ €0.9k** |
| Site, professional (mosaic-T + RevPi) | ≈ €2.6k | **≈ €2.9–3.0k** (≈ €3.3k with LTE) |
| Off-grid add-on | ≈ €0.5k | – |
| Cargo box, low-cost / professional | ≈ €650 / €875 | **≈ €0.8k / €1.05k**, plus ≈ €95–200 of batteries per voyage |

**Open gaps.**
- **Kineis:** the KIM1/KIM2 price is quote-only, so the Arribada SMD (€50–130, VAT n/s) is the priced stand-in. Airtime is excluded from this BOM; the only reference is the undated ESA NAVISP figure of €1–5 per month per device.
- **Quote-only parts:** Septentrio PolaNt antennas and professional surge protectors.
- **Estimates:** all labour, cable and mounting lines.
- **Snippet-only prices:** ArduSimple (the page returned 403 to the checker), RS, Farnell, element14 and others.
- **Not in this BOM:** installation labour and travel, OSNMA key registration (free with the GSC), and NRE (carrier PCB, CLS IQ validation).

---

**Checked (2026-11-28):**
- **Septentrio mosaic-T dev kit:** €1,195 excl. VAT, contents as listed. Confirmed. The same page confirms the mosaic-X5 dev kit at €1,195 (VAT not stated).
- **Septentrio mosaic-go X5:** €695 excl. VAT, no antenna. Confirmed.
- **DigiKey ZED-X20P-00B:** **wrong in the draft.** Corrected to €165.98 at 1 pc and €135.61 at 250 (was €152.58 / €126.71). The BOM D lines and totals are updated.
- **DigiKey mosaic-X5 410546:** **wrong in the draft.** Corrected to €554.81 with a 12-week lead time (was €481.77 and 18 weeks). The volume note is updated.
- **Arribada SMD:** the €49.99 / €99.99 / €129.99 prices are confirmed; VAT not stated. Corrected the product descriptions: the Standalone has an embedded ESP32, the Full Kit is an nRF52840 Feather plus the SMD Wing, and certification depends on the CLS IQ validation. "One-time per design" is now marked [estimate].
- **Notebookcheck Raspberry Pi 5:** $105 / $175, published 2026-04-01 and updated 2026-10-05. Confirmed.
- **SparkFun mosaic-X5 breakout:** $719.95, no antenna. Confirmed.
- **RevPi Connect 5:** €581 is an "as low as" price, VAT not stated, with a €691.39 figure also shown. Wording added.
- **ESA NAVISP:** "modems (15-30 euros)" and €1–5 per month per device airtime, undated. Confirmed.
- **ArduSimple starter kit:** the fetch returned HTTP 403. €275 rests on a search snippet only; other ArduSimple pages show €274 or €289.
- **Not opened by the checker:** the u-blox and Septentrio technical claims and all snippet prices in sections 3 and 6 are left as reported. The PolyPhaser DC-blocking claim is now marked [unverified].

# connectivity

# Connectivity costs for the TrueSignal field box (research 28 Nov 2026, checked 28 Nov 2026)

Exchange rate used: ECB reference rate **1 EUR = 1.0957 USD** (27 Nov 2026), [ECB](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html). USD prices exclude tax unless stated.

Load assumptions for the [estimate] rows:
- One signed message is **23 bytes** (the payload in our repo).
- A month is 30 days, and 1 KB = 1,000 bytes.
- 24 msg/day = 720 msg = 16.6 KB; 100/day = 3,000 msg = 69 KB; 300/day = 9,000 msg = 207 KB.

## 1. Provider table (prices as found)

| Provider | Plan | Price | Messages / data | Latency | Type | Source, date read |
|---|---|---|---|---|---|---|
| **Kineis** | airtime | **EUR 1–5 /device/month** | not stated | — | third-party figure, page undated | [ESA NAVISP profile](https://navisp.esa.int/actors-involved/details/300/show), 28.11.2026 |
| Kineis | airtime (older) | EUR 1–10 /device/month; KIM module about EUR 30 (volume discounts) | at least 1 min between messages (fair-use rule) | average revisit 1.5 h with 8 satellites; 15 min planned for the new constellation | blog, 14 Jun 2021 | [disk91](https://www.disk91.com/2021/technology/internet-of-things-technology/satellites-iot-is-now-ready-for-use-with-kineis/) |
| Kineis | service tiers | **no public price, quote only** | Daily 1/day, Regular 6/day, High refresh 1/hour (High refresh was "planned for 2024"). Standard message **19 bytes**; the Kineis connectivity page says "about 20 bytes". **No source found for a "96 msg/day" cap: [unverified]** | "less than 15 minutes" ([Kineis](https://kineis.com/en/connectivity/)) | official help page, behind a login (I could only read the search snippet), last updated 26 Apr 2024. The 19-byte figure is also in the KIM2 manual (hosted by a third party) | [Kineis help: data uplink](https://kineis.helpjuice.com/services-overview/data-uplink), [KIM2 manual](https://manuals.plus/kin-is/kim2-telemetry-module-manual) |
| Kineis | modem | EUR 15–30 | — | — | third-party figure | [NAVISP](https://navisp.esa.int/actors-involved/details/300/show) |
| **Iridium SBD** (RockBLOCK, prepaid) | line rental + credits | **USD 17/month** line rental. Credits from USD 0.20 each (50 for $10) down to USD 0.0825 each (10,000 for $825) | 1 credit = 50 bytes or part of it, so 1 credit per message for us. A mailbox check with no messages waiting also costs 1 credit | not stated | list price | [Ground Control SBD plans](https://www.groundcontrol.com/products/iridium/short-burst-data-range/short-burst-data-plans/), page undated, read 28.11.2026 |
| Iridium SBD (12-month contract) | Low / Mid / High | **USD 15.75 / 36.75 / 147** per month; activation $26.25–31.50 | 5 KB / 25 KB / 250 KB included. Overage $3.15 / $1.68 / $0.79 per 1,000 bytes. Minimum 10 bytes per message. Pooling costs $2.63/month | — | list price | same page |
| **Iridium IMT** (RockBLOCK 9704, post-paid) | example plans | **USD 17 / 25 / 34 / 42 / 50** per month | 0 / 50 KB / 250 KB / 500 KB / 1 MB included. Overage $0.50/KB (0 and 50 KB plans) or $0.30/KB (the others). 3-month commitment. Billed in 1-byte steps, but with a **minimum of 25 or 75 bytes per session, depending on the plan** (the page does not say which plan has which minimum) | — | list price ("example plans"); prices can change with 30 days' notice | [Ground Control IMT](https://groundcontrol.com/products/iridium-messaging-transport-imt-pricing/), undated, read 28.11.2026 |
| Iridium IMT, prepaid | data packs | USD 15/month access fee + 64 KB for $29 … 8 MB for $2,375; data expires after 12 months | 25-byte minimum per session | — | list price | same page |
| Iridium hardware | RockBLOCK 9704 SMA | **USD 279.95** (SparkFun). The 9704 patch ($299), 9603 ($302) and RockBLOCK Plus 9704 ($479) prices are **[unverified]** (store returned an error) | — | — | list price | [SparkFun](https://www.sparkfun.com/rockblock-9704-sma.html), 28.11.2026 |
| **Astrocast** | Plan1 … Plan60 | **USD 1.30** (1 KB), 2.40 (5 KB), 3.50 (15 KB), 6 (30 KB), 11 (60 KB) per device per month; "no activation fee" | up to 160 bytes of payload per uplink message (+8-byte optional geolocation) | "influenced by your geo-location" | list price, but the FAQ says **minimum contracts are 3 to 5 years** | [Astrocast offer page](https://www.astrocast.com/event-portfolio-service-forms), [FAQ](https://astrocast.com/faqs), 28.11.2026 |
| Astrocast hardware | Astronode S / S+ | USD 49 / 79 **[unverified]** (not re-checked) | — | — | list price | [Astrocast](https://www.astrocast.com/products/astronode-s) |
| **Myriota** UltraLite | per-device plan | from USD 0.99/month (not re-checked) | 20–1,500 bytes per message; messages per day not stated | "varies by location" | "from" price; plan by quote | [Myriota FAQ](https://myriota.com/faqs/) |
| Myriota HyperPulse (5G NTN, hybrid) | hybrid plans | from USD 0.99/month (not re-checked) | — | — | not offered in Europe (no EU country in the July 2026 list) | [SatNews, 1 Jul 2026](https://satnews.com/2026/07/01/myriota-unveils-hybrid-5g-satellite-and-cellular-iot-network-subscriptions/) |
| **Sateliot** (5G NB-IoT from LEO) | wholesale through mobile operators | "~USD 1/device/month" (marketing claim); USD 1.40–4.00 extra (2023 projection), not re-checked | small payloads | store-and-forward; delay not stated | **no public price list** | [GSMA](https://www.gsma.com/get-involved/gsma-membership/gsma_resources/sateliot-to-launch-first-ever-satellite-under-5g-standard-to-democratize-iot/), [flespi, 28 Mar 2023](https://flespi.com/blog/seamless-cellular-satellite-connectivity-is-coming-to-earth) |
| **Deutsche Telekom + Skylo** (NB-NTN over GEO satellites) | IoT Business LPWA add-on | **EUR 0.90 per KB** over satellite, billed on use; "from EUR 2.70 for one year"; 6.5 MB per SIM per month over cellular, in Europe | billed on use | GEO; the article gives no coverage map | published tariff, **29 Feb 2024** | [TelecomTV, 29 Feb 2024](https://www.telecomtv.com/content/access-evolution/deutsche-telekom-unveils-tariffs-for-satellite-connectivity-in-the-internet-of-things-49783/) |
| DT multi-orbit (Skylo GEO + Sateliot / OQ LEO; Iridium NTN Direct planned for H2 2026) | roaming | "usage-based", no figures (not re-checked) | — | — | quote only | [Telekom, Feb 2026](https://www.telekom.com/en/newsroom/latest-updates/media-information/2026/2/deutsche-telekom-launches-worlds-first-multi-orbit-iot-roaming), [DT IoT](https://iot.telekom.com/en/iot-connectivity/satellite-iot) |
| **Lacuna Space** (LoRa direct to satellite) | wholesale | **no public price** | — | — | partners and resellers only | [IoT M2M Council](https://iotm2mcouncil.org/iot-library/news/iot-newsdesk/lacuna-invites-partners-to-join-d2d-lora-constellation/) |
| **EchoStar Mobile** (LoRa over the EchoStar XXI GEO satellite, pan-European) | wholesale | **no public price**; nothing found under the name "Lyra" | — | GEO | partners and resellers only | [Mobile Europe](https://www.mobileeurope.co.uk/european-iot-providers-choose-echostar-for-satellite-connectivity/) |
| **Cellular, 1NCE** (LTE-M / NB-IoT / 2G / 4G) | Lifetime Flat | **EUR 12 once, for 10 years**. SIM costs EUR 1 / 2 / 2.50. Top-up EUR 10 for 500 MB + 250 SMS. Another 10 years costs EUR 12 | 500 MB + 250 SMS over the 10 years, up to 1 Mbit/s | seconds | list price | [1NCE pricing](https://www.1nce.com/en-eu/1nce-connect/pricing), 28.11.2026 |
| **Hybrid satellite + cellular**, Iridium (RockFLEET / RockAIR) | add-on | **+USD 13/month** on top of the USD 23 line rental | — | — | list price | [Ground Control SBD plans](https://www.groundcontrol.com/products/iridium/short-burst-data-range/short-burst-data-plans/) |
| Hybrid, Iridium 9604 module (SBD + LTE-M + GNSS) | module | price not found | — | — | on sale since June 2026 (not re-checked) | [Barchart / Iridium PR](https://www.barchart.com/story/news/2599503/iridium-s-nextgeneration-hybrid-iot-module-and-development-kit-are-now-commercially-available) |

## 2. Monthly cost per device for our load [estimate]

Method: list price × the load assumptions at the top, using the cheapest listed plan. Results are rounded and converted to EUR at 1.0957.

| Option | 24/day (16.6 KB) | 100/day (69 KB) | 300/day (207 KB) | Notes |
|---|---|---|---|---|
| **Kineis** | **EUR 1–10** (NAVISP / disk91 range), and only on the High refresh tier (1/hour, the top published tier) | **not possible on the published tiers** | not possible | The standard message is 19 bytes and our payload is 23 bytes. Split into 2 messages, an hourly heartbeat becomes 48 messages/day, which is above the hourly tier. So we either cut the payload to 19 bytes or get a different tier in the quote. **Ask Kineis.** |
| Iridium SBD, contract | Mid plan $36.75 ≈ **EUR 34** | Mid plan + overage ≈ $110.7 ≈ **EUR 101** | High plan $147 ≈ **EUR 134** | billed on payload bytes, with a 10-byte minimum per message; +$2.63/month if devices share a pool |
| Iridium SBD, prepaid RockBLOCK | $17 + 720 × $0.0825 ≈ $76 ≈ **EUR 70** | ≈ $264 ≈ **EUR 241** | ≈ $760 ≈ **EUR 693** | 1 credit per message; empty mailbox checks cost extra |
| **Iridium IMT** (9704) | 50 KB plan, $25–27 ≈ **EUR 23–25** | 250 KB plan, $34 ≈ **EUR 31** | $34–50 ≈ **EUR 31–46** | **Cheapest Iridium option.** Each session is billed at least 25 or 75 bytes, so 720 / 3,000 / 9,000 sessions come to 18–54 KB / 75–225 KB / 225–675 KB. The 75-byte case at 300/day needs the 1 MB plan ($50). |
| Astrocast | Plan30, $6 ≈ **EUR 5.5** | above the top listed plan (60 KB, $11): quote only | quote only | 3–5 year contract. The company went through restructuring in 2025 ([WISeKey PR, 25 Jun 2025](https://www.gurufocus.com/news/2944202/wisesat-signs-a-service-agreement-with-astrocast-to-allow-access-to-astrocasts-operational-satellite-constellation-wkey-stock-news), not re-checked) |
| DT / Skylo NB-NTN | 16.6 × EUR 0.90 ≈ **EUR 15** | ≈ **EUR 62** | ≈ **EUR 186** | lower bound only, because radio and IP overhead are probably billed too; 2024 tariff |
| Cellular, 1NCE | **~EUR 0.10** | **~EUR 0.10–0.20** | **~EUR 0.20–1** | EUR 12 spread over 120 months. If each message costs ~1 KB with TLS/MQTT overhead [estimate], 300/day ≈ 9 MB/month, so the 500 MB lasts ~4.6 years; after that it is EUR 10 per top-up |

Takeaway: the published Kineis tiers stop at **1 message per hour (24/day)**, and a 19-byte message is smaller than our 23-byte payload. Kineis therefore fits alarms plus a sparse heartbeat. At 100–300 messages per day, our options are cellular (almost free) or Iridium IMT (~EUR 31–46/month).

## 3. Coverage over the Black Sea and delivery time

| Network | Black Sea (open sea, bulk carrier) | Delivery time | Source / status |
|---|---|---|---|
| Kineis (25 LEO satellites, 5 planes, 650 km) | aimed at areas "outside of terrestrial zone of coverage". The satellite count, the planes and the "visible ~45% of the time" figure are **[unverified]** (search snippets only; the Kineis page gives no count) | "less than 15 minutes" (Kineis); 15 min average revisit was the design target in 2021 (disk91) | [Kineis](https://kineis.com/en/connectivity/), [disk91](https://www.disk91.com/2021/technology/internet-of-things-technology/satellites-iot-is-now-ready-for-use-with-kineis/), [KeepTrack](https://keeptrack.space/satellite-of-the-day/sotd-2026-08-03) |
| Iridium | global, oceans included | typically seconds to a minute | **general knowledge; I found no source for it today** |
| Astrocast (18 commercial LEO satellites) | global LEO service, "especially over areas that are not covered by terrestrial coverage" | not stated (depends on location) | [Astrocast FAQ](https://astrocast.com/faqs) |
| Skylo GEO (DT, Vodafone) | "Europe"; the Black Sea is not named | GEO, near real time | [DT IoT](https://iot.telekom.com/en/iot-connectivity/satellite-iot) |
| EchoStar XXI | pan-European; Black Sea not confirmed | GEO | [Mobile Europe](https://www.mobileeurope.co.uk/european-iot-providers-choose-echostar-for-satellite-connectivity/) |
| Myriota HyperPulse | not offered in Europe | — | [SatNews, 1 Jul 2026](https://satnews.com/2026/07/01/myriota-unveils-hybrid-5g-satellite-and-cellular-iot-network-subscriptions/) |
| Cellular LTE-M / NB-IoT | land sites and the coastal strip only; **no coverage mid-sea** [estimate, not verified] | seconds | — |

Jamming (an argument for the pitch, **a hypothesis, not verified**):
- Kineis transmits around 400 MHz, far from the GNSS L1 band (1575 MHz).
- Iridium uses 1616–1626 MHz, close to L1, so a broadband L-band jammer could disturb it too.
- That makes Kineis the more independent path in a jammed area.
- I found no public report of Iridium being jammed in the Black Sea.

## 4. Recommendation: what to put in the price

| Product | Primary path | Independent path | Connectivity in the price [estimate] |
|---|---|---|---|
| **Site** (wind farm substation, port terminal) | cellular LTE-M (1NCE, ~EUR 0.10/month), up to 300 messages per day | **Kineis** for alerts plus a heartbeat of **at most one per hour (≤24/day, top published tier)**, in 19-byte messages | **EUR 5–10 /site/month**: Kineis at the top of the EUR 1–10 range, plus cellular. With a buffer, **EUR 15/month** until we have a Kineis quote |
| **Voyage** (box on a hatch, ~25–30 days at sea) | **Kineis** (alarm at the next satellite pass, hourly heartbeat) | Iridium IMT as an option, if we want a higher rate or delivery in seconds | **EUR 10** per voyage with Kineis only. **EUR 40–55** with Iridium IMT ($34–50/month + Kineis). IMT has a 3-month commitment, so in practice this means a leased box that rotates across voyages |
| Hardware per box (connectivity part only) | Kineis module EUR 15–30 (NAVISP); cellular modem [not researched] | RockBLOCK 9704 SMA USD 279.95 ≈ EUR 255 (optional) | — |

**For the pitch: "connectivity ≈ EUR 10–15 per site per month".** That is ~1–1.5% of the EUR 1,000 per site per month price, so connectivity is not a cost risk. The one real open point is the **Kineis quote**: the price per tier, whether the High refresh tier is available, and 19 vs 23 bytes. If Kineis turns out expensive, Iridium IMT is the fallback with a public price, at ~EUR 31–46/month.

**Open items:**
1. A written Kineis quote: price per tier, whether High refresh is available, and the message size. The help pages need a login. The "96/day" cap was not found in any source.
2. Which Iridium IMT plans have the 25-byte minimum per session and which have the 75-byte one.
3. A new Skylo / DT tariff for 2026.
4. Cellular coverage offshore at Constanța.

**Checked:**
- **ECB rate:** 1.0957 on 27 Nov 2026 is correct.
- **Ground Control SBD page:** all figures are correct. Line rental $17, credit bundles, 50 bytes per credit, contract plans, 10-byte minimum, $2.63 pooling, +$13 hybrid add-on on $23. I added two things: an empty mailbox check costs a credit, and the activation fees.
- **Ground Control IMT page:** prices correct. **Corrected:** there is a 25- or 75-byte minimum per session (the report had said there was no minimum). The IMT costs in sections 2 and 4 are recalculated. I added the prepaid IMT packs.
- **TelecomTV (DT/Skylo):** EUR 0.90/KB, "from EUR 2.70 for one year" and 6.5 MB per SIM per month are correct; the article is dated 29 Feb 2024.
- **1NCE pricing:** correct. I added the exact SIM prices and the 10-year extension.
- **NAVISP:** correct. Airtime EUR 1–5 per device per month, modems EUR 15–30; the page is undated.
- **disk91 (14 Jun 2021):** correct. I added "with volume discounts" and stated plainly that the 15-minute revisit was a future target.
- **Astrocast offer page and FAQ:** plan prices, the 160-byte message, 3–5 year contracts and the 18 satellites are all correct. The contract length comes from the FAQ, not the offer page.
- **Kineis connectivity page:** "less than 15 minutes" is correct. The page gives no satellite count and says messages are "about 20 bytes".
- **Kineis help page:** login wall. **Corrected:** I found no source for the "max 96 msg/day" cap, so it is marked [unverified]. The snippet only shows tiers up to 1 per hour. The Kineis rows in sections 2–4 are recalculated on that basis.
- **SparkFun:** the RockBLOCK 9704 SMA is $279.95. The Ground Control store returned HTTP 429, so the other hardware prices are [unverified].
- **Not re-checked:** Myriota, Sateliot, Lacuna, EchoStar, the DT 2026 multi-orbit offer, Iridium 9604, the Astronode price and the WISeKey PR.

# data

# TrueSignal: data sources, licences and costs to put in the service price (checked version)

All prices were checked on **28 Nov 2026**. **Read** means a vendor page was opened that day. **Snippet** means the number comes from a search result whose page was not opened, so it is weaker evidence. USD prices are left in USD with no FX conversion. Prices exclude VAT unless marked. **[estimate]** means the number was worked out by us, and the working is shown. **[unverified]** means the checker could not confirm it on the cited page. No repo file was edited.

## 1. Source table

### A. AIS vessel positions (to replace GFW)
| Need | Option | Free/paid | Price | Commercial licence | Source (date 28.11.2026) |
|---|---|---|---|---|---|
| AIS near a site | **Datalastic** (self-serve) | paid, **list price** | **Data Feed plans:** Starter **€199/mo** (20,000 credits), Growth **€569/mo** (80,000), Developer Pro **€679/mo** (unlimited). Each starts with a 14-day trial (€9, €19 or €45). **All Data plans** (Data Feed plus an add-on bundle that includes "SAT-E Satellite Estimator"): **€599, €849 or €949/mo**. Annual billing is 10% off. Credits: 1 per basic position call, 3 per Pro call, about 5 per historical call. Bulk and historical cost scales with the number of vessels or days. Failed and empty calls are not charged. The "600 calls/min" limit for Developer Pro is not on the pricing page **[unverified]**. The page names SAT-E but does not describe it. "Only an estimated position" is read from the name, so treat it as **[unverified]** | yes (commercial API, self-serve) | https://datalastic.com/pricing/ (read in a browser; prices load through JavaScript) |
| AIS near a site | **VesselFinder** Vessel Positions API | paid, **list price** (EUR, excl. VAT) | Credit packs: 5,000 for **€175**, 10,000 for **€330**, 20,000 for **€625**, 50,000 for **€1,470**. 1 credit per AIS record, 2 per master record. Credits last 12 months, and each purchase resets the expiry of the whole balance. **Terrestrial network only** ("coastal waters, ports and principal shipping lanes") | commercial API. Fleet and area subscriptions are quote-only | https://www.vesselfinder.com/vessel-positions-api (read) |
| AIS, global incl. satellite | **Kpler (MarineTraffic + Spire Maritime)** | paid, **quote-only** | no public price. The page only offers "Request a demo" | by contract | https://www.kpler.com/product/maritime/data-services (not re-checked). The Spire Maritime acquisition closed on 25.04.2025: https://kpler.com/blog/kpler-completes-acquisition-of-spire-maritime-strengthening-maritime-intelligence-capabilities (snippet) |
| Satellite AIS | **Spire Maritime** (now Kpler) | paid, **quote-only** | "Contact us directly for custom pricing" | by contract | https://spire.com/plans/ (not re-checked) |
| Satellite AIS | **ORBCOMM** / **exactEarth** (exactEarth is now part of Spire, so Kpler) | paid, **quote-only** | no public price (G2 and TrustRadius both list none) | by contract | https://www.g2.com/products/orbcomm/pricing (snippet) |
| AIS near a site | **AISHub** | **free** if we contribute our own station | €0. The API key is only for a "good station": ≥10 vessels, ≥90% uptime, ≤60 s downsampling, ≤10 s delay (all 7-day averages). **1 request/min** | **commercial use allowed**, with the credit "Data: AISHub contributors" and a link to aishub.net. Raw data may **not** be passed on, free or paid. Not for navigation | https://www.aishub.net/join-us (read) |
| Our own AIS station | dAISy HAT or RTL-SDR, plus an AIS antenna and a Raspberry Pi | one-off hardware | dAISy HAT **£75.90** (Pi Hut, snippet). dAISy 2+ **$119** (snippet). RTL-SDR Blog V4 kit **$84.95** (SparkFun, retired; not re-checked). Glomex RA110AIS antenna **€226.83 excl. VAT** (€279 incl.; not re-checked). **Station ≈ €400–550 [estimate]** = receiver ~€90 + antenna €227 + Pi, PSU and enclosure ~€100–150 + cable and mount ~€50 (the last three are assumptions) | our own data | https://thepihut.com/products/daisy-hat-ais-receiver-for-the-raspberry-pi (snippet), https://www.nautiradar.pt/en/products/glomex/ra110ais-fibreglass-ais-antenna, https://www.sparkfun.com/rtl-sdr-blog-v4-usb-dongle-with-dipole-antenna-kit.html |
| Traffic baseline | **EMODnet vessel density** (monthly hours/km², updated yearly) | free | €0 | CC BY 4.0, commercial use allowed | https://emodnet.ec.europa.eu/geonetwork/srv/api/records/0f2f3ff1-30ef-49e1-96e7-8ca78d58a07c (snippet) |
| (being replaced) | **Global Fishing Watch** | free, but non-commercial | — | **no**. For commercial use "existing license terms are not sufficient", and GFW has no commercial licence or pricing open to the public. A custom licence is possible only in "clearly mission-aligned circumstances" | https://globalfishingwatch.org/faqs/can-i-use-global-fishing-watch-apis-for-commercial-purposes/ (read) |

### B. SAR vessel detection (ships with AIS off)
| Option | Free/paid | Price | Licence | Source |
|---|---|---|---|---|
| **Our own pipeline on Sentinel-1 via CDSE** | data free, compute paid | Data: €0. Free CDSE quota: 12 TB per rolling 30 days (0.1 TB for offline data), 4 connections at 20 MB/s each. Over the limit, speed drops to 1 MB/s on one connection. Sentinel Hub: 10,000 PU/mo (max 300/min). openEO: 10,000 credits/mo, a "temporary boost" from 03.09.2024. *Correction:* the page **does** mention paid routes (commercial cloud credits, sponsorship, and a paid plan for more sessions), but it lists no prices. Compute: Hetzner CCX23 (4 dedicated AMD vCPU, 16 GB, 160 GB NVMe) **€73.49/mo** in Helsinki or **€86.49/mo** in Nuremberg, excl. VAT. **≈ €90–140/mo for the whole platform, shared by all sites [estimate]** = one CCX23 plus storage and backup | Sentinel data is free, full and open; commercial use is OK with "Copernicus Sentinel data [Year]" (licensing.md) | https://documentation.dataspace.copernicus.eu/Quotas.html (read), https://www.hetzner.com/cloud/general-purpose/ (read) |
| Open detection model to start from | Ai2 Skylight Sentinel-1 vessel detector | free | Ai2 says "permissive open-source licenses". The exact LICENSE file was not read, so check it | https://arxiv.org/abs/2312.03207v2 (snippet) |
| **Umbra** | paid, **list price** (USD) | Spotlight 5×5 km, 1 look: 1.0 m **$675**, 0.5 m **$950**, 0.35 m **$1,750**, 0.25 m **$3,250**. Scan 2.0 m over 25–50 km: **$1,250**. Dwell 5×5 km: **$4,750**. Archive is not priced on the page | commercial | https://umbra.space/pricing/ (read) |
| SkyFi reseller (vessel detection on Umbra) | paid, list price | **$500/scene** (August 2025 PDF) | commercial | https://skyfi.com/files/SkyFi_Pricing_August_2025.pdf (snippet) |
| **ICEYE** | paid, **quote-only** direct | Priced per task through the getTaskPrice API. Reseller indications: SkyWatch Spot 1 m ~$27.69–57.85/km² with a 25 km² minimum; SkyFi archive example $18/km² | commercial | https://docs.iceye.com/constellation/api/tasking/pricing-model/ (snippet), https://skywatch.com/geospatial-data-providers/iceye/ (snippet) |
| **Capella** | paid; flat per-scene price, not published | SkyWatch indications: archive $4.64–55.38/km², tasking $13.85–166.15/km² | commercial | https://support.capellaspace.com/hc/en-us/articles/9740228175636 (snippet), https://skywatch.com/geospatial-data-providers/capella-space/ (snippet) |
| **HawkEye 360** (RF, dark ships) | paid, **quote-only** | Sold as an add-on to the RFGeo subscription or through Mission Space, with regional subscriptions | contract | https://prnewswire.com/news-releases/hawkeye-360-releases-dark-ship-maritime-analytics-301531441.html (snippet) |
| **Unseenlabs** (RF) | paid, **quote-only** | "book a demo" | contract | https://unseenlabs.com/en/technology/ (snippet) |
| **Kleos** (RF) | — | nanosats.eu lists it as "Cancelled, Bankrupt" (17.03.2025) **[unverified]**. Do not plan on it | — | https://www.nanosats.eu/org/kleos-space (snippet) |

### C. ADS-B and aircraft GNSS integrity (NIC/NACp)
| Option | Free/paid | Price | Commercial licence | Source |
|---|---|---|---|---|
| **adsb.lol** (what we use) | free | €0. 500 requests/day without a key, 1,000/day with a free key, **7,200/day if we feed data**. Sponsor plans are not priced | **ODbL 1.0, commercial use allowed**, with attribution on alerts | licensing.md → https://www.adsb.lol/docs/open-data/api/ |
| Our own ADS-B feeder (to get the 7,200/day key) | one-off hardware | FlightAware Pro Stick Plus **£45.30–52.50 incl. VAT** (snippet), plus a 1090 MHz antenna. **≈ €80–120 including antenna [estimate]** | our own data | https://thepihut.com/products/flightaware-pro-stick-plus-usb-sdr-ads-b-receiver/ (snippet) |
| **Flightradar24 API** | paid, **list price** (USD) | Monthly: Explorer **$9**, Essential **$90**, Advanced **$900**. Annual: $99, $990 or $9,900. A "Double Credits Deal" runs 01.06–31.12.2026 (23:59 UTC) and doubles monthly credits for billing cycles that start on or before that date; normal levels return afterwards. Explorer's normal level is 30,000 credits (FR24 blog). The normal levels for Essential (333k) and Advanced (4.05M) are derived by halving the promo figures, and were not confirmed on the page **[derived/unverified]**. Top-ups: $9 buys 30,000 credits, $90 buys 333,000 (≈ $0.27–0.30 per 1,000) | The page data flags all three plans as `commercial: 1`, and the FR24 FAQ says commercial use is allowed. The plan-level terms were not read | https://fr24api.flightradar24.com/subscriptions-and-credits (read from the page source), https://www.flightradar24.com/blog/b2b/how-to-get-started-with-the-flightradar24-api/ (snippet) |
| **FlightAware AeroAPI** | paid, **list price** (USD) | Personal: no minimum, personal and academic use only. Standard: **$100/mo minimum**, internal and B2C use, **not B2B**. **Premium: $1,000/mo minimum, B2B allowed** (adds Aireon space-based ADS-B and a 99.5% uptime target). Per query: position $0.010, track $0.012 per result set (1 result set = 15 records). Up to **$5/mo free, or $10/mo for ADS-B feeders** | **Premium is needed for B2B** | https://www.flightaware.com/commercial/aeroapi/ (read) |
| FlightAware Firehose | paid, **quote-only** | "established on a per customer basis… fixed monthly fee" | contract | https://flightaware.com/commercial/firehose (not re-checked) |
| **ADS-B Exchange** Enterprise | paid, **quote-only** | "subscription services with minimum annual commitments"; no one-off extracts | a commercial licence is needed for any company project (snippet) | https://www.adsbexchange.com/data-products/ (not re-checked) |
| **OpenSky** | free, but **non-commercial** | — | The API is "for research and non-commercial purposes". For commercial use, "please contact us" | https://openskynetwork.github.io/opensky-api/ (not re-checked) |
| **Spire Aviation** ADS-B | paid, **quote-only** | Essential, Standard and Premium tiers; no prices shown | contract | https://spire.com/aviation/aviation-data-plans/ (snippet) |

### D. GNSS interference intelligence feeds
| Option | Free/paid | Price | Commercial licence | Source |
|---|---|---|---|---|
| **GPSJam** | free to view | €0 | **None stated.** The FAQ only says "free to use". Its data comes from airplanes.live and ADS-B Exchange | https://gpsjam.org/faq (not re-checked) |
| **FR24 GPS jamming map** | free to view | €0 | No API and no licence found. The map is computed from NIC and updated every 6 h | https://www.flightradar24.com/blog/gps-jamming-map/ (snippet) |
| **SkAI / GPSwise** | paid, **quote-only** | "API access, and private deployments"; no prices. Built on OpenSky and Wingbits data | contract | https://gpswise.aero/ (not re-checked) |
| **Spire interference detection** (from space, L1/L2/L5) | paid, **quote-only** | historical CSV, near-real-time tasked collection, custom collection, and aviation ADS-B alerts through an API | contract | https://spire.com/space-reconnaissance/interference-detection/ (not re-checked) |
| **HawkEye 360 GNSS-I** | paid, **quote-only** | aimed at defence and intelligence buyers; upgraded July 2025 with spoofing detection | contract | https://insidegnss.com/hawkeye-360-launches-advanced-gnss-interference-detection-capabilities-to-enhance-defense-and-intelligence-operations/ (snippet) |
| **Our own NIC/NACp map from adsb.lol** | free | compute only, on the same VM | ODbL (attribution) | as in section C |

### E. Free institutional sources
| Source | Price | Commercial use | Source |
|---|---|---|---|
| Galileo OS and **OSNMA** | free | yes, **non-safety-critical only** | licensing.md → Galileo OSNMA SDD v1.0 (gsc-europa.eu) |
| **EGNOS / EDAS** | free, with a registered account | non-safety-critical. Commercial use is **not explicitly addressed**, so ask the EGNOS helpdesk | licensing.md → EDAS SDD v3.0 |
| **Copernicus CDSE** (Sentinel-1/2) | free within the quotas in section B | yes, with attribution | licensing.md; Quotas page above |
| **CAMS** | free | yes, with attribution | licensing.md |
| **NOAA SWPC** (Kp) | free | US government public data, probably yes. The disclaimer page returned 404, so this is **not re-verified** | licensing.md |
| **CelesTrak** TLE/GP | free | The usage policy says nothing on commercial use or redistribution. It asks users to download GP data once per update (every 2 h). Its GP data is built from Space-Track, whose agreement limits bulk redistribution (snippet). So: use it internally and do not redistribute raw TLEs | https://celestrak.org/usage-policy.php (not re-checked) |

## 2. Gaps and the cheapest credible way to close each

| Gap | Why it is a gap | Cheapest credible fix | Monthly cost to put in the price |
|---|---|---|---|
| **1. Dark ships (GFW replacement)** | GFW cannot be used commercially | Our own detector on Sentinel-1 from CDSE (free data), starting from an open model (Ai2 Skylight; licence still to confirm). Paid SAR (Umbra from $675 per 5×5 km scene) only as an on-demand add-on, billed at cost plus margin | **≈ €90–140/mo platform-wide [estimate]**, one VM shared by all sites |
| **2. AIS at a port or wind-farm site** | GFW is removed; we need live AIS in the area | **Our own AIS station per site (≈ €400–550 one-off [estimate])** plus **AISHub** (free, commercial OK, but 1 request/min and no raw redistribution). Optional backup: **Datalastic Starter, €199/mo** (Data Feed; €599/mo if we need the All Data bundle with SAT-E) | station ≈ **€11–15/mo** over 36 months [estimate], plus €0–199 for Datalastic |
| **3. AIS on the open sea (per-voyage use case)** | VesselFinder is terrestrial only. Datalastic SAT-E is an "estimator" sold only in the €599+/mo All Data bundle, and its method is not described **[unverified]**. Real satellite AIS (Kpler/Spire, ORBCOMM) is **quote-only** | **Our box (GNSS + Kinéis) is the vessel's independent track.** AIS is only needed to compare against what the ship reports. Use terrestrial AIS near coasts and ports: VesselFinder costs €0.029–0.035 per record, so hourly records for 30 days = 720 records ≈ **€21–25/voyage [estimate]**. The smallest pack is €175 and lasts 12 months, so this is amortised across voyages. Ask Kpler and ORBCOMM for a per-vessel satellite AIS quote before quoting a real customer | €21–25/voyage terrestrial; **satellite AIS = TBD (quote)** |
| **4. Wide-area GNSS interference picture** | GPSJam and the FR24 map have no licence or API. The commercial feeds (Spire, HawkEye, GPSwise) are quote-only | Our own NIC/NACp map from adsb.lol (ODbL), plus **our own ADS-B feeder per site** (≈ €80–120 one-off [estimate]). The feeder raises the quota to 7,200 requests/day and adds local coverage | ≈ **€2–3/mo per site** [estimate] + shared VM |
| **5. Backup ADS-B source** (adsb.lol quotas; the adsblol/api GitHub repository is **archived**, confirmed through the GitHub API; the "since 19.11.2026" date is **[unverified]**, the API only shows last updated 23.11.2026) | single-source risk | FR24 API **Essential, $90/mo**, platform-wide, as backup (flagged commercial; plan terms still to read). AeroAPI is only an option on Premium (**$1,000/mo minimum**) because our use is B2B | **$90/mo platform-wide** |
| **6. EDAS commercial status, OSNMAlib (EUPL)** | legal, not cost | Send a written question to the EGNOS helpdesk; on-site receivers compute OSNMA themselves | €0 |

**Data cost per site, for the pitch [estimate].**
- **Lean setup:** own AIS station plus own ADS-B feeder ≈ €15/mo. Add a share of the VM and the FR24 backup (≈ €140 + ~€85 ≈ €225/mo platform-wide; split over 5 sites ≈ €45/site). Total **≈ €60/site/mo**.
- **With Datalastic Starter as AIS backup on every site:** **≈ €260/site/mo**.
- Both fit easily under the €1,000/site/month calculation value in business-design.md §5.

**Per voyage.** About €21–25 of terrestrial AIS plus the box's own data. Satellite AIS and SAR tasking cannot be priced from public numbers. Quote them as pass-through add-ons until we have vendor quotes.

**Quote-only, request quotes now:** Kpler/Spire satellite AIS, ORBCOMM, Spire GNSS interference, HawkEye 360, GPSwise, ADS-B Exchange Enterprise, FlightAware Firehose, ICEYE, Capella, Kinéis connectivity. No prices were invented for any of these.

## Checked: (28.11.2026)
- **Datalastic pricing page**, read in a browser:
  - Confirmed: €199, €569 and €679/mo; 20k, 80k and unlimited credits; 10% annual discount; 1 and 3 credits per call.
  - Added: All Data tier at €599, €849 and €949, the only tier that includes SAT-E; the trial prices.
  - Not on the page: 600 calls/min and the SAT-E "estimated position" description, so both are marked [unverified].
- **VesselFinder API page:** confirmed all 4 packs (EUR, excl. VAT), credit rules, 12-month validity and the terrestrial-only network. Added the expiry-reset rule.
- **Umbra pricing:** confirmed all Spotlight 5×5 km 1-look prices, Scan 2.0 m 25–50 km at $1,250 and Dwell at $4,750 (USD). Added that archive is not priced.
- **FlightAware AeroAPI:** confirmed the tiers, the $100 and $1,000 minimums, the B2B rule and the $0.010/$0.012 fees. Added the 15 records per result set and the $10 free allowance for feeders.
- **FR24 API subscriptions** (page source):
  - Confirmed: $9, $90 and $900/mo; annual prices; promo ending 31.12.2026; commercial flag on all plans; top-up rate.
  - Not confirmed on the page: the normal credits for Essential and Advanced, marked derived/unverified.
- **AISHub join-us:** confirmed all station thresholds, 1 request/min, commercial use with attribution and the ban on raw redistribution.
- **Also checked:**
  - GFW FAQ: confirmed.
  - CDSE Quotas: confirmed, but corrected "no paid plans listed".
  - Hetzner CCX23: confirmed €73.49 and €86.49 excl. VAT.
  - GitHub API for adsblol/api: archived is confirmed, the date is not.
- **Not re-opened by the checker** (left as in the original, with their source labels): Kpler, Spire, OpenSky, ADS-B Exchange, Firehose, GPSJam, GPSwise, CelesTrak, the hardware shop pages, and all "snippet" rows.
- **Arithmetic re-done:**
  - Station amortisation: €400–550 / 36 = €11–15; ADS-B feeder: €80–120 / 36 = €2–3.
  - VesselFinder voyage: €0.029–0.035 × 720 = €21–25 (corrected from a flat €25).
  - Lean total: ≈ €60/site.

# ops

# TrueSignal: operating costs (ops), researched 28 Nov 2026 (checked version)

FX used: BNR 19 Nov 2026, **1 EUR = 5.3442 RON**, 1 USD = 4.8553 RON, so 1 USD is about 0.91 EUR (0.9085) ([curs-valutar-bnr.ro, mirror of BNR](https://www.curs-valutar-bnr.ro/curs-valutar-19-noiembrie-2026), checked 28 Nov 2026). All prices exclude VAT unless noted. "List" means a public price. "Quote" means the vendor publishes no price.

## 1. Cloud hosting (EU)

| Item | Price | Type | Source, date |
|---|---|---|---|
| Hetzner CPX22 (2 vCPU, 4 GB, 80 GB NVMe, 20 TB traffic, IPv4 included in the listed price) | €16.99/mo HEL1, €19.99/mo NBG1 (€0.0272/h) | list | [hetzner.com/cloud/regular-performance](https://www.hetzner.com/cloud/regular-performance), checked 28 Nov 2026. The page shows no change date. The 15 Jun 2026 price rise is confirmed by [docs.hetzner.com price adjustment](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/) (search result) |
| Hetzner CPX32 (4 vCPU, 8 GB, 160 GB) | €30.49 HEL1 / €35.99 NBG1 | list | same |
| Hetzner backups | from €1.098/mo per server, priced relative to the server (7 slots); snapshots €0.0143/GB/mo | list | same |
| Hetzner Object Storage (custody log, evidence archive) | €6.49/mo incl. 1 TB storage + 1 TB egress per account; ingress and API calls free | list | [hetzner.com/storage/object-storage](https://www.hetzner.com/storage/object-storage), checked 28 Nov 2026 |
| OVHcloud b3-8 (2 vCPU, 8 GB, 50 GB local) | €45/mo from 1 Oct 2026 (was €37). Local storage (about €0.11/GB/mo) and public IPv4 are now billed separately | list | [OVH blog, 25 Aug 2026](https://blog.ovhcloud.com/en/posts/public-cloud-pricing-update-october-2026/), checked |
| AWS t4g.medium, eu-central-1 Frankfurt (2 vCPU, 4 GiB, no disk) | $0.0384/h, so $28/mo, about **€25.5** [estimate: ×730 h × 0.9085] plus EBS | list (aggregator) [unverified, page not re-opened] | [sparecores.com](https://sparecores.com/server/aws/t4g.medium) |
| Grafana Cloud (monitoring) | Free: 10k series, 50 GB logs, 3 users, 14-day retention. Pro: $19/mo + usage | list [unverified, page not re-opened] | [grafana.com/pricing](https://grafana.com/pricing/) |
| PagerDuty (on-call alerting) | Free: 5 users, 1 on-call schedule, 1 escalation policy. Professional $21/user/mo billed annually, $25 billed monthly | list | [pagerduty.com/pricing](https://www.pagerduty.com/pricing/incident-management/), checked 28 Nov 2026 |

**[estimate] Hosting cost per customer**

| Setup | €/month | How it was derived |
|---|---|---|
| Shared platform, about 10 sites | **€190 total, about €19/site** | 2× CPX32 NBG1 (€72) + backups (~€15) + object storage (€6.49) + PagerDuty Professional for 5 users (5 × $21, about €95) + Grafana free. With 5 users and 1 schedule, the PagerDuty Free plan could cover it, which brings the total to about €95 |
| Dedicated per-customer instance (stronger isolation for NIS2 buyers) | **€25–35/site** | CPX22 (€20) + backup + share of object storage + monitoring |
| Same on AWS Frankfurt | about 1.5–2× the Hetzner figure | t4g.medium €25.5 before EBS, snapshots and egress |

Hosting is not a pricing problem. It is about 2–3.5% of a €1,000/site/month subscription. (The earlier draft said "under 3%", but the dedicated case reaches 3.5%.)

## 2. Installation and setup per site

| Item | Price | Type | Source, date |
|---|---|---|---|
| Romanian industrial field technician (Bergerat Monnoyeur / Eneria, CAT dealer). **This is a proxy**: the rates are for construction machinery and generator service, not GNSS or HV electrical work | Periodic maintenance 275 RON/h (workshop and field). Repair 275 RON/h workshop, 350 RON/h field (Eneria 330), 420 RON/h specialised. Travel 220 RON/h, 2nd technician in the same vehicle 140 RON/h (Mon–Fri 8:00–18:00). Weekdays outside 8:00–18:00 +50%. Saturday, Sunday and public holidays +100%, minimum 2 h billed | list | [bm-cat.com tariff PDF, valid from 1 Jan 2026](https://bm-cat.com/ro/wp-content/uploads/sites/5/2026/01/Tarife-Manopera-01-01-2026.pdf), checked 28 Nov 2026 |
| Same in EUR | about €51/h field maintenance, €41/h travel | [estimate: ÷5.3442] | |
| German field engineer (NTS, IT systems integrator) | €140/h field engineer (7:00–17:00). €180 per hour driven (km included). €90 flat travel up to 35 km. €200 per overnight stay. +50% 17:00–22:00. +100% weekends, public holidays and 22:00–07:00. €550 standby flat rate for out-of-hours call-outs without a maintenance contract, with work time billed on top | list | [nts.eu/en/hourly-rates](https://www.nts.eu/en/hourly-rates/), valid from 1 Jan 2026, checked 28 Nov 2026 |
| Freelance field service engineer, Germany | mean €668/day, median €600, 57% charge €480–640 | marketplace data [unverified, page not re-opened] | [fratch.io](https://fratch.io/en/role/field-service-engineer/germany) |
| Typical install time for a GNSS antenna + box | **not published.** Vendor guides cover the arrestor and grounding at the cable entry and coax length limits, not hours | none | [Safran note](https://safran-navigation-timing.com/document/outdoor-gnss-antenna-installation-considerations), [Microchip accessories](https://www.microchip.com/en-us/products/clock-and-timing/systems/gnss-timing-accessories) |

**[estimate] Install cost per site**

| Case | Labour + travel | How it was derived |
|---|---|---|
| Wind-farm substation, Dobrogea, crew from Bucharest | **about €1,200–1,800** | 2 technicians (two-person rule on an HV site [inference]) × 8 h × 275 RON = 4,400 RON. Plus about 6 h travel × (220 + 140) RON = 2,160 RON. Total 6,560 RON, about €1,230. Add 0.5–1 day of our own engineer for remote commissioning and the site profile. Materials (mast, coax, arrestor) are excluded and belong to the hardware kit. A partner qualified for HV sites may charge more than this machinery-service proxy |
| Same job in Western EU | **about €2,500–3,500** | 8 h × €140 × 2 people = €2,240, plus travel at €180 per hour driven and a €200 overnight stay. NTS does not say whether the travel rate is per person |
| Bulk-carrier voyage, about 5 hatch boxes | **about €300–600 per port call** | 1 technician, 4–6 h at the loading port (strap or magnet mount, sealing, check-in pass) plus travel. **Removal at the discharge port may be in another country.** Options: the crew removes the boxes, a local agent does it, or boxes are shipped back. No source covers this cost yet |

Suggestion for the pitch: charge a **one-off setup fee of about €2,000–3,000 per site** [estimate] covering installation, commissioning, the site profile and the SIEM/SCADA hand-off. Keep it separate from the €1,000/month subscription.

## 3. Support levels

### Salaries and payroll (Romania)

| Item | Value | Source, date |
|---|---|---|
| Cybersecurity specialist (includes "analist SOC"), net | median **9,500 RON net/mo**; P25–P75 5,500–16,500; **P10–P90** 3,000–27,500 (not the full range). The same page's summary box gives a 10,250 median from 11 ads, with no explanation. Salario/eJobs gives an 8,000 RON average from 15 declared salaries. No separate SOC figure and no junior/senior split. The DevJob data covers all ads since the platform launched, not only 2026 | [folositor.ro using DevJob data (stat updated 26 Feb 2026), article updated 13 Nov 2026](https://folositor.ro/ghid/cat-castiga-un-specialist-securitate-cibernetica), checked 28 Nov 2026 |
| Employee contributions | CAS 25% + CASS 10% of gross; income tax 10% on (gross − CAS − CASS). Net is about **58.5% of gross** (ignoring personal deductions) | [Boundless payroll guide 2026](https://boundlesshq.com/blog/payroll-guide-for-romania/) [not re-opened; arithmetic consistent with the tax-wedge check] |
| Employer contribution | CAM 2.25% on top of gross | same |
| Tax-wedge check | 57.21 RON net per 100 RON of labour cost | [undelucram.ro, 7 Sep 2026](https://www.undelucram.ro/en/cumlucram/romania-tax-wedge-employees-keep-57-of-every-100-lei-2452) [not re-opened; matches 58.5% ÷ 1.0225 = 57.2%] |
| Night work (22:00–06:00) | +25% of base pay, or a shorter shift (Labour Code art. 126) | [e-juridic.manager.ro](https://e-juridic.manager.ro/articole/munca-de-noapte-program-de-lucru-redus-sau-spor-de-25-din-salariul-de-baza-29303.html) [not re-opened] |
| Minimum annual leave | 20 working days | [Inspecția Muncii PDF](https://www.inspectiamuncii.ro/documents/66402/201782/Timpul+de+munca+si+de+odihna.pdf/988b2715-d51b-4bc0-ae71-9956947248de) [not re-opened] |

**[estimate] Employer cost of a SOC/NOC analyst**

| Level | Net (RON) | Gross (RON) | Employer cost (RON) | Employer cost (€/mo) |
|---|---|---|---|---|
| Low (P25 of ads) | 5,500 | 9,400 | 9,610 | **€1,800** |
| Median | 9,500 | 16,240 | 16,600 | **€3,110** |
| Senior (P75) | 16,500 | 28,200 | 28,840 | **€5,400** |

Derivation: gross = net ÷ 0.585, employer cost = gross × 1.0225, ÷ 5.3442 (arithmetic re-checked). The working value of €4,000 per person in business-design.md I9 falls between the median and P75 levels, so it is reasonable.

### FTE needed for 24/7

| Item | Value | Source, date |
|---|---|---|
| Practitioner shift math | 8,760 h per seat-year ÷ about 1,670 productive h = **5.25 FTE per 24/7 seat**. Other guides give 4.2 FTE before absences and about 4.8–6 after | [SOC Capacity Planning guide](https://nutthakorn7.github.io/SOC-SOP/06_Operations_Management/SOC_Capacity_Planning.en), [soon.works](https://soon.works/staffing/24-7-coverage-with-8-hour-shifts) [not re-opened; the division is correct] |
| [estimate] Romanian version | 2,080 h − 160 h leave − about 104 h weekday public holidays − about 40 h sick/training = 1,776 h. 8,760 ÷ 1,776 = **4.9, so 5 FTE** | Labour Code minimum leave; holiday and sick-day counts are assumptions |

**[estimate] Support options per month**

| Option | €/month | How it was derived |
|---|---|---|
| A. Business hours + on-call rotation of 3 engineers (automatic alerts 24/7 through PagerDuty, a human answers within a set time) | **staff already in the plan + about 10–20% on-call allowance + about €60 for tools** | The detection software runs 24/7 anyway; a human is needed only to confirm the verdict and the response. The allowance is an assumption, since no public Romanian standard was found |
| B. In-house 24/7 desk, 1 seat | **about €16,800** (about €200k/yr) | 5 FTE × €3,110 = €15,550, plus the night premium (1/3 of hours × 25%, about +8%). An escalation engineer is extra |
| C. Outsourced 24/7 first-line triage (MSSP) | **from about €3,000** | Opsio lists "SOC-as-a-Service ab 3.000 €/Monat" (24/7 monitoring, alerting, triage), SOC+MDR €5,000–15,000/mo, Enterprise SOC €15,000+/mo. Prices depend on scope, and VAT is not stated ([opsiocloud.com/de](https://opsiocloud.com/de/soc-security-services/), page updated Nov 2026, checked 28 Nov 2026). Andersen lists €3–9 per endpoint per month with no minimum stated ([andersenlab.com](https://andersenlab.com/services/soc)) [unverified, not re-opened]. Romanian MSSPs (Bit Sentinel, Accesa, Exclusive Networks) are **quote-only** |

**What this means for the €1,000/site/month price [estimate]**

- Option B costs about €1,680 per site at 10 sites and about €840 at 20 sites. An in-house 24/7 desk does not fit the price until roughly 30 or more sites.
- Option C adds about €300 per site at 10 sites. A generic MSSP has no GNSS skills, so it could only do first-line triage from our runbook, with us as escalation.

Recommendation for the pitch: say **"24/7 automatic detection, an engineer on call 24/7, a human desk around the clock from about 30 sites, or a partner MSSP"**. Do not promise a staffed 24/7 SOC from the first site.

## 4. Maintenance, certification, insurance

| Item | Value | Type | Source, date |
|---|---|---|---|
| Receiver warranty (Septentrio) | 12 months on hardware and software (general terms). Altus NR3: 2 years, accessories 90 days | list [not re-opened] | [Septentrio T&C](https://shop.septentrio.com/en/terms-and-conditions), [Altus NR3 manual](https://manualshive.com/en/manual/septentrio/altus-nr3/1245447?page=8) |
| GNSS receiver MTBF / failure rate | **not published** in the results found | none | [Septentrio mosaic-T page](https://www.septentrio.com/en/products/gnss-receivers/receivers-module/mosaic-t) |
| Kinéis device certification | **Required** for any device built from a Kinéis module before field deployment. The KIM1 module is certified (FCC ID 2A96E-KIM1-HW1-5). **No cost published** | quote [not re-opened] | [Kinéis product line](https://kineis.helpjuice.com/kinéis-products/product-line), [FCC filing](https://fcc.report/FCC-ID/2A96E-KIM1-HW1-5/6618393.pdf) |
| CE / RED for the box | RED radio testing €1,500–3,000+ (includes the EN 18031 cybersecurity tests, mandatory since 1 Aug 2025). General lab tests €500–5,000+. Notified body (if used) €5,000–15,000+. Self-declaration is allowed for most products | consultancy ranges [not re-opened] | [ecocomply.ai, "CE Marking Costs 2026"](https://ecocomply.ai/cn/blog/what-does-ce-marking-cost-for-your-product); [VDE RED info](https://vde.com/resource/blob/2257746/305090fb24a3738e51dbe4a523c4be35/red-kundeninformation-en-data.pdf) |
| General liability insurance (Romania, IT) | from **€550/yr**, limits €100k–€5M | list (broker) [not re-opened] | [Business Review, 13 May 2024](https://business-review.eu/?p=260280) (2024 figure, not 2026) |
| Professional indemnity | usually 0.5–2% of turnover [unverified: search snippet only, page not opened]; UNIQA has an IT product, premium by quote | quote | [financiarul.ro](https://financiarul.ro/finante-personale/de-ce-este-esentiala-asigurarea-de-raspundere-civila-profesionala/), [UNIQA IPID, Sep 2025](https://www.uniqa.ro/sites/default/files/2025-09/IPID_Asigurarea_Raspundere_civila_profesionala_dedicat_companiilor_si_profesionistilor_din_IT.pdf) |

**[estimate] Maintenance costs**

| Item | Value | How it was derived |
|---|---|---|
| Hardware replacement | **5–10% of fielded units per year** | Assumption for outdoor electronics on HV sites and ship decks (lightning, salt, impacts). No public figure exists. Costs about €5–10/site/month on a €1,200 kit |
| Spares | 10–20% of the fleet, at least 1 kit per region | Lets us swap a unit within 1–2 days instead of waiting for a part. The DigiKey 3-week factory lead time for the mosaic-T is [unverified]: no source URL was given |
| Hardware depreciation | **€33+/site/month** | €1,200 lower-bound kit (business-design I11) over 36 months |
| Firmware updates | mostly our labour, not a fee | [inference] Kinéis is a low-rate, mainly uplink link, so it cannot carry box firmware updates. Plan an on-site or local-link update during the yearly visit |
| Yearly preventive visit | **about €600–900 per site per year** | 1 technician-day in Romania (8 h × 275 RON = 2,200 RON + about 6 h travel × 220 RON = 1,320 RON, about €660 for one technician), about €50–75/site/month |
| One-off RED/CE + Kinéis certification for our own box | **about €8,000–20,000** | ecocomply RED + lab ranges, plus Kinéis device testing (cost unknown). That is about €80–200 per box over 100 boxes. For pilots, buying an already-certified Kinéis device avoids this [inference] |
| Insurance | about €50–150/month at the start | €550/yr GL (2024 figure) plus PI by quote |

## 5. Summary: monthly ops cost per site at about 10 sites [estimate]

| Line | Option A (on-call) | Option C (outsourced 24/7 triage) |
|---|---|---|
| Hosting + tools | €20–35 | €20–35 |
| Hardware depreciation + replacement + spares | €40–50 | €40–50 |
| Preventive visit (amortised) | €50–75 | €50–75 |
| Insurance (share) | €5–15 | €5–15 |
| 24/7 coverage | on-call allowance (staff already in I9) | about €300 |
| **Total, excluding core team salaries and Kinéis airtime** | **about €120–180** | **about €420–480** |

(Totals re-added: A = €115–175, C = €415–475.)

Not included above: Kinéis connectivity (no public price) and commercial data licences (GFW, galmon; see licensing.md). The one-off items are the setup fee of €2,000–3,000 per site and certification of €8,000–20,000 in total.

**Conclusion.** €1,000/site/month leaves room for the core team in option A. It also leaves room with an outsourced 24/7 triage partner. It does not cover an in-house 24/7 desk below roughly 30 sites.

## Gaps (quote-only, no public data)
- Kinéis certification fee and airtime.
- Romanian MSSP prices.
- Romanian professional indemnity premium.
- GNSS receiver MTBF.
- Real install hours at a substation, and rates from an HV-qualified Romanian installer (the BM CAT rates are a machinery-service proxy).
- Who removes the boxes at a foreign discharge port.

Ask these in the first validation calls.

## Checked: (28 Nov 2026)
- **Hetzner Cloud page.** CPX22 €16.99 HEL1 / €19.99 NBG1 and CPX32 €30.49 / €35.99 are correct. IPv4 is included, 20 TB traffic is correct, backups from €1.098 and snapshots €0.0143/GB are correct. The page shows no date for the price rise; the 15 Jun 2026 date is confirmed via docs.hetzner.com in search results.
- **Hetzner Object Storage.** €6.49 with 1 TB storage + 1 TB egress is correct (the quota is per account).
- **OVH blog, 25 Aug 2026.** b3-8 €37 to €45 from 1 Oct 2026 is correct. Added: local storage about €0.11/GB/mo, and IPv4 is now billed separately too.
- **BNR mirror.** 5.3442 RON/EUR and 4.8553 RON/USD are correct.
- **PagerDuty.** Free (5 users, 1 schedule) and $21 annual are correct. Added the $25 monthly price. Noted that the Free plan may be enough.
- **BM CAT PDF (valid from 1 Jan 2026), decoded.** 275 / 330–350 / 420 RON/h, travel 220 and 2nd technician 140, +50% out of hours, +100% weekends and holidays with a 2 h minimum are all correct. Added that these are machinery and generator service rates, used only as a proxy.
- **NTS rates (valid 1 Jan 2026).** All figures are correct. The €550 is a standby flat rate for out-of-hours call-outs without a contract, with work time billed on top. Added the €90 flat travel rate up to 35 km.
- **Opsio, updated Nov 2026.** From €3,000, €5,000–15,000 and €15,000+ are correct. VAT is not stated.
- **folositor.ro.** Median 9,500 and P25–P75 5,500–16,500 are correct. **Corrected:** 3,000–27,500 is P10–P90, not the full range. Added the conflicting 10,250 median and the 8,000 eJobs average.
- **All derived arithmetic re-computed.** Salaries, FTE, option B/C per site, install, depreciation and summary totals are consistent. "Under 3%" was corrected to 2–3.5%.
- **Not re-opened, marked accordingly.** sparecores (AWS), Grafana, fratch.io, Andersen, Boundless, undelucram, e-juridic, Inspecția Muncii, Septentrio, Kinéis/FCC, ecocomply/VDE, Business Review, UNIQA and financiarul. The DigiKey lead time has no URL.

# benchmarks

# Competitor and comparable prices for TrueSignal (searched 28 Nov 2026, checked 28 Nov 2026)

**Bottom line:** none of the direct GNSS-integrity competitors publishes a price. GPSPatron, Septentrio interference monitoring, Spirent GSS200D/SecureTime, Safran BroadShield/BroadSim, Oscilloquartz, PntGuard, Kpler, Pole Star PurpleTRAC, Tive, Roambee and Sensitech all sell on **quote only**. The few real list prices are for hardware, at list or resale (about EUR 1.2k one-off, up to USD 8.5k per box), plus Windward's two AWS Marketplace listings (USD 29k and USD 500k per 12 months). Our EUR 1,000/site/month (EUR 12k/yr) is **below Windward's cheapest commercial listing**, at about 0.46x one Windward user. It is **just above the top of the ship-owner security budget range that a Marlink VP gives** (USD 300–1,000/month, which is about EUR 270–899).

Exchange rate used everywhere: **1 EUR = 1.1127 USD**, the ECB reference rate for 11 Nov 2026 ([Banca d'Italia table](https://www.bancaditalia.it/compiti/operazioni-cambi/cambio/cambi_rif_20261111), read 28 Nov 2026).

Pages were read on 28 Nov 2026 unless the row says otherwise. "Search only" means the figure came from a search-result snippet and the page itself was not opened.

## 1. GNSS interference, integrity and timing products

| Product | What it does | Price | Pricing model | List or quote | Source (date) |
|---|---|---|---|---|---|
| GPSPatron GP-Probe TGE2 | 3-channel GNSS probe with RF analyser; detects jamming and spoofing | none published; "personalized quote" | hardware + software | **quote-only** | [gpspatron.com TGE page](https://gpspatron.com/gp-probe-time-guard-edition) (search only; returned 404 when fetched) |
| GPSPatron GP-Cloud + DIN L1 options (OSP, LUA, STREAM) | cloud analysis; GP-Cloud keeps raw data 7 days and events 3 months, unlimited users | every line says **"Upon Request"** | options sold as 1-year subscription or perpetual licence; the FAQ mentions monthly; GP-Cloud also available on-premises | **quote-only** | [gpspatron.com/gp-probe-din-l1-licenses](https://gpspatron.com/gp-probe-din-l1-licenses/) (read, **checked**) |
| Septentrio mosaic-X5 dev kit | multi-band receiver with "AIM+ Premium" interference mitigation and anti-spoofing. The dev-kit page does not mention OSNMA (**[unverified]** on the module page) | **EUR 1,195** excl. VAT, shipping and insurance | one-off hardware | list | [shop.septentrio.com](https://shop.septentrio.com/en/shop/mosaic-x5-devkit) (read, **checked**) |
| Septentrio mosaic-T dev kit | timing receiver; OSNMA listed on DigiKey's module page | **EUR 1,195** excl. VAT; DigiKey snapshot about USD 813 (2023) | one-off hardware | list; volume price on request | [shop.septentrio.com](https://shop.septentrio.com/en/shop/mosaic-t-gnss-timing-module-receiver-development-kit-gnss-antenna) (search only) |
| Septentrio mosaic-go X5 | housed evaluation kit | EUR 645 excl. VAT | hardware | list | [shop.septentrio.com](https://shop.septentrio.com/en/shop/mosaic-go-x5-gnss-module-receiver-evaluation-kit) (search only) |
| SparkFun GNSSDO (built on mosaic-T) | GNSS-disciplined oscillator | USD 2,495.95 | hardware | list | [sparkfun.com](https://www.sparkfun.com/sparkpnt-gnss-disciplined-oscillator.html) (search only) |
| Septentrio AsteRx SB3 Pro+ (rugged box) | rugged receiver with AIM+ | INR 4,00,000 (one Indian reseller) | hardware | reseller; **end of life** (orders until 1 Jun 2026) | [septentrio.com](https://www.septentrio.com/en/products/gnss-receivers/integrated-gnss-receivers/asterxsb3proplus) (search only) |
| u-blox ZED-X20P + PointPerfect | jamming and spoofing detection plus OSNMA **in the chip**; PointPerfect is a corrections service | no prices; PointPerfect "flexible plans", 30-day trial | detection comes free with the hardware; corrections by subscription or pay-as-you-go | **quote-only** | [u-blox PointPerfect](https://www.u-blox.com/en/product/pointperfect) (search only) |
| Chronos CTL3520 | handheld jammer detector and direction finder, **GPS L1 (1575.42 MHz) only** | **USD 2,539** (NavtechGPS; "$" with a US address); USD 2,375 on another listing (search only) | one-off hardware | list | [navtechgps.com](https://www.navtechgps.com/ctl3520_handheld_directional_gps_jammer_detector_and_locator/) (read, **checked**) |
| Spirent GSS200D | continuous monitoring and analysis of the GNSS bands | "configuration dependent, contact Spirent" | hardware + software | **quote-only** | [GSC Europa listing](https://www.gsc-europa.eu/node/6826) (search only) |
| Spirent SecureTime | assured timing service | none found | service | **quote-only** | no source found |
| Safran SecureSync 2400 | GNSS time server; the BroadShield option detects jamming and spoofing | **USD 6,042 to 8,197** by configuration (one part USD 6,328, struck from 8,542) | one-off hardware | reseller list (Aztek); Safran sells on quote | [aztekcomputers.com](https://www.aztekcomputers.com/2402-013-kc-ss-securesync-2400-time-frequency-system-source-technologies/p) (search only) |
| Safran BroadShield | software library for jamming and spoofing detection | "Get Quote" | software option | **quote-only** | [safran-navigation-timing.com](https://safran-navigation-timing.com/product/broadshield) (search only) |
| Safran BroadSim | GNSS simulator (test lab equipment) | none found | hardware | **quote-only** | no price source |
| Microchip SyncServer S650 | network time server (GNSS) | **USD 4,867** base; USD 6,747 to 6,829 with the Timing I/O module | one-off hardware | reseller list (CDW) | [cdw.com](https://cdw.com/product/microchip-syncserver-s650-network-time-server/5566693) (search only) |
| Oscilloquartz OSA 5401 | grandmaster clock in an SFP plug, with GNSS receiver; Syncjack monitoring | none found (CDW lists the larger OSA 5412 at USD 2,763) | hardware | **quote-only** | [oscilloquartz.com](https://oscilloquartz.com/en/products-and-services/osa-5401-series) (search only) |
| PntGuard (SGM Technology, on NAL Technologies' assured-PNT technology, with Iridium's LEO PNT signal) | compares the ship's GNSS feed with the authenticated Iridium signal; visual and audible alarm; reports the true position | **no base price**; NorthStandard P&I members get **15% off** | per vessel (base not stated) | **quote-only** | [Riviera, Martyn Wingrove, 24 Sep 2026](https://www.rivieramm.com/news-content-hub/shipowners-offered-discounted-technology-to-mitigate-gnss-interference-90088) (read, **checked**; "Tschudi" is not on the page, so it was removed) |

## 2. Maritime risk and intelligence subscriptions

| Product | What it does | Price | Pricing model | List or quote | Source (date) |
|---|---|---|---|---|---|
| Windward, "Trading and Shipping Maritime AI platform" | maritime risk platform (commercial) | **USD 29,000 per 12 months** per platform user (about EUR 26.1k) | per user; "each added user costs the same"; terms "negotiated via a private offer" | **public list** (AWS Marketplace) | [AWS listing](https://aws.amazon.com/marketplace/pp/prodview-poyecpezfq2ee) (read, **checked**) |
| Windward, "Government and Public Sector Maritime AI Platform" | same platform, government tier | **USD 500,000 per 12 months**, priced by "Platform user" (number of users not stated) | 12-month contract | **public list** (AWS Marketplace) | [AWS listing](https://aws.amazon.com/marketplace/pp/prodview-cwdul7vkstyoa) (read, **checked**) |
| Windward, actual spend per customer at end of 2023 | average annual contract value (ACV) per customer | about USD 67k/yr per commercial customer (about EUR 60k); about USD 508k per US government customer; about USD 549k per other government **[estimate]** | ACV divided by customer count: 156 commercial customers, USD 10.457m; 16 US government, USD 8.135m; 29 other governments, USD 15.936m (total USD 34.5m, 201 customers) | derived | Windward 2023 annual report, figures confirmed via search ([PDF](https://investors.windward.ai/wp-content/uploads/2024/04/Annual-Report-Windward-2023.pdf), [LSE RNS 27 Mar 2024](https://www.lse.co.uk/rns/final-results-4yddka2b2e54sd4.html)); PDF not opened |
| Kpler (platform and data) | trade and cargo intelligence | "contact sales" | per contract | **quote-only** | [apis.io](https://apis.io/plans/kpler/kpler-plans-pricing/) (search only). For scale: Kpler announced USD 100m ARR on 9 Jan 2024 ([kpler.com press](https://kpler.com/category/press), search only) |
| Kpler MarineTraffic | AIS ship tracking | G2 lists Basic about GBP 10 and Essential about GBP 100 per user per month, Enterprise on request **[unverified: G2 returned 403]**; iOS add-ons USD 18 to 96 per year | per user, per month | partly list | [G2](https://g2.com/products/kpler-marinetraffic/pricing) (search only) |
| Pole Star PurpleTRAC | sanctions screening and vessel monitoring | "custom pricing" | subscription | **quote-only** | [G2](https://www.g2.com/products/pole-star-purpletrac/pricing) (search only) |
| Pole Star On Demand | one-off screening of a single vessel | **GBP 199 / USD 250** per screen **[unverified; third-party aggregator]** | pay per screen | third-party list | [fitgap](https://us.fitgap.com/products/023953/pole-star-vessel-tracking) (search only) |

## 3. Cargo trackers (per device, per shipment)

None of these advertises anti-jamming. They show what a shipper already pays to watch a shipment.

| Product | What it does | Price | Pricing model | List or quote | Source (date) |
|---|---|---|---|---|---|
| Tive Solo (single-use) | cellular tracker; 30-day battery | **USD 29 per tracker**, one-time fee. The release says Tive packages include platform, data and support, but does not say whether the USD 29 covers them | per shipment | list in **2019**; current pricing via sales | [Supply Chain Dive, 25 Feb 2019](https://www.supplychaindive.com/press-release/20190225-introducing-the-tive-solotm-tive-releases-29-single-use-supply-chain-track) (read, **checked**); [Tive support](https://support.tive.com/tive-real-time-trackers) (search only) |
| Tive Solo 5G / Solo Lite | current models | none published (Capterra "USD 14.99 per month", **[unverified]**) | per tracker | **quote-only** | [tive.com/compare-trackers](https://www.tive.com/compare-trackers) (search only) |
| Roambee BeeAware (sold by T-Mobile) | NB-IoT tracker with portal | **USD 10 per device per month**, data and portal included | per device, per month | list in **2019** | [TelecomLead, 15 Jul 2019](https://telecomlead.com/telecom-services/t-mobile-for-business-prices-asset-tracking-solution-at-10-91272) (read earlier, not re-checked) |
| Roambee (today) | supply-chain monitoring | quote-based; third-party figures conflict (USD 10–100 or USD 499) | enterprise | **quote-only** | [G2](https://www.g2.com/products/roambee/pricing) (search only) |
| Sensitech TempTale GEO / APX Global | real-time cold-chain monitoring, up to 60 days | none published | per device plus platform | **quote-only** | [sensitech.com](https://sensitech.com/en/products/monitors/realtime) (search only) |
| Globalstar SmartOne Solar | satellite tracker (an independent link, like our Kineis box) | USD 11.00 to 29.95 per month; USD 12.49/month on an annual unlimited plan; activation USD 30–40; 12-month minimum | per device, per month | reseller list | [liveviewgps](https://liveviewgps.com/smartone%20solar%20asset%20tracker.html), [lonestartracking](https://www.lonestartracking.com/tracking-devices/globalstar-simplex-subscription-yearly-unlimited) (search only) |

## 4. Maritime cyber and compliance services

| Product | What it does | Price | Pricing model | List or quote | Source (date) |
|---|---|---|---|---|---|
| Ship-owner security budgets (industry view) | what owners spend on security | "often only **$300 to $1,000 a month**" (about EUR 270–899) | monthly | op-ed, not a price list | [Maritime Executive, 8 Jun 2026](https://maritime-executive.com/index.php/article/op-ed-maritime-cybersecurity-is-a-financial-investment) (read, **checked**; author Youri Hart, VP Product and Solutions, Marlink) |
| Inmarsat Fleet Secure, KVH managed firewall, QinetiQ, Waterway IT (W-Shield) | managed security operations, firewall and training for vessels | none found. KVH sells "a single, all-inclusive monthly subscription per vessel" | per vessel, per month | **quote-only** | [inmarsat.com](https://www.inmarsat.com/service/fleet-secure) (search only); [waterway-it.com](https://waterway-it.com/services/cyber-security) (read earlier, no price) |

One search result showed a "EUR 150/month" Waterway figure. The pages read do not show it, so it is left out.

## 5. What this means for the pitch prices

All conversions use 1 EUR = 1.1127 USD (ECB, 11 Nov 2026).

| Our price | Nearest real reference | Reading |
|---|---|---|
| EUR 1,000/site/month (EUR 12k/yr ≈ USD 13.4k), software and sensor | Windward commercial: USD 29k per user per year (list); Windward's 2023 commercial average about USD 67k/yr [estimate] | **about 0.46x one Windward user** [estimate: 13,352 / 29,000]. *Corrected: the earlier draft said 0.36x with an unsourced rate of 0.86 EUR/USD; that figure was wrong at any rate near the current one.* About 0.2x the average commercial Windward contract. Defensible as "less than half of one user seat on a maritime risk platform". |
| same | Owner security budgets: USD 300–1,000/month (about EUR 270–899) | *Corrected:* we sit **about 11% above the top** of that range, not inside it. A cyber budget holder will compare us to it. |
| EUR 500 software-only tier (≈ USD 556) | same budget range | fits inside it. |
| Sensor cost passed through (EUR 1,195 ≈ USD 1,330 per dev kit, our current floor, excl. VAT) | standalone monitors and GNSS time servers: USD 2.4k–8.2k one-off (CTL3520 USD 2,375–2,539; S650 USD 4,867; SecureSync up to USD 8,197) | *Corrected:* our hardware is **about 2–6x cheaper** [estimate: 2,539 / 1,330 = 1.9; 8,197 / 1,330 = 6.2], not 2–7x. This matters to buyers who already own a SecureSync or SyncServer. Note the CTL3520 covers GPS L1 only. |
| EUR 1,000 per voyage (≈ USD 1,113) | Pole Star single-vessel screen about USD 250 [unverified]; Tive single-use tracker USD 29 (2019); satellite tracker USD 11–30/month | about 4.5x a sanctions screen and about 38x a tracker [estimate]. The value of the cargo has to justify the price, not the cost of the device. Keep the sensitivity case at EUR 500. |

## Gaps (not found; ask for a quote if needed)

- Prices for GPSPatron (probe and GP-Cloud), GSS200D, SecureTime, BroadShield, BroadSim, OSA 5401 and PntGuard.
- Current prices for Tive, Roambee and Sensitech.
- Current status of Spirent's PNT line after the Spirent acquisition: not checked.

PntGuard and GPSPatron are the closest comparables. One quote from each would replace most of our "[ipoteză]" prices.

## Checked (28 Nov 2026)

- **AWS Windward commercial** (prodview-poyecpezfq2ee): USD 29,000 per 12 months, per "Platform user", private offer. Matches.
- **AWS Windward government** (prodview-cwdul7vkstyoa): USD 500,000 per 12 months, unit "Platform user", number of users not stated. Matches.
- **Septentrio shop, mosaic-X5 dev kit**: EUR 1,195 excl. VAT, shipping and insurance; AIM+ Premium confirmed. The page does **not** mention OSNMA, so that claim is marked [unverified].
- **Maritime Executive op-ed**: 8 Jun 2026; Youri Hart, VP Product and Solutions at Marlink; the "$300 to $1,000 a month" quote matches.
- **Riviera, PntGuard**: 24 Sep 2026; 15% off for NorthStandard members; no base price. Partners on the page are SGM Technology, NAL Technologies and Iridium. **Tschudi is not on the page and was removed.**
- **NavtechGPS CTL3520**: USD 2,539, GPS L1 only. Matches.
- **GPSPatron licences page**: all "Upon Request"; GP-Cloud 7 days raw, 3 months events, unlimited users. Matches.
- **Tive Solo, 2019 release**: USD 29, 30-day battery. The claim "platform included in the USD 29" was **softened**, because the release does not say so.
- **Windward 2023 ACV and customer counts**: confirmed via search and the LSE results RNS. The derived averages (USD 67k, 508k, 549k) recompute correctly.
- **Math fixes**: the Windward ratio went from 0.36x to 0.46x; "top of range" became "about 11% above the top"; hardware went from 2–7x to 2–6x. The exchange rate is now sourced (ECB 1.1127, 11 Nov 2026, via Banca d'Italia).
- Not re-opened (still "search only" or earlier read): the Septentrio mosaic-T and mosaic-go pages, SparkFun, Aztek, CDW, u-blox, Spirent, Safran, Oscilloquartz, Kpler, G2, fitgap, TelecomLead, Globalstar resellers, Inmarsat.