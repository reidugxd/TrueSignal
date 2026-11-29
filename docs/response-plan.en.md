# Response and recovery plan

English version of [response-plan.md](response-plan.md), which is the reference text. Started from strategy.md (notă internă), section 8. For each alert type: who is notified, what is done in the first 15 minutes, how to recover and what evidence to keep.

**Status:** proposal for a pilot, not yet validated with an operator. The roles are generic: the operator replaces them with its own people and numbers. TrueSignal gives the verdict and the evidence; the decision stays with a human.

The dashboard shows the sections below next to each alert. The `<!-- plan:... -->` markers are read by the dashboard (`dashboard/plan.py`), so do not delete them. Both files must have the same plan IDs (checked by `dashboard/test_verdict.py`).

Roles used:
- **Duty dispatcher**: watches the dashboard and starts the plan.
- **Security officer**: responsible for incidents and for NIS2 reporting at the operator.
- **Field team**: the people who can physically reach the site (port or wind farm).

<!-- plan:galileo -->
## Galileo `alert`: navigation data is no longer authentic (OSNMA)

**Who is notified:** duty dispatcher, security officer. At the port terminal: the harbour master and the vessels manoeuvring, over VHF. At the wind farm: the grid dispatch centre, if time synchronisation depends on GNSS.

**First 15 minutes**
1. Confirm on the dashboard which satellites have failed tags (`sats_failed`) and whether the alert is site-specific or global.
2. Stop using GNSS position and time for decisions. Switch to sources without GNSS: local clock, radar, VHF, pilotage.
3. Tell the vessels and the dispatcher that GNSS is suspect in the area.
4. Write down the start time and save the verdict sheet.

**Recovery:** return to GNSS after 30 minutes of continuous `ok` at the affected site, with the security officer's approval.

**Evidence:** verdict sheet, OSNMAlib logs for the period, list of affected satellites.
<!-- /plan -->

<!-- plan:copernicus -->
## Copernicus `alert`: the Sentinel product has been modified

**Who is notified:** duty dispatcher, security officer, and whoever uses the image (situation report, damage assessment).

**First 15 minutes**
1. Do not use the image in any report or decision.
2. Note the modified files listed in the event (`files_changed`).
3. Download the product again from the Copernicus Data Space and check it with `cop_verify.py verify`.
4. Do not delete the modified copy: move it to a protected location as evidence.

**Recovery:** use only the copy that returns `ok`. Check where the modified copy has been (storage, e-mail, sharing).

**Evidence:** the modified copy, the checksums, the verdict sheet.
<!-- /plan -->

<!-- plan:kineis -->
## Kineis `alert`: modified or replayed message from the field

**Who is notified:** duty dispatcher, security officer. The field team, if the alert repeats.

**First 15 minutes**
1. Ignore the site's rejected messages. Their values are not trusted (`verified: false`).
2. Check the type: wrong signature (modified, or wrong key) or repeated counter (old message sent again).
3. Several HMAC failures within an hour mean possible probing. Send the field team to check the board and the box seal.
4. Follow the sensor through the site's other sources (CAMS, site visit).

**Recovery:** if the board was tampered with or the key may be compromised: new key (`bridge/make_key.py --rotate`), board reprogrammed, decoder state reset, following the procedure in `bridge/README.md`. Otherwise, after the first authentic message with a new counter.

**Evidence:** raw messages (`raw`), counters, the verdict sheet.
<!-- /plan -->

<!-- plan:cams -->
## CAMS `alert`: the field sensor does not match the sky

**Who is notified:** duty dispatcher, field team.

**First 15 minutes**
1. Mark the sensor as suspect. The message can be authentic (valid HMAC) and still false: sensor covered, moved, or a false reading at the source.
2. Check with a site camera, if there is one, or schedule a visit.
3. Do not use the sensor's measurements in decisions until it has been checked.

**Recovery:** after cleaning or reinstalling, compare with CAMS again. Recover when the readings follow the clear-sky curve again.

**Evidence:** the light series, the CAMS values (`ghi_clear_wm2`), the verdict sheet, the photo from the visit.
<!-- /plan -->

<!-- plan:egnos -->
## EGNOS `alert`: augmented GPS position is not trustworthy

