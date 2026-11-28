/* TrueSignal: the satellites overhead, on a 3D globe (card #card-globe on the Sites page).
   Kineis (the field box's uplink) and Sentinel-1C/1D (Copernicus radar, the STS story) are propagated with SGP4
   (satellite.js) from local TLE files (web/tle/, refreshed by dashboard/tle.py), drawn with globe.gl (three.js),
   all served from this server: no request leaves the browser. Times on screen are Romania time (time.js).
   Uses the globals of app.js (S, t, esc, showTip, hideTip, ICON, $). */
import { twoline2satrec } from './vendor/satellite.js/io.js';
import { propagate, gstime } from './vendor/satellite.js/propagation.js';
import { eciToGeodetic, eciToEcf, ecfToLookAngles, degreesToRadians, radiansToDegrees } from './vendor/satellite.js/transforms.js';

const R_E = 6371; // km, globe.gl's radius unit
const MIN_EL = 10; // degrees: a Kineis pass counts from 10° elevation
const STEP = 30e3; // pass search step (ms); edges refined to 1 s
const HORIZON_H = 24;
const BUCHAREST = { id: 'bucharest', lat: 44.4268, lon: 26.1025 };
// the real event: 28 Nov 2026, the kit outside in Bucharest, 11:20–12:30 Romania time (UTC+2)
const REPLAY = { a: Date.UTC(2026, 10, 28, 9, 20), b: Date.UTC(2026, 10, 28, 10, 30), tx: [Date.UTC(2026, 10, 28, 9, 26), Date.UTC(2026, 10, 28, 10, 25)] };
const REPLAY_SPEED = 60; // 70 min in 70 s
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim();
const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
const C = { kineis: css('focus'), s1: css('vessel'), bone: css('text'), muted: css('muted') };
const GROUND = { sat: 0.66, gain: 0.6 }; // the earth texture: saturation kept (0 grey .. 1 natural) and brightness

const g = {
  sats: [], mode: 'live', simT: Date.now(), playing: false, timer: null, visible: true, globe: null,
  passes: null, passesAt: 0, rpPasses: null, stats: null, meta: null, hover: null, hoverXY: null, lastTrail: 0,
};
const stage = $('#gl-stage'), canvasEl = $('#gl-canvas');

