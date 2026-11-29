# Demo video (~2 min)

`./scripts/demo-video.sh` plays the scenes below in a new Chrome window; `--dry-run` prints them without opening anything.
The script prints each scene with its timestamp in the terminal: that is your cue for the next line.

How to record:
1. Press Cmd+Shift+5, choose "Record Selected Portion" or "Record Entire Screen" (the Chrome window opens only after the countdown), then click Record.
2. Run `./scripts/demo-video.sh` in Terminal, switch to Chrome during the 5 s countdown, and read the lines below as the scenes change.
3. When the terminal prints "gata", stop with the stop button in the menu bar (or Cmd+Ctrl+Esc).

The first run, macOS asks whether Terminal may control Google Chrome (Automation): click OK.

## Narration

| Time | Scene | Line |
|---|---|---|
| 00:00 | Sites, drill | "This is TrueSignal in a simulated crisis drill: two sites, a wind farm and a port, each checked by independent sources on one map and one timeline." |
| 00:14 | 3D globe, field test replay | "This is our real field test from 28 November: the box sent over 90 signed messages under real Kineis passes over Bucharest; reception on the platform is not yet confirmed." |
| 00:28 | Story 1, step 1 | "Story one, simulated: Mihai's wind farm at night. At 02:55, all normal." |
| 00:36 | Story 1, step 2 | "At 03:00 the SCADA link goes silent, and the station's GPS time starts to drift. Without us, it looks like an ordinary outage." |
| 00:44 | Story 1, step 3 | "TrueSignal compares GPS time with authenticated Galileo time and the separate signed box: the turbines are running, the time is wrong. Alert." |
| 00:52 | Story 1, step 4 | "By 03:33 the operator acts on signed evidence and stops trusting GPS, with a NIS2 report ready." |
| 01:01 | Story 2, step 1 | "Story two, also simulated: Ana's 30,000 tonnes of wheat leave Constanța for the Bosphorus." |
| 01:09 | Story 2, step 2 | "At night, 40 nautical miles out, the ship goes dark. To the owner, it looks like a tracker that lost signal." |
| 01:17 | Story 2, step 3 | "By 23:55 the signals disagree and TrueSignal flags a probable theft in progress." |
| 01:25 | Story 2, step 4 | "We don't stop the theft; we shorten the time to react and hand the owner a signed timeline." |
| 01:34 | Sites, live | "And this is live, on real public data: Galileo OSNMA authentication via galmon, aircraft GNSS integrity from ADS-B, and Copernicus Sentinel-2 checks." |
| 01:50 | 3D globe, live | "Real orbits, right now. The GNSS sensor box is a 2027 pilot; today TrueSignal checks the signals that already exist." |
