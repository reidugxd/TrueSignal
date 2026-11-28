# GNSS jamming: what we see, what we don't (5-minute sheet)

For the question: "Do you detect the jamming type (spot, sweep, barrage)? On which bands? How?"
Romanian version: [jamming-faq.md](jamming-faq.md). Checked on 28 Nov 2026. Anything we could not verify is marked **[not verified]**.

## 1. The 30-second answer

> "No, today we don't see the jamming type. To see it you have to listen to the radio spectrum on site, and we don't have a
> receiver in the port yet. We see the **effects** of jamming, from independent sources: aircraft in the area lose the
> integrity of their GPS position on L1, 1575.42 MHz (ADS-B, real data), Galileo OSNMA authentication on E1 stops, and
> EGNOS flags satellites as unsafe. When at least two sources degrade in the same window, the dashboard says 'probable GNSS
> interference' at that site, since when, and how many aircraft are affected. The type (CW, chirp, noise) and where it
> comes from need a ground sensor: a receiver with an interference monitor, such as u-blox F9 or Septentrio, or an SDR.
> With 2–3 sensors we can also estimate where the source is. That's our next step."

In short: **we detect that interference exists and where users feel it; we don't classify the signal or locate the emitter.**

## 2. What we detect today

| Source | Band | Frequency | How we see it | Real or simulated |
| --- | --- | --- | --- | --- |
| ADS-B (`adsb/`) | GPS L1 (avionics use L1 C/A) | 1575.42 MHz | aircraft report NIC (integrity radius) and NACp (accuracy). Degraded = NIC < 7 or NACp < 8. Per area: `(degraded − 1) / aircraft with integrity`, `warning` > 2%, `alert` > 10% with at least 10 aircraft and 3 degraded. Kp (NOAA) flags a possible natural cause | **real** (adsb.lol + NOAA SWPC), 150 NM radius. On 28 Nov, 08:53 UTC: `warning`, 2 of 24 aircraft |
| Galileo OSNMA (`galileo/`) | Galileo E1-B | 1575.42 MHz | OSNMAlib checks the cryptographic tags of the navigation messages. Failure = `alert`; data that disappears after an `ok` counts as degradation in the correlation | **real, but not from the port:** a Septentrio recording (12 Dec 2025) and the galmon feed (the network's receivers). We have no receiver in Constanța |
| EGNOS (`egnos/`) | SBAS on L1 (GPS augmentation) | 1575.42 MHz | MT0 ("Don't use") or UDREI 15 ("Do Not Use") on a visible GPS satellite = `alert` | **simulated**, in the real EMS format, until the EDAS account is approved |
| Vessels without AIS (`maritime/`) | AIS is VHF, not GNSS | maritime VHF, AIS channels ≈ 162 MHz **[not verified against ITU-R M.1371]** | Sentinel-1 radar sees the ship but AIS doesn't declare it (Global Fishing Watch). **Indirect hint**, not a jamming measurement | **real**, but 3–5 days late |

**Correlation** (`dashboard/verdict.py`, function `correlate`): at one site, in a 30-minute window, at least 2 degraded
sources out of {`galileo`, `egnos`, `maritime`, `adsb`} give "probable GNSS interference". With 2 sources confidence is
`medium`, with 3 or more it is `high`. What it gives: the **site** (port or wind farm), **since when** (first degraded
event) and the **intensity** (how many sources, what share of aircraft, the positions of degraded aircraft on the map).

Honest limits of each source:
- **ADS-B** sees interference at aircraft altitude, not on the ground in the port. A small ground jammer may not reach aircraft.
- **OSNMA** today shows the mechanism: an `ok` on galmon means the signal received by the network is authentic, not that the
  signal in the port is clean.
- **EGNOS** says whether the GPS *system* can be trusted (satellites, clocks), as measured by EGNOS stations. **It does not
  see local jamming.** It helps separate "problem at the satellite" from "problem here".
- **Vessels without AIS** have many causes (AIS switched off, military ship, missed match). We use them only as a hint.

## 3. GNSS bands

| Signal | Centre frequency | Who uses it |
| --- | --- | --- |
| GPS L1 (C/A, L1C) | 1575.42 MHz | everyone: phones, ships, aircraft (certified avionics use GPS L1 C/A + SBAS L1 today) |
| Galileo E1 (OS, OSNMA) | 1575.42 MHz | same band as GPS L1. **OSNMA is only on E1-B** |
| GPS L2 (L2C) | 1227.60 MHz | professional and survey receivers (RTK) |
| GPS L5 | 1176.45 MHz | modern dual-frequency receivers; the band is reserved for aviation safety |
| Galileo E5a | 1176.45 MHz | same frequency as GPS L5; aviation's future DFMC SBAS (L1/E1 + L5/E5a) |
| Galileo E5b | 1207.14 MHz | multi-frequency receivers |
| Galileo E5 (AltBOC, E5a+E5b) | 1191.795 MHz | high-precision receivers |
| Galileo E6 | 1278.75 MHz | High Accuracy Service; in future, signal authentication (SAS, on E6-C) |

Sources: [Navipedia, GPS Signal Plan](https://gssc.esa.int/navipedia/index.php?title=GPS_Signal_Plan),
[Navipedia, Galileo Signal Plan](https://gssc.esa.int/navipedia/index.php/Galileo_Signal_Plan) (Table 1; Navipedia says
the ICD prevails). Primary documents: [Galileo OS SIS ICD v2.1](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo_OS_SIS_ICD_v2.1.pdf)
and [IS-GPS-705](https://archive.gps.gov/technical/icwg/IRN-IS-705J-003.pdf); the PDFs could not be read automatically, so
the frequencies come from Navipedia **[ICD not read by us]**. E1 = 1575.42 MHz is also confirmed in
[OSNMA SDD 1.0, §2.1.2.2](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-SDD_in_force.pdf).
EGNOS V3 adds the DFMC service on L1 and L5 for GPS and Galileo ([EUSPA](https://www.euspa.europa.eu/newsroom-events/news/egnos-v3-contracts));
the start date of the L5 service is unclear in the sources we found **[not verified]**.

**Why it matters to the customer:**
- Cheap jammers mostly hit L1 (see section 4). An L1-only receiver loses everything. A dual-frequency receiver
  (L1/E1 + L5/E5a) can keep one band **if** the jamming is on a single band.
- Military jamming can cover all bands: the InSpace balloon launched from Constanța (August 2024) measured jamming on L1,
  L2 and L5 ([Spire](https://spire.com/blog/space-reconnaissance/gnss-interference-report-black-sea-romanian-airspace/),
  single source). So two frequencies help, but they are no guarantee.
- Our advice for a terminal: a multi-frequency, multi-constellation receiver with OSNMA and an interference monitor. That
  is exactly the sensor in the roadmap.

## 4. Jamming types

| Type | What it does | On a spectrogram (frequency × time) | How it is detected | How common |
| --- | --- | --- | --- | --- |
| **Spot / CW** (continuous tone, narrowband) | a single strong tone on the signal frequency | a thin, fixed vertical line | AGC drops; a narrow peak in the spectrum; the receiver's CW indicator (u-blox `jamInd` is meant for CW). Easily removed with a notch filter | STRIKE3 has it as its own class ("narrow band at L1 carrier") **[relative frequency not verified]** |
| **Sweep / chirp** (tone sweeping the band) | a tone that rises linearly over part of the band and restarts, very fast and repeatedly (exact width and period **[not verified]**) | repeating sawtooth or triangle shapes | AGC drops; spectrum spread around L1; the spectrogram shows the shape and sweep period. A notch filter is not enough; wideband techniques are needed (Septentrio WBI) | **most common in cheap jammers** ("personal privacy devices"): of 18 commercial jammers tested, all used a swept tone, most a linear chirp ([Mitch et al., ION GNSS 2011](https://radionavlab.ae.utexas.edu/images/stories/files/papers/Signal%20Characteristics%20Civil%20GPS%20Jammers_Mitch.pdf); the shares come from a [GPS World](https://www.gpsworld.com/gnss-systeminnovation-know-your-enemy-12475/) summary). Triangular sweeps are "very commonly detected" in the STRIKE3 network ([Inside GNSS, 2018](https://insidegnss.com/gnss-solutions-july-august-2018/)) |
| **Barrage / wideband noise** | noise over the whole band (or several bands) | a wide, uniform band, continuous "fog" | AGC drops sharply; the noise floor rises across the band; C/N0 drops on all satellites at once. Hard to filter | typical of electronic-warfare equipment, more powerful. We have no figure for the Black Sea **[not verified]** |
| **Pulsed** | short, strong pulses | short, repeated horizontal lines | AGC and C/N0 jump periodically; pulse blanking | the usual source on L5/E5 is not an attack but aviation DME/TACAN beacons (962–1213 MHz) ([Politecnico di Torino, IET RSN 2013](https://iris.polito.it/retrieve/handle/11583/2525487/61749/IET-RSN.2013.0198.pdf)); it matters mostly at altitude |

What a chirp looks like on a spectrogram: a tone whose frequency rises linearly and then resets to the start, repeated
([Mitch et al., ION GNSS 2012, preprint](https://gps.mae.cornell.edu/Mitch_Civ_GPS_Jam_Sig_Track_Geo_IONGNSS_2012_preprint.pdf)).
From the same 2011 set (GPS World summary): all jammers hit L1, six also L2, none L5. We did not read the exact figures
(periods in µs, widths in MHz) in the original paper **[not verified]**.

The STRIKE3 reference threat set has five classes: wide fast-repeat sweep, narrowband signal at the L1 carrier, triangular
sweep, triangular-wave sweep and "tick" sweep ([Inside GNSS, 2018](https://insidegnss.com/gnss-solutions-july-august-2018/)).

### Jamming, spoofing, meaconing: how they differ

| | Jamming | Spoofing | Meaconing |
| --- | --- | --- | --- |
| What it does | drowns the signal in noise | sends fake GNSS signals so the receiver computes a different position or time | captures the real signal and rebroadcasts it with a delay |
| What the receiver sees | loses satellites, C/N0 drops, AGC drops, **no position** | a **valid but wrong** position; C/N0 often too good, abnormal AGC | shifted position and time; the navigation data is authentic |
| What TrueSignal sees today | ADS-B: NIC/NACp drop. OSNMA: data disappears (`unknown` after `ok`) | OSNMA: invalid tags = `alert` (if the attacker forges the data). ADS-B: only crude spoofing | **nothing from OSNMA**: the data is authentic, so it passes. Needs local timing measurements |

Sources: [EASA SIB 2022-02R4](https://ad.easa.europa.eu/blob/EASA_SIB_2022_02R4.pdf/SIB_2022-02R4_1) (jamming is
obvious, spoofing is harder to detect), [OSNMA Receiver Guidelines 1.3, Annex D](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-OSNMA-RX-Guidelines_in_force.pdf)
(AGC–C/N0 consistency, RAIM, time jumps), [Inside GNSS](https://insidegnss.com/osnma-necessary-but-not-sufficient-for-gnss-security/)
(real test: jamming, then rebroadcast, and the OSNMA receiver reports authenticated navigation). Details in
[research/technical.md](research/technical.md), section "Cele trei atacuri".

**Note:** jamming often comes **before** spoofing: the attacker jams so the receiver loses the real signal, then it locks
onto the fake one. A jamming episode is therefore a reason to check the position afterwards too.

## 5. What we don't do today, and why

- **We don't listen to the spectrum.** We have no GNSS receiver or SDR in Constanța (the hackathon hardware is an Arduino kit
  and a Kineis modem, no GNSS). Without radio samples there is no spectrogram, so no jamming type.
- **We don't measure the jammer's power or range.** That needs AGC and C/N0 from a receiver on site.
- **We don't locate the emitter.** Degraded aircraft positions show where interference is *felt*, not where the source is.
- **We don't reliably tell jamming from spoofing** when both happen. The verdict says "GNSS interference", not "chirp jamming".
- **We don't see meaconing.**
- **EGNOS is simulated** until EDAS approval. **OSNMA is not in the port**, it runs on a recording and on galmon.
- Why we didn't add an SDR anyway: our rule is "no transmissions, only recordings and simulations", and we had no GNSS
  receiving hardware at the hackathon. We chose real sources we could run today.

## 6. Roadmap

1. **Ground sensor, in the field box.** A multi-frequency receiver with OSNMA and an interference monitor:
   - u-blox ZED-F9P: OSNMA from HPG 1.50 firmware (L1/L2), `UBX-MON-RF` with AGC and a jamming indicator,
     **USD 259.95** for the SparkFun board ([SparkFun](https://www.sparkfun.com/sparkfun-gps-rtk2-board-zed-f9p-qwiic-gps-15136.html),
     [ZED-F9P integration manual](https://cdn.sparkfun.com/assets/learn_tutorials/2/7/8/1/ZED-F9P_IntegrationManual_UBX-18010802.pdf),
     [F9 HPG 1.32 interface description](https://cdn.sparkfun.com/assets/learn_tutorials/2/7/8/1/u-blox-F9-HPG-1.32_InterfaceDescription_UBX-22008968.pdf)).
     The ZED-F9T manual says the `jamInd` indicator is meant only for CW (narrowband) jamming; we did not check this for the
     F9P **[not verified on F9P]**. We did not check the `UBX-MON-SPAN` spectrum message **[not verified]**.
   - Septentrio mosaic-X5: OSNMA, AIM+ (notch filters for CW and narrowband, WBI for chirp and pulsed interference,
     spectrum view) ([Septentrio AIM+](https://www.septentrio.com/aim),
     [AIM+ application note](https://www.navtechgps.com/wp-content/uploads/assets/1/7/AIM_application_note_aim_WP.pdf)).
     **USD 719.95** for the SparkFun board, **EUR 1,195 excl. VAT** for the dev kit
     ([SparkFun](https://www.sparkfun.com/sparkfun-triband-gnss-rtk-breakout-mosaic-x5.html),
     [Septentrio](https://shop.septentrio.com/en/shop/mosaic-x5-devkit)).
   - SDR alternative: an SDR with an active GNSS antenna and a spectrogram. HackRF One covers 1 MHz – 6 GHz
     ([Great Scott Gadgets](https://greatscottgadgets.com/hackrf/one/)); we did not check the price. **Estimate:** tens to a
     few hundred euros for SDR plus antenna.
   - Order of price for a complete sensor (receiver, antenna, enclosure, power, uplink): **estimate, a few hundred to about
     EUR 1,500 per sensor**, excluding installation.
2. **Type classification.** From AGC, C/N0 and spectrum: CW, chirp, wideband or pulsed, following the STRIKE3 classes above.
   The receivers already output the indicators; we turn them into events under the same contract.
3. **Multi-sensor localization.** With time difference of arrival (TDOA): 2 sensors give a hyperbola, 3 give a point in
   the plane ([UNOOSA/ICG, 2016](https://www.unoosa.org/pdf/icg/2016/ess2016/03.pdf);
   [UT Austin, TDOA network](https://repositories.lib.utexas.edu/bitstream/2152/63273/2/tdoa_based_gnss_ils.pdf)).
   The cheap option uses signal strength and AGC from ordinary receivers, less precise
   ([Olsson et al., arXiv 2204.13974](https://arxiv.org/abs/2204.13974)). TDOA needs synchronized clocks across sensors.
4. **Same verdict.** The sensor becomes a new source (for example `rf`) with `site`, type and power in `details`. The
   correlation stays the same: local sensor plus ADS-B plus on-site OSNMA give `high` confidence, and the verdict sheet
   also states the type.

## 7. Likely expert questions

**"Can you tell a chirp from a barrage?"**
Not today. With the ground sensor, yes: a chirp has a repeating shape on the spectrogram, a barrage raises the noise floor
evenly. Septentrio receivers already treat them differently (notch vs. WBI).

**"On which band do you detect?"**
On L1/E1, 1575.42 MHz, through effects: ADS-B (avionics on GPS L1) and OSNMA (E1-B). EGNOS is on L1 too. On L2, L5, E5 and
E6 we see nothing today.

**"Isn't ADS-B just for aircraft? What does it have to do with the port?"**
It is a free, real interference sensor on L1, at altitude. It shows the area is being jammed now. It doesn't prove jamming
on the ground in the port; that's why we require at least two sources and want the local sensor.

**"If the jamming is local and small, do you see it?"**
Probably not without the ground sensor. ADS-B misses it if it doesn't reach aircraft, and today's OSNMA is not in the port.

**"How do you know it isn't a solar storm?"**
We read NOAA's Kp index. At Kp ≥ 5 the verdict notes "possible natural cause" but does not lower the status. EGNOS helps
too: if the problem is at the satellites, EGNOS sees it as well.

**"Doesn't OSNMA protect you against jamming?"**
No. OSNMA authenticates navigation data; it does not protect the signal. Under jamming, OSNMA data disappears; we treat that
disappearance after an `ok` as degradation. OSNMA helps against spoofing, not jamming, and does not catch meaconing.

**"How common is chirp vs. military jamming in the Black Sea?"**
We have no Black Sea figure by type. Studies of commercial jammers show almost all are chirp. The Constanța balloon (2024)
saw jamming on L1, L2 and L5, which suggests equipment more powerful than car jammers.

**"What does the sensor cost and how long will it take?"**
Receiver boards cost from about USD 260 (ZED-F9P) to about USD 720 (mosaic-X5). A complete sensor is an estimate of a few
hundred to about EUR 1,500. Integration into the verdict is a new source under the existing contract; we have not
estimated the duration.