// ---------- orbits ----------
async function loadTle() {
  const get = async (f) => { const r = await fetch('tle/' + f, { cache: 'no-store' }); if (!r.ok) throw new Error(`${f}: HTTP ${r.status}`); return r.text(); };
  const [k, s1, meta] = await Promise.all([get('kineis.txt'), get('sentinel1.txt'), get('meta.json').then(JSON.parse).catch(() => null)]);
  const parse = (txt, kind) => {
    const L = txt.replace(/\r/g, '').split('\n').filter((l) => l.trim());
    const out = [];
    for (let i = 0; i + 2 < L.length; i += 3) {
      const rec = twoline2satrec(L[i + 1], L[i + 2]);
      if (rec.error) continue;
      out.push({ name: L[i].trim(), kind, rec, epoch: (rec.jdsatepoch - 2440587.5 + (rec.jdsatepochF || 0)) * 864e5 });
    }
    return out;
  };
  g.sats = [...parse(k, 'kineis'), ...parse(s1, 'sentinel1')];
  g.meta = meta;
}
function geo(sat, ms) {
  const d = new Date(ms), pv = propagate(sat.rec, d);
  if (!pv || !pv.position) return null;
  const gd = eciToGeodetic(pv.position, gstime(d));
  return { lat: radiansToDegrees(gd.latitude), lng: radiansToDegrees(gd.longitude), h: gd.height, eci: pv.position, gmst: gstime(d) };
}
const obsOf = (s) => ({ latitude: degreesToRadians(s.lat), longitude: degreesToRadians(s.lon), height: 0.05 });
function elev(sat, obs, ms) {
  const d = new Date(ms), pv = propagate(sat.rec, d);
  if (!pv || !pv.position) return -90;
  return radiansToDegrees(ecfToLookAngles(obs, eciToEcf(pv.position, gstime(d))).elevation);
}
// passes of one satellite over several places, el >= MIN_EL, between a and b (ms): one propagation per step for all
// places; AOS/LOS refined by bisection to 1 s, the peak to 2 s
function satPasses(sat, placesIn, a, b) {
  const places = Array.isArray(placesIn) ? placesIn : [placesIn];
  const obs = places.map(obsOf), out = places.map(() => []), cur = places.map(() => null), prev = places.map(() => -90);
  const edge = (o, lo, hi, rising) => { while (hi - lo > 1e3) { const m = (lo + hi) / 2; ((elev(sat, o, m) >= MIN_EL) === rising ? (hi = m) : (lo = m)); } return hi; };
  for (let ms = a; ms <= b; ms += STEP) {
    const d = new Date(ms), pv = propagate(sat.rec, d);
    if (!pv || !pv.position) continue;
    const ecf = eciToEcf(pv.position, gstime(d));
    for (let i = 0; i < places.length; i++) {
      const e = radiansToDegrees(ecfToLookAngles(obs[i], ecf).elevation);
      if (e >= MIN_EL && prev[i] < MIN_EL) cur[i] = { sat, aos: ms === a ? a : edge(obs[i], ms - STEP, ms, true), max: e, tmax: ms };
      if (cur[i] && e > cur[i].max) { cur[i].max = e; cur[i].tmax = ms; }
      if (cur[i] && e < MIN_EL && prev[i] >= MIN_EL) { cur[i].los = edge(obs[i], ms - STEP, ms, false); out[i].push(cur[i]); cur[i] = null; }
      prev[i] = e;
    }
  }
  places.forEach((_, i) => { if (cur[i]) { cur[i].los = b; cur[i].openEnd = true; out[i].push(cur[i]); } });
  out.forEach((ps, i) => ps.forEach((p) => {
    for (let ms = Math.max(p.aos, p.tmax - STEP); ms <= Math.min(p.los, p.tmax + STEP); ms += 2e3) { const e = elev(sat, obs[i], ms); if (e > p.max) { p.max = e; p.tmax = ms; } }
  }));
  return Array.isArray(placesIn) ? out : out[0];
}
const yieldUI = () => new Promise((r) => setTimeout(r, 0));
// all passes over our places in [now - 1 h, now + 24 h], one satellite per macrotask so the page never stalls
async function computePasses() {
  const now = Date.now(), a = now - 3600e3, b = now + HORIZON_H * 3600e3;
  const places = [...placeList(), BUCHAREST];
  const res = Object.fromEntries(places.map((p) => [p.id, []]));
  for (const sat of g.sats) {
    const ps = sat.kind === 'sentinel1' ? places.filter((p) => p.id === 'constanta-terminal') : places;
    satPasses(sat, ps, a, b).forEach((list, i) => res[ps[i].id].push(...list));
    await yieldUI();
  }
  for (const k in res) res[k].sort((x, y) => x.aos - y.aos);
  g.passes = res; g.passesAt = now; g.passPlaces = places.map((p) => `${p.id}:${p.lat.toFixed(2)},${p.lon.toFixed(2)}`).join('|');
  g.stats = gapStats(res.bucharest.filter((p) => p.sat.kind === 'kineis' && p.aos >= now && p.aos < now + 864e5), now, now + 864e5);
  renderPasses();
}
// coverage over a window: number of passes, and the gaps between them (union of pass intervals)
function gapStats(ps, a, b) {
  const iv = ps.map((p) => [Math.max(p.aos, a), Math.min(p.los, b)]).sort((x, y) => x[0] - y[0]);
  const merged = [];
  for (const [s, e] of iv) { const l = merged[merged.length - 1]; if (l && s <= l[1]) l[1] = Math.max(l[1], e); else merged.push([s, e]); }
  const gaps = [];
  for (let i = 1; i < merged.length; i++) gaps.push((merged[i][0] - merged[i - 1][1]) / 60e3);
  gaps.sort((x, y) => x - y);
  const med = gaps.length ? (gaps.length % 2 ? gaps[(gaps.length - 1) / 2] : (gaps[gaps.length / 2 - 1] + gaps[gaps.length / 2]) / 2) : null;
  return { n: ps.length, med, max: gaps.length ? gaps[gaps.length - 1] : null, gaps };
}

// ---------- places: our sites from /api/state (same marks as the map), plus Bucharest in replay ----------
function placeList() {
  if (!S) return [];
  return S.sites.map((s) => ({ id: s.id, lat: s.lat, lon: s.lon, status: s.status, mobile: !!s.mobile }));
}
function siteEl(p) {
  const w = document.createElement('div');
  w.className = 'gl-mk' + ({ 'dobrogea-wind': ' up', bucharest: ' left' }[p.id] || '');
  const m = document.createElement('span');
  if (p.id === 'bucharest') { m.className = 'mk gl-kit'; } else {
    m.className = `mk mk-site${p.mobile ? ' mk-mobile' : ''} st-${p.status} c-${p.status}`;
    m.style.color = COLOR[p.status];
  }
  const lb = document.createElement('span');
  lb.className = 'gl-lbl'; lb.textContent = p.id === 'bucharest' ? t('gl_kit') : t('gl_short_' + p.id);
  w.title = p.id === 'bucharest' ? t('gl_kit') : siteName(p.id);
  w.append(m, lb);
  w.dataset.key = p.id === 'bucharest' ? '' : `site:${p.id}`;
  return w;
}
let htmlKey = '';
function updateHtml() {
  if (!g.globe) return;
  const ps = [...placeList(), ...(g.mode === 'replay' ? [BUCHAREST] : [])];
  const key = ps.map((p) => `${p.id}|${p.status}|${p.lat}|${p.lon}`).join(';') + S?.lang;
  if (key === htmlKey) return;
  htmlKey = key;
  g.siteData = ps.map((p) => ({ ...p, el: siteEl(p) }));
  pushHtml();
}
// one html layer for the site marks and the satellite icons; the datum objects stay the same, so globe.gl moves
// the existing elements instead of rebuilding them (hover keeps working across updates)
function pushHtml() { if (g.globe) g.globe.htmlElementsData([...(g.siteData || []), ...g.sats.filter((s) => s.now).map((s) => s.dat)]); }

