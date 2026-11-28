---
name: TrueSignal
description: Integrity monitor for two Black Sea critical sites, read as a light list on a graphite ground.
colors:
  graphite-ground: "#111213"
  graphite-top: "#0C0D0E"
  graphite-panel: "#17181A"
  graphite-raised: "#1F2022"
  graphite-hover: "#242528"
  rule: "#2A2B2E"
  rule-strong: "#3A3C40"
  map-ground: "#141516"
  map-tint: "#808080"
  land: "#1E1F21"
  halo: "#0A0A0B"
  tooltip-ground: "#0F1011"
  bone: "#E8E8E5"
  muted: "#A4A6A9"
  faint: "#8A8C90"
  placeholder: "#8E9094"
  starboard-green: "#5DBE8A"
  port-red: "#EE5F50"
  special-yellow: "#E6B94F"
  unlit-grey: "#8F9296"
  vessel-violet: "#B3A3D6"
  focus-steel: "#C5CDD5"
  focus-rule: "#3F464E"
  alert-tint: "#231716"
  warn-tint: "#211E15"
  alert-rule: "#5E2B26"
  warn-rule: "#574C2A"
  alert-edge: "#3B2525"
  warn-edge: "#383324"
typography:
  verdict:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Segoe UI, sans-serif"
    fontSize: "2.7rem"
    fontWeight: 750
    lineHeight: 1
    letterSpacing: "0.01em"
  headline:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Segoe UI, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 650
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Segoe UI, sans-serif"
    fontSize: "1.27rem"
    fontWeight: 650
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Segoe UI, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Segoe UI, sans-serif"
    fontSize: "0.8rem"
    fontWeight: 600
    letterSpacing: "0.07em"
  data:
    fontFamily: "ui-monospace, SF Mono, Menlo, Consolas, monospace"
    fontSize: "0.8rem"
    fontWeight: 400
    fontFeature: "tnum"
rounded:
  tag: "3px"
  control: "6px"
  seg: "7px"
  plan: "8px"
  panel: "10px"
  pill: "999px"
spacing:
  gap: "20px"
  pad: "28px"
  gap-narrow: "12px"
  rail: "272px"
  topbar: "60px"
components:
  topbar:
    backgroundColor: "{colors.graphite-top}"
    textColor: "{colors.bone}"
    height: "60px"
    padding: "0 28px"
  seg-button:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.seg}"
    padding: "6px 13px"
  seg-button-pressed:
    backgroundColor: "{colors.graphite-raised}"
    textColor: "{colors.bone}"
  button:
    backgroundColor: "{colors.graphite-raised}"
    textColor: "{colors.bone}"
    rounded: "{rounded.control}"
    padding: "5px 11px"
  button-hover:
    backgroundColor: "{colors.graphite-hover}"
  card:
    backgroundColor: "{colors.graphite-panel}"
    textColor: "{colors.bone}"
    rounded: "{rounded.panel}"
  input:
    backgroundColor: "{colors.graphite-ground}"
    textColor: "{colors.bone}"
    typography: "{typography.data}"
    rounded: "{rounded.control}"
    padding: "7px 9px"
  drawer:
    backgroundColor: "{colors.graphite-panel}"
    width: "min(560px, 100vw)"
  sim-tag:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.tag}"
    padding: "0 5px"
---

# Design System: TrueSignal

## Overview

**Creative North Star: "The Light List"**

Every source is a navigation light with a characteristic. The screen is a graphite bridge: a neutral near-black ground with no hue, panels one tonal step lighter, bone text, and colour that comes only from the lights themselves. Each state is written as a word and drawn as a line form, so it reads on a projector, in greyscale, and to a colour-blind operator alike.

Two pages share the world. Sites leads with each site's verdict word, then the sources that drive it as light-list rows. Watch follows one target on a strip-chart recorder: every signal on one shared time axis, so coincidences read across lanes. Neither page uses a KPI-tile wall; density sits one step below the big answer.

**Key Characteristics:**
- Neutral graphite tonal layering, no hue in the ground, no decorative colour.
- Four states, each with a word, a colour, and a line form.
- System sans for language, mono only for times, coordinates, IDs and file:line.
- Row, map mark, and timeline lane light together on hover.
- Simulated, delayed, and missing data are always said aloud.

## Colors

A neutral graphite ground (near-black greys with no hue) carrying a small set of slightly desaturated signal lights. Every colour is a CSS custom property in `web/style.css` `:root`; the scripts (`app.js`, `watch.js`, `story.js`) read them through `getComputedStyle`, never hard-coded hex.

