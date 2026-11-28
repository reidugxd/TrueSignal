# Why TrueSignal's checks are not yet standard

Research for the pitch question "Why hasn't anyone done this?". Saturday, 28 November 2026, by `reidu`.

**How reliable this is:** sources were seen as search-result summaries; the pages were not opened. Anything not confirmed is marked [unverified]. Check a source before quoting it on stage. This file does not repeat `market.md` and `technical.md` (Romania/Frontex OSNMA patrol vessels, IMCA IN 1730, Windward jamming data, OSNMA limits).

## 1. Galileo OSNMA

| Why not already standard | What exists today | Remaining gap we fill |
| --- | --- | --- |
| Initial Service declared only on 24 Jul 2025 ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/testing-operations-galileo-osnma-service-now-available-users)). It works only if the receiver implements it, so adoption depends on manufacturers ([GSC one-year note](https://www.gsc-europa.eu/node/7832)). EUSPA's user consultation lists battery drain, longer authenticated first fix and Galileo-only authentication as barriers ([EUSPA success stories](https://www.euspa.europa.eu/sites/default/files/documents/OSNMA%20success%20stories%20and%20new%20support%20tools.pdf)). Time to first authenticated fix is an active research problem ([UAB](https://portalrecerca.uab.cat/ca/publications/improving-galileo-osnma-time-to-first-authenticated-fix/)). Regulation covers mainly smart tachographs (new EU trucks from Dec 2025), not ports or energy (GSC link above). | OSNMA receivers (e.g. [u-blox](https://www.u-blox.com/en/technologies/osnma-galileo-spoofing)); Romanian Border Police pilot (in `market.md`). | OSNMA authenticates navigation data, not ranging, so it is not a verdict on its own. We fuse it with the other sources into one per-site verdict and a response plan. |

## 2. EGNOS integrity

| Why not standard | Exists | Gap |
| --- | --- | --- |
| EGNOS/SBAS messages are not authenticated today. Authentication has been studied in EAST, SPARC and E-GIANTS ([EC EAST](https://defence-industry-space.ec.europa.eu/calls-tenders/east-egnos-authentication-security-testbed_en), [EUSPA SPARC](https://www.euspa.europa.eu/opportunities/project-portfolio/sbas-simulation-platform-authentication-reliable-concepts)); no deployment found [unverified]. A trusted integrity channel can itself be spoofed ([Stanford thesis](https://web.stanford.edu/group/scpnt/gpslab/pubs/theses/Neish-Thesis-Final.pdf)). | EGNOS in aviation and maritime integrity. | We use EGNOS as one independent cross-check against OSNMA, not as trusted truth. |

## 3. Copernicus product integrity (checksums, CDSE Traceability)

| Why not standard | Exists | Gap |
| --- | --- | --- |
| Traceability is centralized in CDSE; signing needs a CDSE-issued API key and X.509 certificate, verification needs no login ([CDSE docs](https://documentation.dataspace.copernicus.eu/APIs/Traceability.html)). Low real-world use [unverified]. **Checksums can legitimately change after reprocessing:** in Sep 2025 CDSE re-computed checksums for S1, S2 Baseline 500 and S3 OLCI L2 ([CDSE notice](https://dataspace.copernicus.eu/node/2490)), so a naive checksum check gives false alarms. | Traceability service and catalog checksums. Not an operational routine in port or energy workflows [unverified]. | Automatic, site-tied check that explains whether a mismatch is benign (reprocessing) or suspicious. |

## 4. Signed telemetry over Kineis

| Why not standard | Exists | Gap |
| --- | --- | --- |
| Satellite IoT security depends on service, device and application design; for message-based services device identity, payload handling and ground-side controls matter most ([Ground Control](https://www.groundcontrol.com/guides/satellite-iot-network-security-explained/), [end to end](https://groundcontrol.com/guides/how-to-secure-satellite-iot-data-end-to-end/)). Tiny payloads and low power constrain crypto; lightweight schemes are research ([arXiv 2601.21657](https://arxiv.org/abs/2601.21657v1)). No Kineis-specific security documentation found [unverified]. | Generic satellite IoT security guidance. | End-to-end HMAC and replay protection independent of the carrier: a compromise of the network or ground segment cannot forge data. |

## 5. Sensor plausibility against CAMS

| Why not standard | Exists | Gap |
| --- | --- | --- |
| Satellite-based quality control is used in meteorology to catch miscalibration (313 stations, [JRC](https://publications.jrc.ec.europa.eu/repository/handle/JRC106764)), not framed as a cyber check. CAMS confidence is lower than at BSRN reference stations ([EMS 2024](https://meetingorganizer.copernicus.org/EMS2024/EMS2024-840.html)): plausibility, not proof. | EKO Q uses CAMS and ERA5 as references ([EKO Q](https://eko-instruments.com/wp-content/uploads/2025/10/Specification-Sheet-EKO-Q.pdf)); NREL detects pyranometer faults ([DOE](https://www.energy.gov/eere/solar/articles/impact-and-detection-pyranometer-failure-pv-performance)). | A tamper/drift flag that feeds the correlation; we do not claim spoofing detection from it alone. |

## 6. Ships without AIS from Sentinel-1 (GFW)

| Why not standard | Exists | Gap |
| --- | --- | --- |
| Revisit 6 days with two satellites, 12 with one ([xView3](https://arxiv.org/pdf/2206.00897)): too slow for real-time defence. SAR resolves mostly objects over 15 m; unmatched detections can mean poor AIS coverage, not hiding ([GFW, Nature](https://www.nature.com/articles/s41586-023-06825-8.pdf)). | GFW, Windward, Spire dark-vessel analytics ([ESA](https://www.esa.int/Applications/Observing_the_Earth/Copernicus/Sentinel-1/Sentinel-1_and_AI_reveal_75_of_fishing_vessels_not_tracked)). | Not new detection: dark-ship hits become context in a site's verdict. |

## 7. Cross-source correlation

| Why not standard | Exists | Gap |
| --- | --- | --- |
| GNSS-loss resilience sits more under CER than NIS2; no explicit PNT requirement found in NIS2 ([JRC](https://joint-research-centre.ec.europa.eu/projects-and-activities/complementary-position-navigation-and-timing_cs)) [unverified, NIS2 text not checked]. Substation timing spoofing can stay invisible in standard monitoring ([KIT](https://publikationen.bibliothek.kit.edu/1000187254/181334581)). The UK Blackett review calls GNSS a potential single point of failure ([Blackett](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/676675/satellite-derived-time-and-position-blackett-review.pdf)). ENISA's space threat report lists jamming and hijacking ([ENISA](https://www.enisa.europa.eu/publications/enisa-space-threat-landscape-2025)). Silos between IT, OT, navigation and GIS teams: plausible, no source [unverified]. | AIS-based jamming maps (Lloyd's List, Spire, Windward); AIS alone cannot separate jamming from movement ([Lloyd's List](https://www.lloydslistintelligence.com/thought-leadership/blogs/gnss-interference-the-developing-risk-to-vessel-navigation-and-tracking/)). Ground-level port sensing argued necessary ([InsideGNSS](https://insidegnss.com/?p=196024)). ESA NAVISP case on resilient PNT for critical infrastructure ([NAVISP](https://navisp.esa.int/project/details/455/show)). | Per-site, multi-source, signed, explainable verdict with a response plan. No product found combining these ("not found", not proven absent). |

## Do not overclaim

- We are not a receiver: without a local OSNMA receiver we do not detect jamming or spoofing at the site.
- We do not bring new SAR detection, new OSNMA or new EGNOS authentication.
- "No product combines these checks" and "low CDSE Traceability use" are unverified.

## Short answers: "Why hasn't anyone done this?"

1. OSNMA became operational only in July 2025, and it protects navigation data, not ranging. Nobody has built the decision layer on top of it yet.
2. Each check lives in a different community: GNSS, Copernicus, satellite IoT, maritime analytics, solar meteorology. No one owns the join, so we built it.
3. Existing tools show where interference is on a map. They do not give a per-site integrity verdict that an operator can act on.
4. GNSS resilience is only now becoming an obligation for critical operators under CER and NIS2, so the demand for evidence is new.
5. We use only public Copernicus and Galileo data and state our limits openly (SAR revisit, no local receiver), so every part is verifiable.