// ---------- drawing ----------
// satellite icons, inline SVG in the kind's colour (currentColor); wings across the track, so "up" in the icon is the
// direction of travel. Kineis: a small cube with two solar panels. Sentinel-1: body, one long solar wing and the
// SAR antenna, a plate along the track.
const SAT_SVG = {
  kineis: `<svg viewBox="-12 -7 24 14" width="23" height="13" aria-hidden="true"><g stroke="currentColor" stroke-width="1.2" stroke-linejoin="round">
    <path d="M-4.6 0H-3M3 0H4.6" fill="none"/>
    <rect x="-11.4" y="-3.4" width="6.8" height="6.8" rx=".6" fill="#0A0A0B" fill-opacity=".55"/><rect x="4.6" y="-3.4" width="6.8" height="6.8" rx=".6" fill="#0A0A0B" fill-opacity=".55"/>
    <path d="M-8 -3.4V3.4M8 -3.4V3.4" fill="none" stroke-width=".9"/>
    <rect x="-3" y="-3" width="6" height="6" rx=".8" fill="currentColor"/></g></svg>`,
  sentinel1: `<svg viewBox="-15 -7.5 30 15" width="28" height="14" aria-hidden="true"><g stroke="currentColor" stroke-width="1.2" stroke-linejoin="round">
    <rect x="-14.4" y="-2.2" width="10.4" height="4.4" rx=".5" fill="#0A0A0B" fill-opacity=".55"/>
    <path d="M-10.9 -2.2V2.2M-7.5 -2.2V2.2" fill="none" stroke-width=".9"/><path d="M-4 0H-3" fill="none"/>
    <rect x="-3" y="-3.2" width="5.6" height="6.4" rx=".7" fill="currentColor"/>
    <rect x="3.8" y="-6.8" width="3.6" height="13.6" rx=".5" fill="currentColor"/>
    <path d="M3.8 -2.3H7.4M3.8 2.3H7.4" fill="none" stroke="#0A0A0B" stroke-opacity=".55" stroke-width=".9"/></g></svg>`,
};
const satIcon = (kind) => `<i class="gl-ico gl-ico-${kind === 'sentinel1' ? 's1' : 'k'}" aria-hidden="true">${SAT_SVG[kind]}</i>`;
function satEl(sat) {
  const w = document.createElement('div');
  w.className = `gl-sat ${sat.kind === 'sentinel1' ? 's1' : 'k'}`;
  const i = document.createElement('span');
  i.className = 'gl-sat-i'; i.innerHTML = SAT_SVG[sat.kind];
  w.append(i);
  const move = (e) => { g.hoverXY = [e.clientX, e.clientY]; showSatTip(sat, e.clientX, e.clientY); };
  i.addEventListener('pointerenter', (e) => { g.hover = { sat }; w.classList.add('hot'); move(e); });
  i.addEventListener('pointermove', move);
  i.addEventListener('pointerleave', () => { if (g.hover?.sat === sat) g.hover = null; w.classList.remove('hot'); hideTip(); });
  // a drag that starts on an icon still turns the globe (the controls listen on the canvas under it)
  i.addEventListener('pointerdown', (e) => { const cv = canvasEl.querySelector('canvas'); if (cv) cv.dispatchEvent(new PointerEvent('pointerdown', e)); });
  i.addEventListener('wheel', (e) => { const cv = canvasEl.querySelector('canvas'); if (cv) { e.preventDefault(); cv.dispatchEvent(new WheelEvent('wheel', e)); } }, { passive: false });
  return w;
}
// turn each icon along its ground track as it appears on screen: the projected step to its position 20 s later
function orient() {
  if (!g.globe) return;
  for (const s of g.sats) {
    if (!s.now || !s.ahead || !s.dat) continue;
    const a = g.globe.getScreenCoords(s.now.lat, s.now.lng, s.now.h / R_E), b = g.globe.getScreenCoords(s.ahead.lat, s.ahead.lng, s.ahead.h / R_E);
    if (!a || !b || (Math.abs(b.x - a.x) < 1e-3 && Math.abs(b.y - a.y) < 1e-3)) continue;
    s.dat.el.firstChild.style.transform = `rotate(${(Math.atan2(b.y - a.y, b.x - a.x) + Math.PI / 2).toFixed(3)}rad)`;
  }
}
let orientQueued = false;
const orientSoon = () => { if (!orientQueued) { orientQueued = true; requestAnimationFrame(() => { orientQueued = false; orient(); }); } };
function footprint(lat, lng, hKm) {
  const e = degreesToRadians(MIN_EL), lam = Math.acos((R_E * Math.cos(e)) / (R_E + hKm)) - e; // Earth central angle at 10° elevation
  const φ1 = degreesToRadians(lat), λ1 = degreesToRadians(lng), pts = [];
  for (let i = 0; i <= 96; i++) {
    const brg = (i / 96) * 2 * Math.PI;
    const φ2 = Math.asin(Math.sin(φ1) * Math.cos(lam) + Math.cos(φ1) * Math.sin(lam) * Math.cos(brg));
    const λ2 = λ1 + Math.atan2(Math.sin(brg) * Math.sin(lam) * Math.cos(φ1), Math.cos(lam) - Math.sin(φ1) * Math.sin(φ2));
    pts.push([radiansToDegrees(φ2), radiansToDegrees(λ2), 0.004]);
  }
  return pts;
}
// which Kineis satellites are above 10° over a place right now
function inView(place, ms) {
  const obs = obsOf(place), out = [];
  for (const s of g.sats) if (s.kind === 'kineis') { const e = elev(s, obs, ms); if (e >= MIN_EL) out.push({ sat: s, el: e }); }
  return out.sort((a, b) => b.el - a.el);
}
function frame() {
  if (!g.sats.length) return;
  const ms = g.simT;
  for (const s of g.sats) {
    const p = geo(s, ms);
    s.now = p; s.ahead = p && geo(s, ms + 20e3);
    if (!p) continue;
    if (!s.dat) s.dat = { sat: s, el: satEl(s) };
    Object.assign(s.dat, { lat: p.lat, lon: p.lng, alt: p.h / R_E });
  }
  pushHtml(); orientSoon();
  // paths: short trail behind each satellite, coverage rings and uplink lines for the Kineis satellites over our places
  const places = [...placeList(), ...(g.mode === 'replay' ? [BUCHAREST] : [])];
  const seen = new Map();
  for (const p of places) for (const v of inView(p, ms)) { if (!seen.has(v.sat)) seen.set(v.sat, []); seen.get(v.sat).push(p); }
  if (g.hover?.sat?.kind === 'kineis' && !seen.has(g.hover.sat)) seen.set(g.hover.sat, []);
  const seenKey = [...seen.keys()].map((s) => s.name).join(',');
  // live: trails move under a pixel a second, so the path layer is rebuilt every 5 s (or when coverage changes)
  const rebuild = g.mode === 'replay' || ms - g.lastTrail > 5e3 || seenKey !== g.seenKey || ms < g.lastTrail;
  g.seen = seen; g.seenKey = seenKey;
  const paths = [];
  const trailMin = g.mode === 'replay' ? 7 : 6;
  if (rebuild) for (const s of g.sats) {
    const pts = [];
    for (let k = trailMin * 2; k >= 0; k--) { const q = geo(s, ms - k * 30e3); if (q) pts.push([q.lat, q.lng, q.h / R_E]); }
    const col = s.kind === 'kineis' ? C.kineis : C.s1;
    paths.push({ pts, color: [rgba(col, 0), rgba(col, s.kind === 'kineis' ? 0.34 : 0.75)], dash: false });
  }
  if (rebuild) for (const [s, ps] of seen) {
    paths.push({ pts: footprint(s.now.lat, s.now.lng, s.now.h), color: rgba(C.kineis, 0.55), dash: true });
    for (const p of ps) paths.push({ pts: [[p.lat, p.lon, 0.002], [s.now.lat, s.now.lng, s.now.h / R_E]], color: rgba(C.bone, 0.75), dash: true, link: true });
  }
  if (g.globe && rebuild) { g.globe.pathsData(paths); g.lastTrail = ms; }
  renderClock();
  if (g.mode === 'replay') renderReplay(); else renderPasses();
  if (g.hover && g.hoverXY) showSatTip(g.hover.sat, ...g.hoverXY);
}