The alert comes from an EGNOS GEO broadcasting MT0 ("Don't use") or from a visible GPS satellite flagged UDREI 15 ("Do Not Use"). The data are simulated until the EDAS account is approved.

**Who is notified:** duty dispatcher. At the port terminal: pilots, VTS and the operators who use precise GPS position (berthing, automated cranes, dredging).

**First 15 minutes**
1. Read on the dashboard what triggered the alert: MT0 on a GEO (`geo_status`) or UDREI 15 on specific GPS satellites (`geos`).
2. Stop using EGNOS corrections and integrity: for MT0, on that GEO; for UDREI 15, on the affected satellites.
3. Move precision manoeuvres to independent means: radar, AIS, visual references, DGNSS from beacons, or authenticated Galileo (the `galileo` source).
4. Compare with Galileo OSNMA. EGNOS in alert with Galileo `ok` points to an EGNOS or GPS system problem. Both green but with positions that do not match points to a local problem (jamming, spoofing) that EGNOS does not see.

**Recovery:** once the GEO stops broadcasting MT0 and the relevant satellites are back to UDREI 0–13, with continuous `ok` for at least 30 minutes. The value is our proposal, as for Galileo.

**Evidence:** the EMS files for the period, `geo_status` and `geos` from the events, the verdict sheet.

**Limit:** EGNOS v2 augments GPS L1 only and reaches us over the internet (EDAS), not from a receiver in the port. It is a monitoring tool, not a navigation tool. For the port approach, the official framework is ESMAS.
<!-- /plan -->

<!-- plan:maritime-warning -->
## Vessels without AIS `warning`: radar sees vessels that do not transmit AIS (Sentinel-1, GFW)

During a Sentinel-1 pass over the port and the anchorage, Global Fishing Watch detected vessels it could not match with any AIS position. The source never gives `alert`: the data arrive 3–5 days late and a single source cannot support an alert. **It is not automatically an attack:** AIS can be switched off legally or by mistake, the vessel can be military, state-owned or small, the match can be missed, and a buoy or a platform can be detected by mistake.

**Who is notified:** duty dispatcher. The check is done by VTS or the harbour master. **No automatic escalation:** the security officer is notified only if the check does not explain the detection.

**First 15 minutes**
1. Note the pass (`pass_time`, with its delay), the number of vessels without AIS and their positions (`without_ais_positions`, 1 km cell centres, purple dots on the map).
2. Ask VTS or the harbour master which vessels were in those cells at that time, according to the VTS log and the coastal radar.
3. Check whether the detection repeats in the same cell over several passes. It may be a fixed object that GFW did not filter out.
4. Compare with the terminal's other sources (Galileo, EGNOS) for the same period.

**Recovery:** an explained detection (known vessel with AIS off, fixed object) is logged with the explanation. The source returns to `ok` at the first pass with no vessels without AIS. An unexplained, repeated detection is handed to the security officer.

**Evidence:** the pass event (`detections`, `with_ais`, `without_ais`, `interval`, `dataset`), the VTS answer, the verdict sheet.

**Attribution:** the detection data come from Global Fishing Watch ("Powered by Global Fishing Watch", CC BY-NC 4.0).
<!-- /plan -->

<!-- plan:gnss-interference -->
## Probable GNSS interference: several navigation sources degrade together

The dashboard shows an incident banner when, at the same site and within the same window (30 minutes by default), at least two independent sources from the GNSS group degrade: Galileo OSNMA, EGNOS and vessels without AIS (an indicator of affected navigation). Two sources give medium confidence, three give high confidence. Taken separately, each source may look explainable. Together, they resemble Novorossiysk 2017, where every receiver said everything was fine.

**Treat it as one incident, not as separate alerts.** For the duration of the incident, the steps below replace the per-source steps (Galileo, EGNOS, vessels without AIS) without cancelling them.

**Who is notified:** the duty dispatcher and the security officer, immediately. The authority: at the port terminal, VTS and the harbour master; at the wind farm, the energy dispatcher (the grid dispatch centre).