### Primary (the navigation lights)
- **Starboard Green** (ok): the only colour for a verified, fresh state. Line form F G, a steady bar.
- **Port Red** (alert): alert state. Line form Q R, quick 3px flashes that blink at 1s; the blink is off under reduced motion.
- **Special-Mark Yellow** (warning): warning state, delay and data-gap lines, thresholds on the strip chart. Line form Fl Y, long 12px flashes.
- **Unlit Grey** (unknown): a neutral grey, never green; missing, stale, or unpublished data. Line form Unlit, a dashed hollow outline.

### Secondary
- **Vessel Violet**: vessels without AIS and vessel search areas on the map. It is identity, not state; never used for a status.

### Tertiary
- **Focus Steel**: a pale, near-neutral steel for focus rings, links, text selection (on Focus Rule), sensor/box/analysis piece tags, the "now" line on time axes, the radius ring and centre cross on Watch maps.

### Neutral
- **Graphite Ground / Graphite Top / Graphite Panel / Graphite Raised / Graphite Hover**: the tonal steps from page, to top bar and rail, to panels, to pressed and selected, to hover.
- **Map Ground / Map Tint**: under the map tiles; a Map Tint overlay (#808080, colour blend, full opacity) turns the tiles fully grey so the map carries no hue of its own, and the tiles are dimmed with `brightness(.85)` to sit below the panels. **Land** fills the Story schematic map; **Halo** cuts map marks out of the tiles; **Tooltip Ground** sits under tooltips.
- **Rule / Rule Strong**: hairline dividers and control borders.
- **Bone / Muted / Faint**: primary text, secondary text and labels, tertiary text. Faint holds at least 4.5:1 on panels, so it is legal for small text. **Placeholder** is for input placeholders, lighter than a typed value.
- **Alert / Warn Tint, Rule and Edge**: the only tinted surfaces; incident strips, the overall verdict, freshness warnings and notices in a degraded state take the tint with the rule as border. The quieter edges outline a whole site panel or target header in alert or warning.

### Named Rules
**The Lights Only Rule.** Hue on screen comes from a navigation light or vessel violet; focus is a near-neutral steel. The ground, the map and everything else stay hueless grey. The satellite globe's earth, a dimmed photograph, is the one documented exception (see Satellite globe).

**The Unknown Is Never Green Rule.** Missing or stale data is Unlit grey, dashed and hollow. It never borrows the ok colour, on any mark, bar, or tag.

**The Written And Drawn Rule.** Every state appears as a word plus its line form (F G, Fl Y, Q R, Unlit); colour alone never carries state.

## Typography

**Body Font:** system sans (-apple-system, SF Pro Text, Helvetica Neue, Segoe UI)
**Data Font:** system mono (ui-monospace, SF Mono, Menlo, Consolas), tabular numerals

**Character:** Plain instrument lettering. The sans carries all language; mono appears only where a value must align or be copied.

Root size is 15px, rising to 18px at 1800px and wider so secondary text stays legible on a projector.

### Hierarchy
- **Verdict** (750, 2.7rem, 1, uppercase): the site verdict word, the screen's first answer.
- **Headline** (650, 1.5rem, 1.2): site names; the Watch target name runs at 1.6rem.
- **Title** (650, 1.27rem): drawer heading, brand name (700).
- **Body** (400, 1rem, 1.45): reasons, plan text (max 90ch), drawer copy at 1.07rem.
- **Label** (500-600, 0.8rem, 0.06-0.07em, uppercase): card headings, table headers, drawer section heads, top-bar value labels. Rail group heads drop to 0.74rem.
- **Data** (mono, 0.8-0.93rem, tabular): times, coordinates, IDs, MMSI, axis ticks, lane values, file:line, raw JSON.

### Named Rules
**The Mono For Data Rule.** Mono is for times, coordinates, identifiers and file:line only; it is never a display or heading face.

## Layout

A sticky 60px top bar, an optional notice band, then content with 20px gaps and 28px side padding (12px and 12px under 640px).

- **Sites:** two identical site panels on one shared grid (auto-fit, min 560px), then a 5fr map beside a 7fr timeline, then plans and records full width. One column under 1100px for the map row and under 640px for panels.
- **Watch:** a 272px sticky rail (300px at 1800px+) beside the main column: target header, 5fr map beside 7fr strip chart (stacked under 1300px), history table. Under 900px the target comes first and the rail follows it.
- Tables are full-width light-list rows with 20px cell padding on site panels and 12px in dense record tables; record tables scroll inside a 560px box with a sticky header.
- On narrow screens the verdict moves directly under the site name.

## Elevation & Depth

Flat tonal layering. Depth is a lighter graphite step and a hairline rule, not a shadow. Shadows appear only on things that float over the live page.

### Shadow Vocabulary
- **Drawer** (`box-shadow: -12px 0 32px rgba(0,0,0,.45)`): the details drawer over the page.
- **Tooltip** (`box-shadow: 0 8px 24px rgba(0,0,0,.5)`): map and chart tooltips.
- **Pressed underline** (`box-shadow: inset 0 -2px 0 bone`): the pressed seg button and the current page link.
- **Mark halo** (`box-shadow: 0 0 0 2px` halo): cuts small map marks out of the tiles.

### Named Rules
**The Flat Bridge Rule.** Panels and cards never cast shadows; only the drawer and tooltips, which float over a live page, do.

## Shapes

Gently rounded rectangles: panels and cards at 10px, plan rows at 8px, seg controls and incident strips at 7px, buttons and inputs at 6px, tags at 3px, chips as full pills. Borders are 1px hairlines. Map marks are circles (sites, sources, vessels) with border style carrying state: solid, dashed, dotted, or dashed hollow. Simulated source marks become rounded squares. Watch event marks use small squares and a rotated square for encounters.

## Components

### Top bar
- **Style:** graphite-top band with a bottom rule; brand, the Sites / Watch page switch, clock and data folder labels, Live/Drill/Mock and EN/RO seg controls, and the overall verdict.
- **Page switch:** a bordered pill group; the current page sits on graphite-raised with the bone underline.
- **Overall verdict:** bordered chip with its light; takes the alert or warn tint and rule when degraded. On Watch it is a link back to Sites.
- **Clock:** always shows whole: the time plus "UTC" at every width, the date only from 1680px; the title attribute carries the full stamp.
- **Responsive:** the bar sheds in steps. The data-folder meta shows only from 2200px; the brand subtitle hides below 1680px; below 1440px gaps drop to 16px, padding to 20px, seg and page buttons tighten and the "Overall" label hides; below 1140px the bar wraps to two rows.

### Seg control
- **Style:** a bordered strip of text buttons divided by hairlines, muted at rest, bone on hover.
- **Pressed:** graphite-raised with the 2px bone underline (`aria-pressed`). A small variant is used inside card heads and the add form.

### Buttons
- **Shape:** 6px radius, 1px strong rule border.
- **Default:** graphite-raised, bone text, 0.8rem; hover goes to graphite-hover with a faint border. Disabled at 50% opacity.
- **Icon button:** 30px square, borderless and muted until hover; inline SVG strokes at 16px.

### Cards
- **Style:** graphite-panel, 1px rule border, 10px radius, no shadow.
- **Head:** uppercase label heading, a muted hint, optional seg control, and collapse / maximise icon buttons. Collapsed cards keep only the head; the chevron rotates.

### Site panel and target header
- **Style:** graphite-panel card whose border takes the alert or warning edge when degraded. The site panel carries name, ID, verdict word with its characteristic, incident strip, and source rows. The Watch target header carries the name, mono IDs, counts, and a freshness line.

### Light-list tables
- **Style:** uppercase muted headers, rows divided by hairlines; first column a state cell (line form plus word, characteristic in mono below), then source and reason (two-line clamp), then age and since right-aligned.
- **States:** hover and "lit" rows take graphite-hover; the selected row takes graphite-raised with an inner hairline. Hovering a row lights its map mark and timeline lane; clicking opens the drawer.

### Details drawer
- **Style:** fixed right panel (up to 560px) below the top bar, not modal; the page stays live behind it. Sticky head, uppercase section heads, a definition grid, mono evidence rows, raw JSON in a bordered graphite-ground block.
- **Motion:** slides in 24px over 0.2s with an ease-out curve; none under reduced motion.

### Map marks
- **Sites:** 30px circles, 22% tinted fill, border style by state (solid ok, dashed warning, dotted alert, thin dashed hollow unknown).
- **Sources:** 22px badges (`web/marks.js`). **The glyph says what it is** (satellite: Galileo/OSNMA; broadcast arcs: EGNOS; framed picture: Copernicus image; envelope: Kineis message; sun: light sensor vs CAMS; aircraft and ship silhouettes for ADS-B and vessels); **colour and border say the state** (solid ok, dashed warning, dotted alert, thin dashed hollow unknown). Simulated sources are rounded-square badges. A legend lists every glyph.
- **Aircraft:** filled silhouettes, no badge: red for degraded and counted, green for normal (Watch), grey dashed outline for "degraded, not counted" (SIL 0, ADS-B v0/v1, always 0) and for aircraft without integrity.
- **Vessels:** violet ship silhouettes; near-path vessels get a violet ring. Paths are dashed bone, AIS gaps dashed yellow, search areas dashed violet, radius rings dashed focus steel.
- **Jamming area (ADS-B characterization):** a large circle in the state colour, dotted for alert, dashed for warning, 6% tint; drawn only for a compact area. It marks where the effect ends, never the jammer.
- **Zoom:** +/- buttons, keyboard, mouse wheel, and trackpad pinch centred on the cursor (ctrl+wheel; Safari gesture events); two-finger scroll pans. Only over the map: the page scrolls normally elsewhere.
- **Lit:** a 2px bone outline when the matching row or lane is hovered.

### Timeline and strip-chart lanes
- **Timeline (Sites):** one lane per source, state bands by duration in the light colour; unknown spans are dashed hollow grey. Mono axis, dashed focus-steel "now" line, "simulated" written under the lane label.
- **Strip chart (Watch):** ruled lanes on a shared time axis; series are thin 1.5px bone lines, reference series dashed muted, thresholds dashed yellow, unpublished spans dashed grey with a label. Events are ticks or duration bars in the light colour; simulated events are drawn as triangles instead of ticks. A time cursor follows the pointer across every lane; hovering a lane lights its marks on the map.

### Notices and freshness lines
- **Notice band:** full-width strip under the top bar, bold label then muted text; warnings take the warn tint with a yellow label (connection lost, no data, no plan, drill mode).
- **Freshness line:** inside the Watch target header, a bordered graphite-ground strip stating how delayed the data is; it takes the warn tint and rule when data is offline, failing, or unverified.

### Simulated tag
- **Style:** small uppercase muted text in a dashed hollow border (3px radius), set after any title, row, tooltip or drawer heading whose data is simulated.

### Watch rail and add form
- **Rail:** graphite-top column grouped by target kind under small uppercase heads; each item shows its current light, name, and a muted sub-line; current item on graphite-raised with an inner hairline; remove button appears on hover or focus.
- **Add form:** seg control for kind, mono inputs on graphite-ground with a strong rule border, placeholder-grey hints, focus-steel focus ring and caret, red border and message when invalid.

### Satellite globe (Sites)
- **Place:** a card in the right column under the timeline (`web/globe.js`); the map grows to the height of that column. Collapses like the other cards; full screen puts the globe left and the pass table, legend and replay strip in a side column.
- **Ground:** NASA Blue Marble in its natural colours, desaturated to about two thirds and darkened (a shader change, `GROUND` in `globe.js`), on Map Ground; a faint muted atmosphere. A deliberate exception to the Lights Only Rule, like the map's satellite tiles: the earth is a photograph, kept dim enough that the satellite icons and the site lights stay the brightest marks on it.
- **Satellites:** small inline-SVG icons, turned along the on-screen ground track (wings across the track). Kineis: Focus Steel nanosatellite, a cube with two dark solar panels (the field box's link, like the box piece tag). Sentinel-1C/1D: Vessel Violet radar satellite, body, one long solar wing and the SAR antenna as a plate along the track, a deliberate extension of violet from "vessels and vessel search areas" to "the radar that finds those vessels". Silhouette and colour both differ; a dark halo keeps them legible over land, cloud and sea. The legend, pass table and Sentinel-1 row use the same icons. Short fading trails behind each.
- **Coverage:** a dashed Focus Steel ring at 10° elevation and a dashed bone uplink line for each Kineis satellite that sees one of our places now. Site marks reuse `.mk-site` (state colour and border).
- **Text:** the pass table is a light-list table; only names, times and angles are mono (`tn()`). The clock over the globe is the real sky; in Drill and the demo modes it also says the site colours follow the page clock.
- **Replay strip:** passes as Focus Steel bands, the box's transmit window hatched bone and labelled "reception not confirmed"; a dashed steel cursor, like the timeline's "now".
- **Motion:** slow auto-rotation that stops on interaction and under reduced motion; rendering stops when the card is closed, off screen or the tab is hidden.

## Do's and Don'ts

### Do:
- **Do** write and draw every state: word plus F G, Fl Y, Q R, or Unlit line form.
- **Do** render missing or stale data as Unlit grey, dashed and hollow.
- **Do** mark every simulated record with the dashed simulated tag, or a triangle on the strip chart.
- **Do** say when data is delayed: the pass date on the chip, a freshness line, or a warn notice.
- **Do** light row, map mark, and lane together on hover.
- **Do** keep times, coordinates and IDs in tabular mono.
- **Do** limit blinking to the alert characteristic and stop it under reduced motion.

### Don't:
- **Don't** show unknown, missing, or stale data in green.
- **Don't** use hue that is not a navigation light or vessel violet; focus stays a near-neutral steel and the ground stays hueless (the dimmed earth on the satellite globe is the documented exception).
- **Don't** carry state by hue alone.
- **Don't** build KPI-tile walls or per-metric card grids.
- **Don't** put shadows on panels or cards.
- **Don't** add load choreography.