// ---------- text: pass table, foot, replay strip ----------
// a translated sentence whose values (names, times, angles) are set in mono, the words in the sans (Mono For Data Rule)
const tn = (key, vars) => esc(T[key] ?? key).replace(/\{(\w+)\}/g, (m, k) => (k in vars ? `<span class="num">${esc(vars[k])}</span>` : m));
const dtStr = (min) => { const n = Math.max(1, Math.round(min)); return n < 60 ? t('gl_min', { n }) : t('gl_hmin', { h: Math.floor(n / 60), m: n % 60 }); };
const short = (name) => name.replace(/^KINEIS-/, '').replace(/^SENTINEL-/, 'S');
function nextPass(placeId, kind, ms) {
  return (g.passes?.[placeId] || []).find((p) => p.sat.kind === kind && p.aos > ms) || null;
}
function renderPasses() {
  const el = $('#gl-passes');
  if (!S || !g.sats.length) return;
  if (!g.passes) { setHTML(el, `<p class="gl-wait">${esc(t('gl_loading'))}</p>`); return; }
  const ms = g.simT;
  const rows = placeList().map((p) => {
    const v = inView(p, ms)[0], np = nextPass(p.id, 'kineis', ms);
    const cur = v && (g.passes[p.id] || []).find((q) => q.sat === v.sat && q.aos <= ms && q.los >= ms);
    const now = v ? `<span class="gl-on">${satIcon('kineis')}<span>${tn('gl_in_view', { sat: v.sat.name, el: Math.round(v.el) })}</span></span>${cur ? `<small>${tn('gl_until', { t: hm(cur.los) })}</small>` : ''}`
      : `<span class="muted">${esc(t('gl_none'))}</span>`;
    const next = np ? `<span>${tn('gl_next', { dt: dtStr((np.aos - ms) / 60e3), sat: np.sat.name, el: Math.round(np.max) })}</span><small>${tn('gl_next_at', { t: hm(np.aos) })}</small>`
      : `<span class="muted">${esc(t('gl_next_none', { h: HORIZON_H }))}</span>`;
    return `<tr data-key="site:${esc(p.id)}"><td><span class="gl-site"><span class="lg-site${p.mobile ? ' lg-mobile' : ''}" style="border-color:${COLOR[p.status]};background:color-mix(in srgb, ${COLOR[p.status]} 22%, transparent)" aria-hidden="true"></span>${esc(siteName(p.id))}</span></td><td>${now}</td><td>${next}</td></tr>`;
  }).join('');
  const s1 = (g.passes['constanta-terminal'] || []).filter((p) => p.sat.kind === 'sentinel1' && p.aos > ms).slice(0, 2);
  const s1txt = s1.length ? s1.map((p) => tn('gl_s1_next', { sat: p.sat.name, dt: dtStr((p.aos - ms) / 60e3), t: hm(p.aos), el: Math.round(p.max) })).join('<span class="gl-sep">·</span>') : esc(t('gl_next_none', { h: HORIZON_H }));
  setHTML(el, `<table class="gl-tbl"><thead><tr><th>${esc(t('gl_th_site'))}</th><th>${esc(t('gl_th_now'))}</th><th>${esc(t('gl_th_next'))}</th></tr></thead><tbody>${rows}</tbody></table>
    <div class="gl-s1">${satIcon('sentinel1')}<b>${esc(t('gl_s1_row'))}</b><span>${s1txt}</span><span class="gl-note">${esc(t('gl_s1_note'))}</span></div>`);
}
function renderFoot() {
  if (!S) return;
  const st = g.stats, m = g.meta;
  const oldest = g.sats.length ? Math.min(...g.sats.map((s) => s.epoch)) : null;
  const ageH = oldest ? (Date.now() - oldest) / 3600e3 : null;
  const age = ageH == null ? '–' : ageH < 48 ? `${Math.round(ageH)} h` : `${Math.round(ageH / 24)} d`;
  const stats = st && st.n ? `<div class="gl-stats">${tn('gl_stats', { n: st.n, med: Math.round(st.med), max: Math.round(st.max) })}</div>` : '';
  const old = ageH != null && ageH > 72 ? `<div class="gl-old">${esc(t('gl_tle_old'))}</div>` : '';
  setHTML($('#gl-foot'), `${stats}<div>${tn('gl_tle_age', { t: m?.fetched_utc ? full(m.fetched_utc).slice(0, 16) : '–', age })}</div>${old}<div class="attr">${esc(t('gl_attr'))}</div>`);
}
function renderClock() {
  // the sky is always real time; in Drill and the demo modes the site colours follow the page's own clock, so say so
  const hms = full(g.simT).slice(11, 19), el = $('#gl-clock');
  if (g.mode === 'replay') el.textContent = t('gl_rp_clock', { t: hms });
  else if (S && S.clock !== 'wall') el.innerHTML = `${tn('gl_clock_sky', { t: hms })}<small>${esc(t('gl_clock_' + S.clock))}</small>`;
  else el.textContent = `${hms} ${t('tz')}`;
}
function renderLegend() {
  setHTML($('#gl-legend'), `<span>${satIcon('kineis')}${esc(t('gl_lg_kineis'))}</span><span>${satIcon('sentinel1')}${esc(t('gl_lg_s1'))}</span>
    <span><i class="gl-ring" aria-hidden="true"></i>${esc(t('gl_lg_cov'))}</span><span><i class="lg-site gl-lg-site" aria-hidden="true"></i>${esc(t('gl_lg_site'))}</span>`);
}
// replay strip: the four computed passes over Bucharest and the box's transmit window, on one time axis
function renderReplay() {
  const box = $('#gl-replay');
  if (!g.rpPasses) return;
  const W = Math.max(box.clientWidth - 32, 300), LW = W < 520 ? 112 : 150, x = (v) => LW + ((v - REPLAY.a) / (REPLAY.b - REPLAY.a)) * (W - LW - 8);
  let lastX = -1e9, row = 0;
  const bands = g.rpPasses.map((p) => {
    const mid = (x(p.aos) + x(p.los)) / 2;
    row = mid - lastX < 64 ? 1 - row : 0; lastX = mid;
    return `<g><rect x="${x(p.aos).toFixed(1)}" y="4" width="${(x(p.los) - x(p.aos)).toFixed(1)}" height="14" rx="2" class="rp-pass"/>
    <text x="${mid.toFixed(1)}" y="${31 + row * 12}" text-anchor="middle" class="rp-lbl">${esc(short(p.sat.name))} ${Math.round(p.max)}°</text>
    <title>${esc(`${p.sat.name} ${hm(p.aos)}–${hm(p.los)}, max ${Math.round(p.max)}°`)}</title></g>`;
  }).join('');
  let axis = '';
  const tickStep = (W - LW) / 7 < 52 ? 20 : 10;
  for (let v = REPLAY.a; v <= REPLAY.b; v += tickStep * 60e3) axis += `<line x1="${x(v)}" x2="${x(v)}" y1="0" y2="78" class="rp-grid"/><text x="${x(v)}" y="92" text-anchor="middle" class="rp-axis">${hm(v)}</text>`;
  const cx = x(Math.min(Math.max(g.simT, REPLAY.a), REPLAY.b)).toFixed(1);
  setHTML(box, `<div class="rp-head"><button type="button" class="btn" id="rp-play">${g.playing ? ICON_PAUSE : ICON_PLAY}<span>${esc(t(g.playing ? 'gl_pause' : 'gl_play'))}</span></button>
      <b>${esc(t('gl_rp_title'))}</b><span class="num rp-now">${esc(full(g.simT).slice(11, 19))}</span></div>
    <svg class="rp-svg" width="${W}" height="100" role="img" aria-label="${esc(t('gl_rp_title'))}">
      <defs><pattern id="rp-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2" height="6" fill="${C.bone}"/></pattern></defs>
      ${axis}<text x="0" y="15" class="rp-lane">${esc(t('gl_rp_lane_k'))}</text><text x="0" y="68" class="rp-lane">${esc(t('gl_rp_lane_box'))}</text>
      ${bands}
      <rect x="${x(REPLAY.tx[0])}" y="58" width="${x(REPLAY.tx[1]) - x(REPLAY.tx[0])}" height="12" fill="url(#rp-hatch)" opacity=".55"/>
      <rect x="${x(REPLAY.tx[0])}" y="58" width="${x(REPLAY.tx[1]) - x(REPLAY.tx[0])}" height="12" fill="none" stroke="${C.bone}" stroke-dasharray="3 2" opacity=".8"/>
      <line x1="${cx}" x2="${cx}" y1="0" y2="80" class="rp-cur"/>
    </svg>
    <div class="legend rp-legend"><span><i class="rp-sw-pass" aria-hidden="true"></i>${esc(t('gl_rp_lane_k'))}</span><span><i class="rp-sw-tx" aria-hidden="true"></i>${esc(t('gl_rp_tx'))}</span></div>
    <p class="gl-note">${esc(t('gl_rp_note'))}</p>`);
  box.dataset.lw = LW; box.dataset.w = W;
}
const sv = (d) => `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const ICON_PLAY = sv('<path d="M5 3.5v9l7-4.5z" fill="currentColor"/>');
const ICON_PAUSE = sv('<path d="M5.5 3.5v9M10.5 3.5v9"/>');
const ICON_HOME = sv('<circle cx="8" cy="8" r="5.5"/><path d="M8 1v3M8 12v3M1 8h3M12 8h3"/>');

// ---------- hover tooltip (the page's own .tip, like the map) ----------
function showSatTip(sat, x, y) {
  const ms = g.simT, p = sat.now;
  let line = '';
  const over = placeList().concat(g.mode === 'replay' ? [BUCHAREST] : []).map((pl) => ({ pl, e: elev(sat, obsOf(pl), ms) })).filter((o) => o.e >= MIN_EL).sort((a, b) => b.e - a.e);
  const nm = (pl) => (pl.id === 'bucharest' ? t('gl_kit_gen') : t('site_gen_' + pl.id));
  if (over.length) line = t('gl_tip_now', { site: nm(over[0].pl), el: Math.round(over[0].e) });
  else {
    const target = sat.kind === 'sentinel1' ? 'constanta-terminal' : g.mode === 'replay' ? 'bucharest' : (placeList().find((q) => q.mobile) || placeList()[0])?.id;
    const np = (g.mode === 'replay' ? g.rpAll : g.passes?.[target] || []).find((q) => q.sat === sat && q.aos > ms);
    if (target && np) line = t('gl_tip_next', { site: target === 'bucharest' ? t('gl_kit') : siteName(target), when: `${dtStr((np.aos - ms) / 60e3)} (${hm(np.aos)})` });
  }
  showTip(`<div class="tip-h"><span class="num">${esc(sat.name)}</span><span class="muted">${esc(sat.kind === 'kineis' ? 'Kineis' : 'Copernicus')}</span></div>
    <div class="tip-r">${esc(t(sat.kind === 'kineis' ? 'gl_lg_kineis' : 'gl_lg_s1'))} · ${esc(t('gl_tip_alt', { km: Math.round(p.h) }))}</div>${line ? `<div style="margin-top:4px">${esc(line)}</div>` : ''}`, x, y);
}

// ---------- the globe ----------
function webgl() { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; } }
function buildGlobe() {
  if (typeof Globe !== 'function' || !webgl()) { const m = $('#gl-msg'); delete m.dataset.t; m.textContent = t('gl_nogl'); m.hidden = false; return; }
  const dpr = Math.min(devicePixelRatio || 1, 2);
  const gl = new Globe(canvasEl, { rendererConfig: { antialias: true, alpha: true, powerPreference: 'high-performance' }, animateIn: false })
    .width(canvasEl.clientWidth).height(canvasEl.clientHeight)
    .backgroundColor('rgba(0,0,0,0)')
    .globeImageUrl('vendor/nasa/blue-marble-2004-11-4096.jpg')
    .showAtmosphere(true).atmosphereColor(C.muted).atmosphereAltitude(0.12)
    .showGraticules(false)
    .pathPoints('pts').pathPointLat((p) => p[0]).pathPointLng((p) => p[1]).pathPointAlt((p) => p[2])
    .pathColor('color').pathStroke((d) => (d.link ? 1 : d.dash ? 1.2 : 1.3)).pathResolution(2)
    .pathDashLength((d) => (d.dash ? (d.link ? 0.04 : 0.012) : 1)).pathDashGap((d) => (d.dash ? (d.link ? 0.03 : 0.01) : 0)).pathDashAnimateTime(0)
    .pathTransitionDuration(0)
    .htmlElement('el').htmlLat('lat').htmlLng('lon').htmlAltitude((d) => d.alt ?? 0.005).htmlTransitionDuration(0)
    .onGlobeReady(() => {
      const msg = $('#gl-msg'); if (msg.dataset.t) { msg.hidden = true; delete msg.dataset.t; }
      // Blue Marble in its own colours, a little desaturated and darkened so it sits in Graphite Neutral and the
      // satellite icons and site lights stay the brightest things on the globe (DESIGN.md, Satellite globe)
      const mat = gl.globeMaterial();
      mat.shininess = 4;
      mat.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
  float lum = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
  diffuseColor.rgb = vec3(0.02) + mix(vec3(lum), diffuseColor.rgb, ${GROUND.sat.toFixed(2)}) * ${GROUND.gain.toFixed(2)} * (1.0 - 0.3 * lum);`); };
      mat.needsUpdate = true;
    });
  gl.renderer().setPixelRatio(dpr);
  const ctl = gl.controls();
  ctl.autoRotate = !reduced.matches; ctl.autoRotateSpeed = 0.18; ctl.enableDamping = true; ctl.dampingFactor = 0.08;
  ctl.minDistance = 140; ctl.maxDistance = 520; ctl.rotateSpeed = 0.6; ctl.zoomSpeed = 0.7;
  ctl.addEventListener('start', () => { ctl.autoRotate = false; clearTimeout(g.idle); });
  ctl.addEventListener('end', () => { clearTimeout(g.idle); if (!reduced.matches && g.mode === 'live') g.idle = setTimeout(() => { ctl.autoRotate = true; }, 30e3); });
  ctl.addEventListener('change', orientSoon);
  gl.pointOfView({ lat: 38, lng: 30, altitude: 2.15 }, 0);
  g.globe = gl;
  canvasEl.addEventListener('pointermove', (e) => { g.hoverXY = [e.clientX, e.clientY]; if (g.hover) showSatTip(g.hover.sat, e.clientX, e.clientY); });
  canvasEl.addEventListener('pointerleave', () => { g.hoverXY = null; g.hover = null; hideTip(); });
  new ResizeObserver(() => { if (canvasEl.clientWidth && canvasEl.clientHeight) gl.width(canvasEl.clientWidth).height(canvasEl.clientHeight); }).observe(canvasEl);
}
function home(ms = 900) {
  if (!g.globe) return;
  const d = reduced.matches ? 0 : ms;
  g.globe.pointOfView(g.mode === 'replay' ? { lat: 40, lng: 26, altitude: 1.55 } : { lat: 38, lng: 30, altitude: 2.15 }, d);
}