**First 15 minutes**
1. Open a single incident, with the time of the first degraded source and the list of sources from the banner. Save the verdict sheet of every affected site.
2. **All sites in the area** switch to non-GNSS sources, not only the site with the banner: local clock or network time, radar, VHF, pilotage, visual references. GNSS position and time are no longer used for decisions.
3. Notify the authority (VTS or the harbour master, or the energy dispatcher): area, start time, degrading sources, confidence.
4. The security officer prepares the **NIS2 early warning within 24 hours** (see "Incident reporting" below): time of the first alert, sources involved, and whether it appears to be caused by malicious acts.

**Recovery:** once all the sources involved give continuous `ok` for at least 30 minutes and the banner is gone, with the security officer's approval. Recover site by site, starting with the site with the lowest confidence. If the interference returns on the same day, stay on non-GNSS sources until the incident review.

**Evidence:** the verdict sheets of all affected sites, the source timeline for the incident window, OSNMAlib logs, EMS files, the Sentinel-1 pass, the authority's answer and the time of each step.
<!-- /plan -->

<!-- plan:warning -->
## `warning`: incomplete or doubtful check

**Who is notified:** duty dispatcher.

**First 15 minutes**
1. Read the reason (`reason`): cached metadata, key not pinned, sensor not responding, unusual light.
2. Do not treat the source as `ok`. Use its data with caution.
3. If the `warning` lasts more than an hour, treat it as an alert.

**Recovery:** when the source returns `ok` again.
<!-- /plan -->

<!-- plan:unknown -->
## Prolonged `unknown`: a silent source

**Who is notified:** duty dispatcher. The security officer, if the silence overlaps with other alerts.

**First 15 minutes**
1. Treat a silent source as a problem, not as `ok`. Jamming can first show up as silence.
2. Check the link: module running, network, external service (galmon, CDSE, ADS, the Kineis platform).
3. For Kineis: check the satellite pass schedule before declaring a problem.

**Recovery:** when the source sends events again.
<!-- /plan -->

## Incident reporting (NIS2 and CER)

The deadlines below were read in [Government Emergency Ordinance (OUG) 155/2024, consolidated version](https://legislatie.just.ro/Public/DetaliiDocument/293121) (amended by Law 124/2025) and in [CER Directive 2022/2557](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022L2557). Details are in `docs/research/market.md`, section 3. The security officer decides whether the incident is "significant" and reports it. TrueSignal does not report on its own.

**Who is covered:** large companies in energy and transport are NIS2 essential entities (OUG 155/2024, art. 5). An entity identified as critical under the CER law (Law 294/2024) is automatically an NIS2 essential entity, regardless of size (art. 5(1)(c)).

**NIS2, to the national CSIRT (DNSC), through the PNRISC platform (OUG 155/2024, art. 15):**

| Deadline | What is sent | What TrueSignal provides |
| --- | --- | --- |
| **24 hours** from becoming aware of the incident | early warning: does it appear to be caused by unlawful or malicious acts? could it have a cross-border impact? | the time of the first alert and the verdict sheet, as a draft |
| **72 hours** | incident notification: initial assessment of severity and impact, indicators of compromise, if any | the sources in alert, the evidence (hashes, HMAC, counters, OSNMA satellites) |
| on request | intermediate report | new verdict sheets |
| **at most one month** after the 72 h notification | final report: description, type of threat or root cause, mitigation measures, cross-border impact | the steps of this plan, with the time of each |
| **6 hours** from any information about cross-border impact | notification (art. 15(3)) | |

Penalties for essential entities reach EUR 10 million or 2% of worldwide annual turnover, whichever is higher (art. 60(2)).

**CER (Directive 2022/2557, art. 15):** initial notification to the authority **within 24 hours**, detailed report **within one month**. The directive also requires alerting routines and exercises (art. 13): the crisis drill (`drill/`) and this plan are exactly that. The deadlines in the Romanian law (Law 294/2024) for the risk assessment and the resilience plan **we have not read in the text**. We used the directive and [DLA Piper](https://www.dlapiper.com/en/insights/publications/2026/07/deadline-approaching-for-identification-of-critical-entities-in-romania).

TrueSignal produces **evidence for audit** and **drafts for reporting** (the verdict sheet), not NIS2 or CER compliance.

## After the incident

- Keep the verdict sheets and the evidence together, with the time of each step.
- Within one week at most: a blameless review (what worked, what did not, what we change in the plan).
