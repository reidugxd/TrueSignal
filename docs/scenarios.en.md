# TrueSignal: what can go wrong, in plain language

Who it is for: the director of a port terminal, the head of a wind farm, the shift dispatcher, the commander of a unit.
You do not need to know how satellites work. You need to know **what happened, how serious it is and what to do now**.

Every situation has the same structure:

1. **In short**: what it means, with an everyday comparison.
2. **What it looks like in reality**: a real case, with its source.
3. **What can go wrong**: the consequences, from most to least serious.
4. **What the operator sees in TrueSignal**: the colour, the source, what the screen says.
5. **What to do in the first 15 minutes**: the steps, linked to the [response plan](response-plan.en.md).
6. **For defence**: the same situation in a military setting.
7. **For specialists**: the technical detail and the module in the repo.

Romanian version: [scenarios.md](scenarios.md). Short texts for the dashboard: [plain-language.json](plain-language.json).
One-page summary for the pitch: [one-pager-risks.md](one-pager-risks.md).

## How to read this document

**The colours in TrueSignal.** Each data source has a status. The status of a site (the terminal in Constanța port or the
wind farm in Dobrogea) is the most serious status among its sources.

| Colour | Status | Meaning |
| --- | --- | --- |
| green | **ok** | the check ran and passed |
| yellow | **warning** | the check is incomplete or doubtful; use the data with care |
| red | **alert** | the check failed; do not use that source's data for decisions |
| grey | **unknown** | we could not check: data missing or too old. **Grey does not mean green** |

**What TrueSignal does today and what it does in a pilot.** Today, at the hackathon, we have no navigation receiver in the
port. The Galileo check runs on real data from a receiver somewhere else (the public galmon network) or on a recording.
EGNOS and the field telemetry run on simulated data. In a pilot, the receiver would sit at the monitored site. Each
situation says what is visible today and what would be visible in a pilot.

**How to read the sources.** A plain link means the page was opened and read.
**[search only]**: the information comes from a search engine summary; the page was not opened.
**[single source]**: found in one source only. **[inference]**: our conclusion, not the source's.
**[illustrative example]**: an imagined situation used to explain, not a real incident.

**The decision stays with people.** TrueSignal says what was checked and what was not. It does not stop attacks, does not
locate a transmitter and does not detect drones.

## Contents