// ---------- time and the render budget ----------
// live: real time, positions once a second (a LEO satellite moves well under a pixel per second here);
// replay: 60x, ten updates a second. Nothing runs while the tab is hidden, the card is closed or off screen.
function schedule() {
  clearInterval(g.timer); g.timer = null;
  const run = g.visible && !document.hidden && !$('#card-globe').classList.contains('closed');
  if (g.globe) run ? g.globe.resumeAnimation() : g.globe.pauseAnimation();
  if (!run || !g.sats.length) return;
  const iv = g.mode === 'replay' && g.playing ? 100 : 1000;
  g.timer = setInterval(tick, iv);
  tick();
}
function tick() {
  if (g.mode === 'live') {
    g.simT = Date.now();
    const places = placeList().map((p) => `${p.id}:${p.lat.toFixed(2)},${p.lon.toFixed(2)}`).join('|') + '|bucharest:44.43,26.10';
    if (!g.computing && S && (!g.passes || Date.now() - g.passesAt > 15 * 60e3 || places !== g.passPlaces)) { g.computing = true; computePasses().finally(() => { g.computing = false; renderFoot(); }); }
  } else if (g.playing) {
    g.simT += 100 * REPLAY_SPEED;
    if (g.simT >= REPLAY.b) { g.simT = REPLAY.b; g.playing = false; schedule(); }
  }
  frame();
}
function setMode(m) {
  g.mode = m;
  for (const b of document.querySelectorAll('#gl-mode button')) b.setAttribute('aria-pressed', b.dataset.glmode === m);
  $('#gl-replay').hidden = m !== 'replay';
  $('#gl-passes').hidden = m === 'replay';
  const ctl = g.globe?.controls();
  if (m === 'replay') {
    if (!g.rpPasses) {
      const all = []; for (const s of g.sats) if (s.kind === 'kineis') all.push(...satPasses(s, BUCHAREST, REPLAY.a, REPLAY.b));
      all.sort((a, b) => a.aos - b.aos);
      g.rpAll = all; g.rpPasses = all;
    }
    g.simT = REPLAY.a; g.playing = true;
    if (ctl) ctl.autoRotate = false;
  } else {
    g.playing = false; g.simT = Date.now();
    if (ctl) ctl.autoRotate = !reduced.matches;
  }
  htmlKey = ''; updateHtml(); home(); schedule();
}

