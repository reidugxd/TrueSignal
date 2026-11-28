# What can go wrong and what TrueSignal tells you

TrueSignal watches sites on the Romanian Black Sea coast (a wind farm in Dobrogea, a terminal in Constanța) and cargo ships leaving it.
It checks EU space data and field data, and gives each site one colour: **green** (checked, fine), **yellow** (doubtful),
**red** (check failed), **grey** (cannot check). **Grey is never shown as green.** The decision stays with people.

**Why it matters here.** In 2017, more than 20 ships near Novorossiysk were shown positions on land while a receiver rated
its fix "safe within 100 m" ([MARAD](https://www.maritime.dot.gov/msci/2017-006-global-gps-disruption)). This month, EASA
ranks the Bucharest flight region 6th for GNSS jamming and spoofing over the last 7 days
([EASA](https://www.easa.europa.eu/en/domains/air-operations/global-navigation-satellite-system-outages-and-alterations), data of 25.11.2026).
In 2022, about 5,800 wind turbines in Germany lost remote maintenance after a cyberattack on a satellite network
([BSI](https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Publikationen/Lageberichte/Lagebericht2022.pdf?__blob=publicationFile&v=8);
[Viasat](https://www.viasat.com/perspectives/corporate/2022/ka-sat-network-cyber-attack-overview/) confirmed the attack).

| What happens | What can go wrong | What TrueSignal tells you |
| --- | --- | --- |
| **Jamming**: noise drowns the satellite signal | ship or service boat loses position; precision work stops; clocks drift | Galileo **grey**: "no verified navigation", not green. *Today no receiver in the port; in a pilot, seen at once.* |
| **Falsified navigation data** | wrong position or time while equipment says all is fine | Galileo **red**, with the satellites that failed the check |
| **Falsified GPS signal, Galileo jammed** | the same, without any alarm on board | Galileo **grey** ("cannot confirm"), not "attack detected" |
| **Replay of the real signal** | wrong position from authentic data | **not caught by authentication alone**; only indirect hints from other sources |
| **EGNOS: "do not use satellite X"** | precision manoeuvre on a bad position | EGNOS **red**, which satellite. *Simulated today.* |
| **Altered satellite image** | wrong damage or situation report; evidence rejected | Copernicus **red**, which file changed. We check the seal, not the picture |
| **Forged field message** | false readings from a remote site | Kineis **red**: wrong signature; "possible probing" after 5 in an hour |
| **Old field message sent again** | the site looks fine when it is not | Kineis **red**: repeated message |
| **Sensor covered or moved** | genuine messages, false content | CAMS **red**: dark in daylight, compared with Copernicus sunlight |
| **Ship with AIS off** | hidden ship near terminal, cables or platforms | **yellow, never red**: radar sees it, AIS does not. Data 2–5 days old |
| **Aircraft report degraded navigation** | interference in the area before ships report it | Watch page: degraded aircraft on the map. **ADS-B does not see the ground** |
| **A source goes silent** | operator looks at old data | the source turns **grey** after its time limit |
| **Several sources degrade together** | a coordinated attack handled as small separate alarms | one **incident banner**, medium or high confidence, one response plan |

**What the operator does.** Every alert comes with first-15-minute steps from the [response plan](response-plan.en.md):
stop using satellite position and time, switch to radar, VHF, pilotage and the local clock, inform the harbour master
or grid dispatcher, save the verdict sheet. For a significant incident, the security officer has **24 hours** for the
NIS2 early warning; TrueSignal gives the time of the first alert and the evidence as a draft.

**Same picture for defence.** Drone teams, coastal logistics and installation protection use the same verdict: when to
stop trusting satellite position, and which sensor or image can still be trusted.

**What we do not claim.** We have no GNSS receiver in the port today: Galileo runs on real data from elsewhere or a
recording; EGNOS and field telemetry are simulated. Authentication does not catch replay on its own. ADS-B does not see
at ground level. We do not detect drones, locate transmitters or provide NIS2 compliance.

Details, real cases and sources: [scenarios.en.md](scenarios.en.md).