1. [Jamming of the navigation signal](#1-jamming-of-the-navigation-signal)
2. [Falsified position (data and signal)](#2-falsified-position-data-and-signal)
3. [The real signal replayed with a delay](#3-the-real-signal-replayed-with-a-delay)
4. [EGNOS says "do not use satellite X"](#4-egnos-says-do-not-use-satellite-x)
5. [The satellite image has been altered](#5-the-satellite-image-has-been-altered)
6. [The field message is forged](#6-the-field-message-is-forged)
7. [An old field message is sent again](#7-an-old-field-message-is-sent-again)
8. [The field sensor is covered or moved](#8-the-field-sensor-is-covered-or-moved)
9. [A ship switches off its AIS](#9-a-ship-switches-off-its-ais)
10. [Aircraft in the area report degraded navigation](#10-aircraft-in-the-area-report-degraded-navigation)
11. [A source goes silent](#11-a-source-goes-silent)
12. [Several sources degrade together](#12-several-sources-degrade-together)
13. [The system makes its own mistake, no attack](#13-the-system-makes-its-own-mistake-no-attack)
14. [Solar storm](#14-solar-storm)
15. [Glossary](#glossary)

---

## 1. Jamming of the navigation signal

**In short.** Someone transmits radio noise over the satellite signal, and the receiver hears nothing. It is like a room
where someone shouts over the speaker: you do not hear a false message, you hear nothing at all.

**What it looks like in reality**
- In September 2023, the Romanian Chief of Defence Staff said Russia was jamming ship navigation "actively and constantly"
  in Romanian territorial waters ([RFE/RL, 26.10.2023](https://www.rferl.org/a/russia-gps-jamming-black-sea-romania-bulgaria-ukraine/32655397.html)).
- In May 2025, General Gheorghiță Vlad, Chief of Defence Staff, said the disruptions happen mostly weekly
  ([Newsweek România, 22.05.2025](https://newsweek.ro/international/seful-armatei-romane-vlad-gheorghita-despre-toate-metodele-prin-care-rusia-ataca-constant-romania)).
- In April 2024, Tartu airport (Estonia) lost its Finnair flights for a month: the approach relied on GPS, and
  interference made it unusable ([Finnair, 29.04.2024](https://www.finnair.com/en/flight-information/archived-travel-information/finnair-suspends-flights-between-helsinki-and-tartu-for-a-month-3383244)).
- In December 2024, the bulk carrier Meghna Princess left its route near Ust-Luga during jamming and hit a rock
  ([Maritime Executive, 06.03.2025](https://maritime-executive.com/article/union-bangladeshi-bulker-grounded-off-ust-luga-and-was-stuck-for-weeks)) [single source].

**What can go wrong** (most serious first)
1. **People:** a ship manoeuvring in the roadstead, or a service boat heading to an offshore farm, loses its position, with a risk of collision or grounding.
2. **Time and money:** precision work (berthing, cranes, dredging) stops or moves to slower methods; ships queue.
3. **Clocks:** equipment that takes its time from satellites (power grid, telecom) can lose synchronisation if jamming lasts.
4. **Legal duties:** if the incident is significant, the operator has 24 hours for the NIS2 early warning (see the [plan](response-plan.en.md), incident reporting).
5. **Reputation:** "the port where you cannot navigate" is a hard message to correct.

**What the operator sees in TrueSignal**
- **Galileo turns grey (unknown)**: no data arrives to check. The screen says there is no verified data, not "ok".
- If the jamming also reaches aircraft in the area, the **Watch** page shows aircraft with degraded navigation (situation 10).
- **Today:** we do not see jamming in the port, because we have no receiver there. **In a pilot:** the port receiver would turn Galileo grey at once.

**What to do in the first 15 minutes** ([plan: `unknown`](response-plan.en.md), then [plan: GNSS interference](response-plan.en.md) if another source joins)
1. Treat grey as a problem, not as calm. Jamming first shows up as silence.
2. Check the link: module running, network, external service.
3. If it is not a technical fault: stop making decisions on satellite position and time. Switch to radar, VHF, pilotage, visual marks, the local clock.
4. Inform the harbour master (port) or the grid dispatcher (farm). Note the start time.

**For defence** [illustrative example]. A team flying surveillance drones on the coast loses the drones' position. Grey
on Galileo at the team's site is the cue to switch to manual or inertial flight and stop planning missions on maps that
assume precise position.

**For specialists.** Jamming drowns the E1 signal, so OSNMA receives no tags. `galileo/run_osnma.py` gives `unknown` when
there is nothing to verify; the dashboard also turns the source `unknown` when events stop (the age limit
`STALE_DEFAULT_MIN`, `dashboard/verdict.py`). A receiver would see low C/N0 and a changed AGC; we have no access to
these without a receiver (`docs/research/technical.md` §1). See also `docs/threat-model.md` R3.

---

## 2. Falsified position (data and signal)

**In short.** Someone no longer covers the signal but gives you a false one that looks normal. It is like a road sign
moved during the night: the road looks the same, but it leads somewhere else. There are two variants:
- **false data:** the satellite seems to say something different about itself (for example, where it is);
- **false signal:** a transmitter on the ground imitates the satellites, so the receiver computes a wrong position.

**What it looks like in reality**
- **Black Sea, June 2017.** More than 20 ships near Novorossiysk were shown positions on land, over 25 nautical miles from
  where they were. One ship's receiver still rated its position "safe within 100 m"
  ([MARAD 2017-005A](https://www.maritime.dot.gov/msci/2017-005a-black-sea-gps-interference), [MARAD 2017-006](https://www.maritime.dot.gov/msci/2017-006-global-gps-disruption)).
- **East of Constanța, spring 2025.** Spire reports that falsified signals over the Black Sea became almost daily; on AIS,
  ships appeared on land or moved in circles ([Spire, 24.09.2025](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/)).
- **Gulf of Gdańsk, 2025.** Researchers on board a ship measured a precise technique: **only GPS is falsified and the other
  systems are jammed**, so the receiver cannot compare them ([Maritime Executive, 22.12.2025](https://maritime-executive.com/article/study-baltic-gps-disruption-comes-from-a-tactically-controlled-network)).
- **False data (tested, not an incident):** ESA tested authenticated Galileo at the Norwegian Jammertest campaign. Receivers
  told the authentic message apart from the modified one ([ESA, 24.02.2026](https://www.esa.int/Applications/Satellite_navigation/Galileo_vs._spoofing_ESA_tests_in_real-world_environments)).
  We found no public incident in which only the navigation data was modified.

**What can go wrong** (most serious first)
1. **People:** a ship that believes it is in the channel but is next to the breakwater. Unlike jamming, nothing sounds: the equipment says all is fine.
2. **Money and infrastructure:** a crane or automated machine placed wrongly; a service vessel anchoring over a cable.
3. **Clocks:** a substation clock shifted by a few microseconds can produce wrong measurements without any alarm (`docs/research/market.md` §2) [search only].
4. **Evidence:** logs with false positions become wrong evidence in an investigation.
5. **Legal duties:** an incident caused by malicious action falls under the 24-hour NIS2 early warning.

**What the operator sees in TrueSignal**
- **False Galileo data: Galileo turns red (alert).** The detail sheet lists the satellites that failed the check.
- **False signal on GPS only, with Galileo jammed (Gdańsk): Galileo turns grey (unknown), not red.** TrueSignal says "cannot confirm", not "attack detected".
- **False signal on GPS only, with Galileo not jammed:** today **we do not see it**; it needs a comparison of GPS and Galileo positions, a check proposed for the pilot.
- **Today:** the drill alert is played on a real recording with one satellite's data modified. **In a pilot:** the same code, on the port receiver.

**What to do in the first 15 minutes** ([plan: Galileo `alert`](response-plan.en.md))
1. Check on screen which satellites are affected and whether the alert is for the site or the whole area.
2. Stop using satellite position and time for decisions. Switch to radar, VHF, pilotage, the local clock.
3. Inform manoeuvring ships (by VHF) and the dispatcher: satellite navigation is suspect in the area.
4. Note the start time and save the verdict sheet.

**For defence** [illustrative example]. A logistics convoy loading military equipment at a terminal depends on the
position of machines and ships. Red on Galileo at the terminal means satellite position is not used for manoeuvres, and
command is told the area may be targeted.

**For specialists.** OSNMA authenticates the Galileo navigation message (ephemeris, clock, health) through the TESLA chain.
A failed tag, TESLA key or DSM-KROOT gives `alert` in `galileo/run_osnma.py`, with `details.sats_failed`. The drill plays
the attack with `run_osnma.py sbf --tamper-svid 19` (marked `simulated`). OSNMA does not authenticate ranging ("Ranging:
NO", OSNMA SDD 1.0) and does not cover GPS. The GPS–Galileo comparison is not in the code
(`docs/research/incidents.md` 1.3, 1.9; `docs/threat-model.md` R4).

---

## 3. The real signal replayed with a delay

**In short.** Someone records the genuine satellite signal and plays it back a little later, louder. It is like an old
recording played down the phone: it really is that person's voice, but they are not speaking now. The receiver computes
a wrong position or time from perfectly authentic data.

**What it looks like in reality**
- We found no confirmed public incident of replay (meaconing) in the Black Sea.
- **In a real test** at Jammertest 2023 (Norway), a receiver with Galileo authentication reported the navigation as
  authentic during the replay ([InsideGNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)).
- Septentrio writes that Galileo authentication can be fooled by replay
  ([Septentrio](https://www.septentrio.com/en/learn-more/insights/most-secure-gnss-receiver-results-jammertest-norway)) [search only].

**What can go wrong** (most serious first)
1. **People:** the same risks as falsification (situation 2), but harder to suspect, because the data really is authentic.
2. **Clocks:** the computed time is shifted. Equipment that synchronises on it can drift without an alarm.
3. **False confidence:** a system that relies on authentication alone shows green.

**What the operator sees in TrueSignal**
- **Today, Galileo can stay green.** We say so openly: Galileo authentication does not catch replay on its own.
- Indirect hints, if they appear: degraded aircraft in the area (situation 10), EGNOS or other sources degraded at the same time (situation 12).
- **In a pilot:** extra checks on the local receiver: time jumps, signal power, position against the known site (`docs/threat-model.md` R4). Not built yet.

**What to do in the first 15 minutes**
There is no dedicated alert today. If other sources show signs, follow the [GNSS interference plan](response-plan.en.md).
If crews report odd positions while Galileo is green: treat satellite position as suspect and switch to independent
means, as in situation 2.

**For defence** [illustrative example]. Replay is the right technique for quietly moving a drone or the clock of a
communications system. A unit must not treat "authenticated" as "safe". The TrueSignal verdict is a necessary check, not
a sufficient one.

**For specialists.** OSNMA checks the message content, not its arrival time. A replay with a delay smaller than the TESLA
window (B < 15 s against GST, Receiver Guidelines 1.3) passes. Detection needs receiver data (C/N0, AGC, pseudorange
jumps, an external clock). See `docs/research/technical.md` §1–2, `docs/threat-model.md` R4.

---

## 4. EGNOS says "do not use satellite X"

**In short.** EGNOS is a European service that watches GPS satellites and announces when one can no longer be trusted. It
is like the station announcement "do not board the train on platform 3". When EGNOS says "do not use", the problem is in
the system, not necessarily with you.

**What it looks like in reality**
- **13–17 October 2025:** all EGNOS services were interrupted. The aviation and maritime services came back only after
  about four days ([EGNOS Service Notice #35](https://egnos.gsc-europa.eu/documents/egnos-service-notice-35-egnos-service-fully-recovered)).
- **10–12 May 2024, USA:** during a strong solar storm, the American equivalent of EGNOS declared itself unavailable for
  vertical guidance instead of giving bad data ([FAA, DR 158](https://www.nstb.tc.faa.gov/Discrepancy%20Reports%20PDF/DR%20158%20Iono%20Activity%20May%2010%20-%2012%202024.pdf)).

**What can go wrong** (most serious first)
1. **People:** a precision manoeuvre (berthing, approach) made on an EGNOS-corrected GPS position while EGNOS said not to use it.
2. **Time:** precision work moves to slower methods.
3. **Confusion:** without context, a fault in the European system can be taken for a local attack, or the other way round.

**What the operator sees in TrueSignal**
- **EGNOS turns red (alert)** when an EGNOS satellite says "do not use", or when a GPS satellite visible from the port is marked "do not use".
- **Yellow (warning)** when satellites are not monitored or too few are usable.
- **Grey (unknown)** when no fresh messages arrive.
- The detail sheet shows which satellite and what was said. **Today, EGNOS data is simulated** (we have no account yet for the EDAS data service).

**What to do in the first 15 minutes** ([plan: EGNOS `alert`](response-plan.en.md))
1. Read on screen what triggered the alert: the EGNOS satellite or specific GPS satellites.
2. Stop using EGNOS corrections for the affected satellites.
3. Precision work moves to radar, AIS, visual marks or authenticated Galileo.
4. Compare with Galileo: EGNOS red and Galileo green points to a system problem; both green but positions disagree points to a local problem.

**For defence** [illustrative example]. A coastal air base that uses satellite-guided approaches learns from TrueSignal,
next to the other sources, whether the problem belongs to the European system or to its own area.

**For specialists.** `egnos/monitor.py` decodes MT0 (Don't use), MT1, MT2–5 and MT6 (UDREI 15 = Don't Use; 14 = Not
Monitored), with CRC-24Q and GPS visibility at the terminal. It does not read ionospheric corrections (MT18, MT26). EGNOS
v2 augments GPS L1 only, SBAS messages are not authenticated, and the data comes via EDAS, not from the signal received in
the port. The service area stops at 40° E. Simulator: `egnos/simulate.py`. See `docs/research/technical.md` §3.

---

## 5. The satellite image has been altered

**In short.** The team uses Copernicus (Sentinel) images of the port or the coast for reports and decisions. Someone
changes the image on the way. It is like a retouched photo slipped into a file: it looks credible, but it is no longer
the original. TrueSignal checks the image's seal, not what is in the picture.

**What it looks like in reality**
- **We found no documented case of a falsified Copernicus image.** We say so openly.
- **March 2026:** fake AI-made satellite images spread during the US–Israel–Iran war, with millions of views ([AFP via Dawn, 09.03.2026](https://www.dawn.com/news/1980066)).
- **Bucha, April 2022:** satellite images with verifiable provenance were the evidence against a denial ([AFP via Dawn, 06.04.2022](https://www.dawn.com/news/1683642)).

**What can go wrong** (most serious first)
1. **Wrong decisions:** an assessment of damage, an oil slick or ships in the roadstead made on a changed image.
2. **Rejected evidence:** an image you cannot defend before an authority or a court.
3. **Legal duties:** NIS2 requires logging and traceability (OUG 155/2024, art. 11; `docs/research/market.md` §3.1).
4. **Reputation:** a public report based on a fake image.

**What the operator sees in TrueSignal**
- **Copernicus turns red (alert)**: the sheet shows which file in the product changed (for example one colour band).
- **Yellow (warning)** when the check used only locally stored data or an unknown certificate.
- **Today:** the check is real, on a real Sentinel-2 product. The alteration is played on a copy (marked simulated).

**What to do in the first 15 minutes** ([plan: Copernicus `alert`](response-plan.en.md))
1. Do not use the image in any report or decision.
2. Note the changed files.
3. Download the product again from Copernicus and check it.
4. Do not delete the altered copy: keep it as evidence.

**For defence** [illustrative example]. A coastal analysis before an operation uses only images that pass the check. An
image without provenance does not go into the report.

**For specialists.** `copernicus/cop_verify.py verify` compares the CDSE catalogue checksums and the signed Traceability
trace (RSA-SHA256, key pinned in `TRACE_KEY_PINS`). The certificate chain is not checked to a root. A product altered
before the CREATE trace is not seen. In September 2025 CDSE recomputed checksums for some products, so a mismatch is not
automatically an attack (`docs/research/why-not-standard.md` §3). See `docs/threat-model.md` R5.

---

## 6. The field message is forged

**In short.** A small sensor box sits at the site and sends readings by satellite (Kineis). Every message carries a secret
signature. Someone sends a message with invented values but does not know the signature. It is like a letter with a forged
signature: the content looks normal, the signature does not match.

**What it looks like in reality**
- **24 February 2022, Viasat:** an attack on a satellite operator's ground network left 5,800 Enercon turbines without
  remote monitoring and control ([Viasat](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/), [Power Technology](https://www.power-technology.com/news/enercon-turbine-disruption/)).
  It shows that the network between the field and the operator can be compromised.
- **29 December 2025, Poland:** more than 30 wind and solar farms were attacked; the substations' communication equipment
  was destroyed ([CERT Polska, 30.01.2026](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/)).
- We found no public case of a forged message on a satellite IoT network.

**What can go wrong** (most serious first)
1. **Wrong decisions:** false values ("all normal" or "alarm") about a remote site you cannot reach quickly.
2. **The attacker learns:** repeated attempts can mean someone is probing the system.
3. **Time:** a team sent for nothing, or not sent in time.
4. **Legal duties:** an incident at a critical site falls under NIS2 or CER reporting.

**What the operator sees in TrueSignal**
- **Kineis telemetry turns red (alert)**: "wrong signature". The values in the message are not shown as real.
- From 5 failures in an hour, the reason says "possible probing or wrong key".
- **Today:** the decoder is real, the messages are simulated. The board has not yet sent through the satellite.

**What to do in the first 15 minutes** ([plan: Kineis `alert`](response-plan.en.md))
1. Ignore the rejected messages. Their values cannot be trusted.
2. Read the type: wrong signature (here) or repeated message (situation 7).
3. If failures repeat, send the field team to check the box and its seal.
4. Follow the site on the other sources (the comparison with the sky, the visit).

**For defence** [illustrative example]. The perimeter sensors of a remote installation report by satellite, over a network
separate from the main one. A forged message does not pass as real, even if the network between them and command is
compromised.

**For specialists.** 23-byte payload: readings, counter (4 bytes), HMAC-SHA256 truncated to 8 bytes, OSNMA status,
version. `bridge/decoder.py` checks the HMAC in constant time; `FAILURE_THRESHOLD` = 5 per hour. Major limit: the key sits
in the board's flash and can be read by whoever holds the board (`docs/threat-model.md` R1, R6).

---

## 7. An old field message is sent again

**In short.** Someone keeps a genuine message, with the correct signature, and sends it again later. It is like
yesterday's "Arrived, all fine" text sent again today: it really was written by that person, but it says nothing about now.

**What it looks like in reality**
- We found no public case of a replayed message on a satellite IoT network. The technique is listed in space security
  frameworks (SPARTA EX-0001 Replay; `docs/threat-model.md` R2).
- The principle is known from Stuxnet: operators saw "normal" values recorded earlier (situation 8)
  ([Foreign Policy](https://foreignpolicy.com/2013/11/19/stuxnets-secret-twin/)) [search only].

**What can go wrong** (most serious first)
1. **The site looks fine when it is not:** a repeated "normal" message can hide an intrusion or a failure.
2. **Time:** the dispatcher does not send the team because "the site is reporting".
3. **Legal duties:** as in situation 6.

**What the operator sees in TrueSignal**
- **Kineis telemetry turns red (alert)**: "repeated message" (the counter is not new).
- An identical duplicate received within 10 minutes is ignored without an alarm: the network can deliver the same message twice.
- **Today:** on simulated data.

**What to do in the first 15 minutes** ([plan: Kineis `alert`](response-plan.en.md))
1. Ignore the repeated message.
2. Check whether new, genuine messages arrived after it.
3. If the repetition continues and no new messages arrive, treat the site as unknown and send the field team.

**For defence** [illustrative example]. An adversary who captured a remote post's "perimeter intact" message cannot reuse it.

**For specialists.** The signed counter is written to EEPROM before sending. The decoder rejects counters lower than or
equal to the last accepted one and does not advance on rejected messages; `DUPLICATE_WINDOW_S` = 600. Limit: a message held
back and delivered later, before a newer one, is accepted, because the payload has no signed time
(`docs/threat-model.md` R2-E).

---

## 8. The field sensor is covered or moved

**In short.** The message is genuine and new, but what the sensor measures is false: someone covered it, moved it or
tampered with it. It is like a security camera with a photo taped over the lens: it transmits perfectly, but shows
something else. TrueSignal compares the measured light with how much sun there should be at that place, from Copernicus
CAMS data.

**What it looks like in reality**
- **Stuxnet, 2009–2010:** operators saw normal values, recorded earlier, while the centrifuges were under attack
  ([Foreign Policy](https://foreignpolicy.com/2013/11/19/stuxnets-secret-twin/)) [search only]. A signature does not help
  when the value is false before it is signed.
- We found no public incident with a covered light sensor.

**What can go wrong** (most serious first)
1. **Hidden intrusion:** a perimeter sensor neutralised just before an entry.
2. **Wrong decisions:** false values with a correct signature are believed.
3. **Time and money:** a field visit that could have been avoided (clouds), or one wrongly postponed.

**What the operator sees in TrueSignal**
- **CAMS plausibility turns red (alert)**: sensor dark in daytime although the sky should be bright.
- **Yellow (warning)**: light at night (artificial source, sensor moved) or light far below the day's pattern (clouds or a partly covered sensor).
- Kineis can stay green at the same time. That is the point: the message is genuine, the content is implausible.
- **Today:** the comparison is real, on simulated messages.

**What to do in the first 15 minutes** ([plan: CAMS `alert`](response-plan.en.md))
1. Mark the sensor as suspect.
2. Check with a site camera or schedule a visit.
3. Do not use the sensor's values in decisions until checked.

**For defence** [illustrative example]. A covered sensor at the gate of a coastal installation, in broad daylight, shows
red even if its messages are correctly signed.

**For specialists.** `cams/check.py` compares the raw light value (0–255, uncalibrated) with clear-sky irradiance (CAMS
McClear via ADS, up to D-1; local pvlib for the current moment), on the pattern: day and night, Spearman correlation,
ratio to clear sky. Clouds can give a false `warning`. Plausible does not mean authentic: whoever has the key and repeats
a real day's pattern passes (`docs/threat-model.md` R11).

---

## 9. A ship switches off its AIS

**In short.** Large ships publicly broadcast who they are and where they are (AIS). The radar satellite (Sentinel-1) sees
ships even without AIS. A ship that appears on radar but does not broadcast is like a car driving at night without lights
or number plates: not necessarily a criminal, but worth checking.

**What it looks like in reality**
- **Sevastopol, 2022–2023:** Bellingcat found at least 179 days, in the first year of the invasion, when ships were at the
  Avlita grain terminal with AIS apparently off. It used commercial imagery and Sentinel-1 radar
  ([Bellingcat, 11.05.2023](https://bellingcat.com/news/2023/05/11/grain-trail-tracking-russias-ghost-ships-with-satellite-imagery)).
- **Constanța, 17 November 2026 (our measurement, real Global Fishing Watch data):** in one Sentinel-1 pass, 24 ships were
  detected in the area, 23 with AIS, one without.

**What can go wrong** (most serious first)
1. **Security:** a ship that does not want to be seen near the terminal, cables or platforms.
2. **Navigation:** a ship invisible on AIS is a collision risk for the others.
3. **False alarms:** AIS can be switched off legally (military or state ships), by mistake, or the ship is too small for AIS.

**What the operator sees in TrueSignal**
- **"Vessels without AIS" turns yellow (warning), never red.** The data comes 2–5 days late, and one source alone does not justify an alert.
- On the map: violet dots where the radar saw ships without AIS.
- Today the data is real (Global Fishing Watch); the drill uses a simulated example.

**What to do in the first 15 minutes** ([plan: vessels without AIS `warning`](response-plan.en.md))
1. Note the time of the satellite pass and the positions.
2. Ask the VTS or harbour master which ships were there at that time.
3. Check whether the detection repeats at the same spot (it may be a fixed object).
4. Compare with the terminal's other sources for the same period.

**For defence** [illustrative example]. For a naval unit, a ship without AIS near underwater infrastructure is context for
patrols. The delay of days makes it an analysis tool, not an immediate-reaction tool.

**For specialists.** `maritime/gfw.py`: Global Fishing Watch 4Wings API, dataset `public-global-sar-presence`, Sentinel-1
detections matched to AIS (`matched=false` = without AIS). Revisit 6–12 days; SAR mostly sees ships over 15 m.
Attribution: "Powered by Global Fishing Watch", CC BY-NC 4.0. See `docs/research/why-not-standard.md` §6.

---

## 10. Aircraft in the area report degraded navigation

**In short.** Every airliner broadcasts, together with its position, how sure it is of it (ADS-B). When aircraft passing
near the port start saying "I am no longer sure where I am", there is probably interference in the area. Aircraft are
like witnesses who pass through the neighbourhood often and can tell when something is wrong.

**What it looks like in reality**
- **EASA, November 2026:** the Bucharest flight region ranks 6th over the last 7 days in the list of regions affected by
  jamming and falsification, based on aircraft data, with data from 25.11.2026 ([EASA](https://www.easa.europa.eu/en/domains/air-operations/global-navigation-satellite-system-outages-and-alterations); the list changes weekly).
- **October 2024:** satellite-collected aircraft data shows falsification near Boboc (Buzău), Tulcea–Babadag and
  Galați–Reni ([Spire, 24.09.2025](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/)) [single source for the figures].
- **28 November 2026, 08:53 UTC (our measurement, real adsb.lol data):** 2 of 24 aircraft around Constanța had degraded
  navigation. The day before, GPSJam showed the most affected areas over the sea, 65–150 km south-east of Constanța.

**What can go wrong** (most serious first)
1. Interference seen from the air can also reach ships and ground equipment: the same risks as situations 1 and 2.
2. **Time:** without an early signal, the port finds out only when a ship reports problems.
3. **False alarms:** some aircraft always report weak values (old equipment).

**What the operator sees in TrueSignal**
- The **Watch** page: aircraft around the site, the degraded ones marked on the map.
- **Yellow**: a few degraded aircraft. **Red**: many degraded aircraft, with at least 10 aircraft and 3 degraded. **Grey**: too few aircraft (at night).
- During a solar storm, the reason says "possibly natural cause" (situation 14).
- **Limits:** aircraft fly at altitude, on routes. **ADS-B does not see the ground**: small jamming in the port may not reach aircraft, and a degraded aircraft 200 km away does not mean jamming in the port.
- **Today:** the source is on the Watch page; its entry into the site colour and the correlation is not done yet.

**What to do in the first 15 minutes** (there is no dedicated section in the [plan](response-plan.en.md) yet; follow "warning", then "GNSS interference")
1. Look where the degraded aircraft are: over the port or far away.
2. Check the site's other sources for the same period.
3. If they are close and it lasts: tell the harbour master or grid dispatcher the area is probably affected.
4. If another source degrades in parallel, go to situation 12.

**For defence** [illustrative example]. For a unit flying drones on the coast, degraded aircraft along the sea edge are an
early warning, before its own drones lose position.

**For specialists.** `adsb/monitor.py` and `adsb/adsb.py` (adsb.lol `/v2/point`, default radius 150 NM). Degraded = NIC < 7
or NACp < 8 (the 14 CFR 91.227 minimums). Area share, corrected as GPSJam does: `(n_degraded − 1) / n_with_integrity`;
`warning` > 2 %, `alert` > 10 % with ≥ 10 aircraft and ≥ 3 degraded; `unknown` below 5 aircraft with integrity. Kp ≥ 5
(NOAA) adds `possible_natural_cause`; it does not lower the status. Well-made falsification keeps NIC/NACp good and is not
seen. ADS-B data is not authenticated. Attribution: "ADS-B data: adsb.lol, ODbL 1.0". See `adsb/README.md`, limits.

---

## 11. A source goes silent

**In short.** A source stops sending anything. Silence does not mean all is well. It is like a guard who stops answering
the radio: maybe the battery died, maybe something happened. TrueSignal then shows **grey (unknown)**, not the last green.

**What it looks like in reality**
- **24 November 2026:** Galileo authentication was switched off for a few planned hours ([GSC, notices](https://www.gsc-europa.eu/system-status/user-notifications-archived)).
  A system that treated a missing check as "ok" would have shown green.
- **Viasat, 2022:** 5,800 turbines kept producing, but the operator could no longer see them ([Power Technology](https://www.power-technology.com/news/enercon-turbine-disruption/)).
- **Poland, December 2025:** the farms kept producing but lost the link with the grid operator ([CERT Polska](https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/)).

**What can go wrong** (most serious first)
1. **Blindness:** the operator thinks they see the site but is looking at old data.
2. **Hidden attack:** jamming or a cut link first looks like plain silence.
3. **Time:** the problem is found only at the next visit.

**What the operator sees in TrueSignal**
- **The source turns grey (unknown)** after a time limit per source (for example 2 minutes for Galileo, 15 for field telemetry, 24 hours for Copernicus).
- A site cannot be green while one of its sources is grey.

**What to do in the first 15 minutes** ([plan: prolonged `unknown`](response-plan.en.md))
1. Treat the silent source as a problem.
2. Check the link: the module, the network, the external service.
3. For field telemetry: check the satellite pass schedule before declaring a problem.
4. If the silence overlaps with other alerts, inform the security officer.

**For defence** [illustrative example]. An observation post that stops reporting is not "quiet". It is unknown until contact.

**For specialists.** Contract: missing data means `unknown`, never `ok` (`contracts/README.md`). `STALE_DEFAULT_MIN` in
`dashboard/verdict.py`: galileo 2, kineis 15, cams 15, copernicus 1440, egnos 5, maritime 10080 minutes. Future times are
rejected (`MAX_FUTURE`). In the field, the kineis limit must be tuned to the real passes (`docs/threat-model.md` R3).

---

## 12. Several sources degrade together

**In short.** Each sign, on its own, can have a banal explanation. When several independent sources fail within the same
half hour, at the same site, it is something else. It is like several witnesses who do not know each other saying the
same thing.

**What it looks like in reality**
- **Novorossiysk, 2017:** every receiver said all was fine. The master confirmed the problem only by talking on VHF with
  three ships and seeing AIS targets with no radar echo ([MARAD 2017-005A](https://www.maritime.dot.gov/msci/2017-005a-black-sea-gps-interference), [Inside GNSS](https://insidegnss.com/reports-of-mass-gps-spoofing-attack-in-the-black-sea-strengthen-calls-for-pnt-backup/)).
  The correlation was done by a person, on board.
- **Gulf of Gdańsk, 2025:** falsification on one system and jamming on the others, at the same time ([Maritime Executive](https://maritime-executive.com/article/study-baltic-gps-disruption-comes-from-a-tactically-controlled-network)).

**What can go wrong** (most serious first)
1. **Unseen coordinated attack:** small alerts, handled separately by different people, without anyone seeing the whole picture.
2. **Slow reaction:** each team fixes its own alert while the area stays on unreliable navigation.
3. **Legal duties:** a significant, probably malicious incident, with a 24-hour deadline under NIS2 and CER.

**What the operator sees in TrueSignal**
- An **incident banner**: "Probable GNSS interference at [site]" or "Possible field compromise at [site]".
- **Medium confidence** with two sources, **high** with three. The banner shows the sources, since when each is degraded, and the plan.
- Two types today:
  - **GNSS interference**: Galileo, EGNOS and vessels without AIS (aircraft proposed);
  - **field compromise**: a rejected field message and an implausible sensor at the same site.

**What to do in the first 15 minutes** ([plan: GNSS interference](response-plan.en.md); for the field, [plan: Kineis](response-plan.en.md))
1. Open **one incident**, with the time of the first degraded source. Save the sheet of every affected site.
2. **All sites in the area** switch to non-satellite means, not only the site with the banner.
3. Inform the authority: VTS or harbour master (port), grid dispatcher (farm). Give the area, time, sources, confidence.
4. The security officer prepares the NIS2 early warning (24 hours).

**For defence** [illustrative example]. For the protection of a coastal installation, the banner is the moment the command
centre switches to contested-environment procedures instead of handling three small alarms separately.

**For specialists.** `correlate` in `dashboard/verdict.py`, `CORRELATION_RULES`: `gnss_interference` (galileo, egnos,
maritime; `maritime` counts as a delayed source, with its latest degraded pass) and `field_compromise` (kineis, cams).
Default window 30 minutes; ≥ 2 sources = `medium`, ≥ 3 = `high`. The site verdict does not change, the banner is added.
The drill checks `gnss_interference` at Constanța with `high` confidence (`drill/README.md`, step 4b). Proposed: `adsb`
in `gnss_interference` (`adsb/README.md`, integration note).

---

## 13. The system makes its own mistake, no attack

**In short.** Sometimes there is no attacker. The satellite system broadcasts wrong but genuine information. It is like a
station clock running slow: nobody broke it, but the trains leave at the wrong time.

**What it looks like in reality**
- **GPS, 26 January 2016:** a ground error shifted the time broadcast by several satellites by about 13 microseconds, for
  up to 12 hours ([GPS World, 24.02.2016](https://www.gpsworld.com/world-dodges-gps-bullet/)).
- **Galileo, 11–18 July 2019:** a ground fault degraded the service on all satellites for about a week ([DLR, 19.07.2019](https://www.dlr.de/en/latest/news/2019/03/20190719_european-galileo-satellite-navigation-systems-resumes-initial-services)).

**What can go wrong.** Alarms on equipment that depends on time; loss of service for days.

**What the operator sees in TrueSignal**
- If the system stops sending verifiable data: **grey**, as in situation 11.
- **A genuine error (the GPS 2016 case) is not visible today.** The data was authentic, so authentication does not help. Comparing GPS time with Galileo time is an idea for the pilot [inference].

**What to do in the first 15 minutes.** Follow the plan for the source that changed. Do not assume an attack.

**For defence** [illustrative example]. "Fault" or "attack" matters for escalation. TrueSignal puts the evidence next to
every status, so the decision is not taken on an assumption.

**For specialists.** OSNMA authenticates Galileo data, not its correctness. EGNOS tracks ranging errors, not UTC
parameters (`docs/research/incidents.md` 3.1, 7.1).

---

## 14. Solar storm

**In short.** The sun sometimes throws out particles that disturb the upper atmosphere. Satellite signals get through less
well, like light through fog. It is not an attack, but the effect can look similar.

**What it looks like in reality**
- **10–12 May 2024:** a strong storm stopped the vertical guidance of the American system equivalent to EGNOS, for over
  15 hours at Albuquerque ([FAA, DR 158](https://www.nstb.tc.faa.gov/Discrepancy%20Reports%20PDF/DR%20158%20Iono%20Activity%20May%2010%20-%2012%202024.pdf)).

**What can go wrong.** Lower accuracy, precision services unavailable for hours. The reverse risk: a storm used as an
excuse for real interference.

**What the operator sees in TrueSignal**
- For aircraft (situation 10): the reason says "possibly natural cause" when the storm index (Kp) is 5 or more. **The status is not lowered**: a storm does not hide a problem.
- For EGNOS: the system can declare itself unavailable (red or grey).

**What to do in the first 15 minutes.** Treat the status the same way. Note the storm as a possible explanation, not a
certain one. At Constanța's latitude a small storm rarely degrades navigation; the big storms are what matter.

**For specialists.** NOAA SWPC planetary Kp, 3-hour interval; G1 = Kp 5. Kp is global and says nothing about the local
ionosphere (`adsb/README.md`).

---

## Glossary

| Term | In plain words |
| --- | --- |
| **GNSS** | The common name for satellite systems that tell you where you are and what time it is (GPS, Galileo and others). |
| **Galileo** | The European satellite system for position and time, Europe's counterpart to GPS. |
| **OSNMA** | A digital seal Galileo puts on its messages, so the receiver knows a message really comes from Galileo. |
| **EGNOS** | A European service that watches GPS satellites and announces when one cannot be trusted. |
| **Copernicus** | The European Earth observation programme, with satellites that photograph and measure the planet. |
| **Sentinel** | The Copernicus satellites: some take photos (Sentinel-2), others see through clouds with radar (Sentinel-1). |
| **CAMS** | The Copernicus service that says, among other things, how much sunlight reaches a place at a given time. |
| **Kineis** | A network of small satellites through which a box in the field sends short messages, with no mobile network. |
| **AIS** | The system through which ships publicly announce their name, position and course. |
| **ADS-B** | The system through which aircraft announce their position and how sure they are of it. |
| **HMAC** | A secret signature on a message: only someone with the key can make it, and any change breaks it. |
| **"unknown"** | The grey status: we could not check, so we do not say it is fine. |
| **NIS2** | The EU law (in Romania, OUG 155/2024) that requires important operators to protect themselves and report cyber incidents. |
| **CER** | The EU law (in Romania, Law 294/2024) that requires critical infrastructure operators to withstand and recover from incidents. |