// ---------- controls ----------
document.addEventListener('click', (e) => {
  const mb = e.target.closest('#gl-mode button');
  if (mb) { if (mb.dataset.glmode !== g.mode) setMode(mb.dataset.glmode); return; }
  if (e.target.closest('#gl-home')) return home();
  if (e.target.closest('#rp-play')) {
    if (g.simT >= REPLAY.b) g.simT = REPLAY.a;
    g.playing = !g.playing; schedule(); return;
  }
  if (e.target.closest('#gl-full')) {
    const card = $('#card-globe');
    if (document.fullscreenElement) return document.exitFullscreen();
    if (card.classList.contains('max')) return setMaxG(false);
    card.requestFullscreen().catch(() => setMaxG(true));
  }
  if (e.target.closest('#card-globe .collapse')) setTimeout(schedule, 0);
});
// scrub the replay by clicking or dragging on the strip
function scrub(e) {
  const box = $('#gl-replay'), svgEl = box.querySelector('svg');
  if (!svgEl) return;
  const r = svgEl.getBoundingClientRect(), LW = +box.dataset.lw, W = +box.dataset.w;
  const f = (e.clientX - r.left - LW) / (W - LW - 8);
  if (f < -0.02 || f > 1.02) return;
  g.simT = REPLAY.a + Math.min(Math.max(f, 0), 1) * (REPLAY.b - REPLAY.a);
  if (g.playing) { g.playing = false; schedule(); } else frame();
}
$('#gl-replay').addEventListener('pointerdown', (e) => { if (e.target.closest('svg')) { g.scrub = true; scrub(e); } });
window.addEventListener('pointermove', (e) => { if (g.scrub) scrub(e); });
window.addEventListener('pointerup', () => { g.scrub = false; });
function setMaxG(on) {
  $('#card-globe').classList.toggle('max', on);
  const b = $('#gl-full'); b.innerHTML = on ? ICON.exit : ICON.full; b.dataset.tip = on ? 'ui_exit_fullscreen' : 'ui_fullscreen';
  b.title = t(b.dataset.tip); b.setAttribute('aria-label', b.title);
}
document.addEventListener('fullscreenchange', () => {
  const on = document.fullscreenElement === $('#card-globe');
  setMaxG(false);
  if (on) { const b = $('#gl-full'); b.innerHTML = ICON.exit; b.dataset.tip = 'ui_exit_fullscreen'; b.title = t(b.dataset.tip); b.setAttribute('aria-label', b.title); }
});
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('#card-globe').classList.contains('max')) setMaxG(false); });
document.addEventListener('visibilitychange', schedule);
new IntersectionObserver((es) => { g.visible = es.some((x) => x.isIntersecting); schedule(); }, { rootMargin: '100px' }).observe(stage);
reduced.addEventListener?.('change', () => { const c = g.globe?.controls(); if (c) c.autoRotate = !reduced.matches && g.mode === 'live'; });
// hover linking with the rest of the page: a site row lights the globe's site mark too (app.js relight uses data-key)

// app.js renders the state every 5 s (and on a language or mode change): follow the sites and the language
window.addEventListener('ts:render', () => {
  for (const b of document.querySelectorAll('#gl-mode button')) b.setAttribute('aria-pressed', b.dataset.glmode === g.mode);
  updateHtml(); renderLegend(); renderFoot();
  if (g.sats.length) { renderClock(); g.mode === 'replay' ? renderReplay() : renderPasses(); }
});

// ---------- start ----------
$('#gl-full').innerHTML = ICON.full;
$('#gl-home').innerHTML = ICON_HOME;
for (const b of document.querySelectorAll('#gl-mode button')) b.setAttribute('aria-pressed', b.dataset.glmode === 'live');
buildGlobe();
// a link can open the globe in a given state: #globe=replay, #globe=replay@12:20 (Romania time, paused there),
// and ,full for the full-window view (#globe=live,full): handy for the pitch and for screenshots
const deep = location.hash.match(/globe=(live|replay)(?:@(\d\d):(\d\d))?(,full)?/);
loadTle().then(() => {
  if (S) { updateHtml(); renderLegend(); renderFoot(); }
  if (deep?.[4]) setMaxG(true);
  if (deep?.[1] === 'replay') {
    setMode('replay');
    if (deep[2]) { g.simT = Date.UTC(2026, 10, 28, +deep[2] - 2, +deep[3]); g.playing = false; schedule(); }
  } else schedule();
})
  .catch((e) => { const m = $('#gl-msg'); delete m.dataset.t; m.textContent = t('gl_err', { e: e.message }); m.hidden = false; });
