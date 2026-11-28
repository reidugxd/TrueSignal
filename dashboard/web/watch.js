/* TrueSignal Watch. One target (a vessel, a point or area, the field box) followed in time on a strip-chart recorder.
   Renders /api/watch/* (dashboard/server.py + watch.py); external calls (GFW, adsb.lol, NOAA) happen only on the server.
   Everything that comes from events or external APIs is escaped (esc) before it reaches the DOM. */
'use strict';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
// the same list as app.js and events.SOURCES: every source in the radius gets its own lane in the point view
const SOURCES = ['galileo', 'copernicus', 'kineis', 'cams', 'egnos', 'maritime', 'adsb', 'scada', 'cargo'];
const SEV = { ok: 0, unknown: 1, warning: 2, alert: 3 };
const CHAR = { ok: 'F G', warning: 'Fl Y', alert: 'Q R', unknown: 'Unlit' };
const tok = (n) => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim(); // colours come from the palette in style.css
const COLOR = { ok: tok('ok'), warning: tok('warn'), alert: tok('alert'), unknown: tok('unk'), vessel: tok('vessel'), text: tok('text'), muted: tok('muted') };
// GFW: attribution + the non-commercial note, in the chosen language at render time (an object, so ${GFW} still works)
const GFW = { toString: () => 'Powered by <a href="https://globalfishingwatch.org" target="_blank" rel="noopener">Global Fishing Watch</a>. <span class="muted">' + esc(t('gfw_noncommercial')) + '</span>' };
const REFRESH = { site: 5000, point: 30000, vessel: 120000 };
const META_MS = 5000;
const svg = (d) => `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const ICON = {
  close: svg('<path d="M4 4l8 8M12 4l-8 8"/>'),
  plus: svg('<path d="M8 3.5v9M3.5 8h9"/>'),
  minus: svg('<path d="M3.5 8h9"/>'),
  fit: svg('<path d="M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10"/><circle cx="8" cy="8" r="1.5"/>'),
  chev: svg('<path d="M4 6l4 4 4-4"/>'),
  ship: svg('<path d="M2.5 10.5l1.5 3h8l1.5-3zM4 10.5V7h8v3.5M8 7V3.5M8 3.5h2.5"/>'),
  point: svg('<circle cx="8" cy="8" r="5.5" stroke-dasharray="2 2"/><path d="M8 5v6M5 8h6"/>'),
  box: svg('<rect x="3" y="5" width="10" height="8" rx="1"/><path d="M8 5V2.5M6 2.5h4"/>'),
};
const KIND_ICON = { vessel: ICON.ship, point: ICON.point, site: ICON.box };

// ---------- UI state: mode, language and the target in the URL (shareable); the watchlist in localStorage ----------
const params = new URLSearchParams(location.search);
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private window: the list lives for this tab */ } },
};
const ui = {
  mode: ['live', 'drill', 'mock', 'wind', 'cargo'].includes(params.get('mode')) ? params.get('mode') : null,
  lang: params.get('lang') === 'ro' ? 'ro' : 'en',
  win: store.get('ts.wwin', {}), // per kind: hours (0 = all) or, for vessels, days
  closed: new Set(store.get('ts.wclosed', [])),
  addKind: 'vessel',
  sel: null,
};
const DEFAULT_WATCH = [
  { kind: 'site', site: 'dobrogea-wind' },
  { kind: 'point', lat: 44.155, lon: 28.64, r: 150, label: 'Constanța port' },
  { kind: 'vessel', q: '636021356', label: 'MSC GRETA III' },
];
let M = null; // meta (clock, texts, sites)
let D = null; // data of the current target
let T = {};
let lostAt = null, errCode = null, reqId = 0, timer = null;

function t(key, vars) {
  let s = T[key] ?? key;
  if (vars) s = s.replace(/\{(\w+)(?::(\w+))?\}/g, (m, k, spec) => (k in vars ? (spec === '02d' ? String(vars[k]).padStart(2, '0') : vars[k]) : m)); // as app.js: {m:02d}
  return s;
}
const stL = (st) => t('st_' + st);
const stCap = (st) => (st === 'ok' ? 'OK' : stL(st).charAt(0).toUpperCase() + stL(st).slice(1));
const label = (src) => t('src_' + src);
const siteName = (id) => (id ? t('site_' + id) : t('global'));
const ms = (iso) => Date.parse(iso);
// times on screen: Romania time (time.js); the data and the API stay UTC
const full = (iso) => tsLocal(iso) || '–';
const day = (iso) => full(iso).slice(0, 16);
const tz = () => t('tz');
const lc = (st) => `<span class="lc ${st}" aria-hidden="true"></span>`;
const simTag = () => `<span class="sim">${esc(t('simulated_tag'))}</span>`;
const fmt = (v, d = 0) => (v == null || Number.isNaN(v) ? '–' : Number(v).toFixed(d));
const ll = (lat, lon) => (lat == null ? '–' : `${Number(lat).toFixed(3)}, ${Number(lon).toFixed(3)}`);
function age(sec) {
  if (sec == null) return '–';
  const s = Math.max(Math.floor(sec), 0);
  if (s < 60) return t('age_s', { n: s });
  if (s < 3600) return t('age_m', { n: Math.floor(s / 60) });
  if (s < 86400) return t('age_h', { h: Math.floor(s / 3600), m: Math.floor((s % 3600) / 60) });
  return t('age_d', { d: Math.floor(s / 86400), h: Math.floor((s % 86400) / 3600) });
}
function setHTML(el, html) { if (el._html !== html) { el.innerHTML = html; el._html = html; } }
function distNm(a, b, c, d) {
  const r = Math.PI / 180, p1 = a * r, p2 = c * r, dp = (c - a) * r, dl = (d - b) * r;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * 3440.065 * Math.asin(Math.min(1, Math.sqrt(h)));
}

// ---------- targets ----------
const MMSI = /^\d{9}$/, IMO = /^(?:imo\s*)?(\d{7})$/i, NAME = /^[A-Za-z0-9][A-Za-z0-9 .'&/-]{2,39}$/, GFWID = /^[0-9a-f]{9}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
function validTarget(x) {
  if (!x || typeof x !== 'object') return null;
  if (x.kind === 'site') return ['dobrogea-wind', 'cargo-1'].includes(x.site) ? { kind: 'site', site: x.site } : null;
  if (x.kind === 'point') {
    const lat = Number(x.lat), lon = Number(x.lon), r = x.r == null || x.r === '' ? 150 : Number(x.r);
    if (!(Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && r >= 1 && r <= (M?.radius_max || 250))) return null;
    return { kind: 'point', lat: +lat.toFixed(5), lon: +lon.toFixed(5), r: +r.toFixed(1), label: String(x.label || '').slice(0, 40) };
  }
  if (x.kind === 'vessel') {
    const q = String(x.q || '').trim(), id = x.id && GFWID.test(x.id) ? x.id : '';
    if (!q && !id) return null;
    if (q && !(MMSI.test(q) || IMO.test(q) || (!/^\d+$/.test(q) && NAME.test(q)))) return null;
    return { kind: 'vessel', q, id, label: String(x.label || '').slice(0, 40) };
  }
  return null;
}
const keyOf = (x) => (x.kind === 'site' ? `site:${x.site}` : x.kind === 'point' ? `point:${x.lat},${x.lon},${x.r}` : `vessel:${x.id || x.q}`);
function qOf(x) {
  if (x.kind === 'site') return { kind: 'site', site: x.site };
  if (x.kind === 'point') return { kind: 'point', lat: x.lat, lon: x.lon, r: x.r };
  return Object.fromEntries(Object.entries({ kind: 'vessel', q: x.q, id: x.id }).filter(([, v]) => v));
}
let watchlist = (store.get('ts.watch', null) || DEFAULT_WATCH).map(validTarget).filter(Boolean);
if (!watchlist.length) watchlist = DEFAULT_WATCH.map(validTarget);
const saveWatch = () => store.set('ts.watch', watchlist);
let cur = validTarget({ kind: params.get('kind'), site: params.get('site'), lat: params.get('lat'), lon: params.get('lon'), r: params.get('r'), q: params.get('q'), id: params.get('id') });
if (cur) {
  const known = watchlist.find((w) => keyOf(w) === keyOf(cur) || (cur.kind === 'vessel' && w.kind === 'vessel' && w.q && w.q === cur.q));
  if (known) cur = { ...known, ...Object.fromEntries(Object.entries(cur).filter(([, v]) => v !== '' && v != null)) };
} else cur = watchlist[0];
const titleOf = (x) => (x.kind === 'site' ? siteName(x.site) : x.label || (x.kind === 'point' ? ll(x.lat, x.lon) : x.q || x.id));
const subOf = (x) => (x.kind === 'site' ? x.site : x.kind === 'point' ? `${ll(x.lat, x.lon)} · ${x.r} NM` : (x.q && x.q !== x.label ? x.q : '') || (x.mmsi ? `MMSI ${x.mmsi}` : 'GFW'));

// ---------- data ----------
async function getJSON(path, q) {
  const r = await fetch(`${path}?${new URLSearchParams(q)}`, { cache: 'no-store' });
  let j = null;
  try { j = await r.json(); } catch { /* not JSON */ }
  if (!r.ok) { const e = new Error(j?.code || `HTTP ${r.status}`); e.code = j?.code || null; e.status = r.status; throw e; }
  return j;
}
const common = () => { const q = { lang: ui.lang }; if (ui.mode) q.mode = ui.mode; return q; };
let metaReq = 0;
async function loadMeta() {
  const id = ++metaReq; // a late answer for the old mode must not undo a mode switch
  if (document.hidden && M) return; // no polling while the tab is hidden
  try {
    const m = await getJSON('/api/watch/meta', common());
    if (id !== metaReq) return;
    M = m; T = m.t; ui.mode = m.mode; lostAt = null;
    renderTop(); renderRail(); renderNotices();
  } catch (e) {
    if (id !== metaReq) return;
    lostAt = lostAt || new Date();
    if (M) renderNotices(); else $('#notices').innerHTML = `<div class="notice warn"><b>Connection lost</b><span>${esc(e.message)}</span></div>`;
  }
}
async function loadTarget() {
  const id = ++reqId, target = cur;
  clearTimeout(timer);
  if (document.hidden && D) { timer = setTimeout(loadTarget, REFRESH[target.kind]); return; } // hidden tab: no requests
  try {
    const { kind, ...tq } = qOf(target);
    const d = await getJSON(`/api/watch/${kind}`, { ...common(), ...tq, ...(kind === 'vessel' ? { days: winOf('vessel') } : {}) });
    if (id !== reqId) return;
    D = d; errCode = null; lostAt = null;
    learn(target, d);
    syncURL(); render();
  } catch (e) {
    if (id !== reqId) return;
    if (e.status === 400) { errCode = e.code || 'bad'; D = null; render(); }
    else { lostAt = lostAt || new Date(); renderNotices(); }
  } finally {
    if (id === reqId) timer = setTimeout(loadTarget, REFRESH[target.kind]);
  }
}
// what the target taught us (vessel name and id, last state) goes back into the watchlist entry
function learn(target, d) {
  const w = watchlist.find((x) => keyOf(x) === keyOf(target) || (x.kind === 'vessel' && target.kind === 'vessel' && x.q && x.q === target.q));
  const upd = {};
  if (d.kind === 'vessel' && d.identity) {
    const risk = d.events.some((e) => e.type === 'gap') || (d.dark_near || []).some((x) => x.near);
    Object.assign(upd, { id: d.identity.id, label: d.identity.name || target.label, mmsi: d.identity.mmsi, last: { at: d.identity.last, status: risk ? 'warning' : 'ok' } });
  }
  if (d.kind === 'point' && d.summary) upd.last = { status: d.summary.status, at: d.generated };
  if (w) { Object.assign(w, upd); saveWatch(); }
  Object.assign(cur, upd);
}
function syncURL() {
  const q = new URLSearchParams({ mode: M?.mode || D?.mode || 'live', lang: ui.lang, ...qOf(cur) });
  history.replaceState(null, '', `?${q}${location.hash}`);
}
function switchTo(x) {
  cur = { ...x }; D = null; errCode = null; ui.sel = null; map.fitted = false; hoverT = null;
  syncURL(); render(); loadTarget();
}

// ---------- render ----------
function render() {
  if (!M) return;
  document.documentElement.lang = M.lang;
  for (const el of $$('[data-t]')) if (el.dataset.t in T) el.textContent = t(el.dataset.t);
  for (const b of $$('.collapse')) b.setAttribute('aria-label', t('ui_collapse'));
  $('#zoom-in').setAttribute('aria-label', t('ui_zoom_in')); $('#zoom-out').setAttribute('aria-label', t('ui_zoom_out'));
  $('#zoom-fit').setAttribute('aria-label', t('w_zoom_fit')); $('#zoom-fit').title = t('w_zoom_fit');
  renderTop(); renderNotices(); renderRail(); renderAdd(); renderHead(); renderCands(); buildModel(); renderMap(); renderStrip(); renderHist(); renderDrawer();
}
// header clock: date (shown from 1680px) + time; the full stamp stays in the title
function renderClock(iso) {
  const el = $('#clock'), f = full(iso);
  el.replaceChildren(Object.assign(document.createElement('span'), { className: 'clock-d', textContent: f.slice(0, 11) }), f.slice(11));
  el.title = `${f} ${tz()} (${(iso || '').slice(0, 19).replace('T', ' ')} UTC)`;
}
function renderTop() {
  $('#clock-label').textContent = t('clock_' + M.clock);
  renderClock(M.now);
  setHTML($('#data'), `<span class="num">${esc(M.events_dir)}</span> · ${esc(t('w_data_val', { events: M.n_events_total }))}`);
  for (const b of $$('#mode button')) { b.textContent = t('mode_' + b.dataset.mode); b.setAttribute('aria-pressed', b.dataset.mode === M.mode); }
  for (const b of $$('#lang button')) b.setAttribute('aria-pressed', b.dataset.lang === M.lang);
  const q = `?mode=${M.mode}&lang=${M.lang}`;
  $('#nav-sites').href = '/' + q; $('#overall').href = '/' + q;
  const o = $('#overall');
  o.className = 'overall ' + M.overall;
  o.title = t('w_overall_tip');
  setHTML(o, `${lc(M.overall)}<span class="k">${esc(t('w_sites_overall'))}</span><span class="c-${M.overall}">${esc(stL(M.overall).toUpperCase())}</span>`);
  document.title = `${titleOf(cur)} · ${t('w_nav_watch')} · TrueSignal`;
}
function renderNotices() {
  if (!M) return;
  const n = [];
  if (lostAt) n.push(`<div class="notice warn"><b>${esc(t('ui_conn_lost_label'))}</b><span>${esc(t('ui_conn_lost', { t: full(lostAt).slice(11) + ' ' + tz() }))}</span></div>`);
  if (M.mode !== 'live') n.push(`<div class="notice"><b>${esc(t(M.mode === 'drill' ? 'notice_drill_label' : M.mode === 'mock' ? 'mode_mock' : 'notice_story_label'))}</b><span>${esc(t('w_offline_notice'))}</span></div>`);
  if (!M.dir_exists) n.push(`<div class="notice warn"><b>${esc(t('notice_nodata_label'))}</b><span>${t('notice_nodata', { dir: esc(M.events_dir) })}</span></div>`);
  setHTML($('#notices'), n.join(''));
}

function railLight(x) {
  if (x.kind === 'site') { const s = M.sites.find((y) => y.id === x.site); return s ? lc(s.status) : lc('unknown'); }
  if (x.kind === 'point') return lc(keyOf(x) === keyOf(cur) && D?.kind === 'point' && D.summary ? D.summary.status : x.last?.status || 'unknown');
  return lc(x.last?.status || 'unknown'); // warning: AIS gaps or vessels without AIS near the path at the last fetch
}
function railSub(x) {
  if (x.kind === 'vessel') {
    const last = x.last?.at;
    return esc([x.mmsi || x.q, last ? t('w_rail_ais', { age: age((ms(M.now) - ms(last)) / 1000) }) : ''].filter(Boolean).join(' · '));
  }
  if (x.kind === 'point' && x.last?.status && M.mode === 'live') return esc(`${x.r} NM · ADS-B ${stL(x.last.status)}`);
  return esc(subOf(x));
}
function renderRail() {
  if (!M) return;
  const groups = ['vessel', 'point', 'site'].map((k) => {
    const items = watchlist.filter((x) => x.kind === k);
    return `<div class="rail-group"><h3>${esc(t('w_group_' + k))}</h3>${items.length ? items.map((x) => {
      const i = watchlist.indexOf(x), on = keyOf(x) === keyOf(cur);
      return `<div class="ti" role="button" tabindex="0" data-ti="${i}" aria-current="${on}">
        ${railLight(x)}<span class="ti-name">${esc(titleOf(x))}</span>
        <button type="button" class="icon-btn ti-x" data-rm="${i}" aria-label="${esc(t('w_remove', { name: titleOf(x) }))}" title="${esc(t('w_remove', { name: titleOf(x) }))}">${ICON.close}</button>
        <span class="ti-sub num">${railSub(x)}</span></div>`;
    }).join('') : `<p class="rail-empty">${esc(t('w_group_empty_' + k))}</p>`}</div>`;
  }).join('');
  setHTML($('#rail-list'), groups);
}
function renderAdd() {
  for (const b of $$('#add-kind button')) b.setAttribute('aria-pressed', b.dataset.kind === ui.addKind);
  for (const f of $$('.add-f')) f.hidden = f.dataset.for !== ui.addKind;
  const sel = $('#f-site');
  for (const o of sel.options) if (o.textContent === o.value) o.textContent = siteName(o.value);
  $('#f-r').placeholder = String(M.radius_default);
}

// ---------- target header: identity, freshness, key figures ----------
// counts read as one line of text, not a wall of figures; a non-zero risk number takes its light colour
const cnt = (n, k, cls = '') => `<span><b class="num ${cls}">${n}</b> ${esc(k)}</span>`;
const h1 = (name) => `<h1><span class="th-ic" aria-hidden="true">${KIND_ICON[cur.kind]}</span>${esc(name)}</h1>`;
const kindTag = () => `<span class="th-k">${esc(t('w_kind_' + cur.kind))}</span>`;
function renderHead() {
  const el = $('#thead');
  if (errCode) { el.className = 'thead'; setHTML(el, `<div>${h1(titleOf(cur))}<div class="th-ids">${kindTag()}</div></div><div class="th-fresh warn"><b>${esc(t('w_bad_title'))}</b><span>${esc(t('w_bad_' + errCode))}</span></div>`); return; }
  if (!D) { el.className = 'thead'; setHTML(el, `<div>${h1(titleOf(cur))}<div class="th-ids">${kindTag()}<span>${esc(t('w_loading'))}</span></div></div>`); return; }
  const now = ms(D.now);
  let h = '', st = null;
  if (D.kind === 'vessel') {
    const v = D.identity;
    const ids = v ? [['MMSI', v.mmsi], ['IMO', v.imo], [t('w_callsign'), v.callsign], [t('w_flag'), v.flag], [t('w_type'), v.type], ['GFW', v.id]]
      .filter(([, x]) => x).map(([k, x]) => `<span>${esc(k)} <b>${esc(x)}</b></span>`).join('') : '';
    const nPort = D.events.filter((e) => e.type === 'port_visit').length, nGap = D.events.filter((e) => e.type === 'gap').length;
    const nNear = (D.dark_near || []).filter((x) => x.near).length;
    h = `<div>${h1(v?.name || titleOf(cur))}<div class="th-ids">${kindTag()}${ids || esc(cur.q || '')}</div>`
      + (v ? `<div class="th-counts">${cnt(nPort, t('w_fig_port'))}${cnt(nGap, t('w_fig_gap'), nGap ? 'c-warning' : '')}${cnt(D.events.filter((e) => e.type === 'encounter').length, t('w_fig_enc'))}${cnt(nNear, t('w_fig_near', { nm: M.near_nm }), nNear ? 'c-warning' : '')}</div>` : '') + '</div>';
    let fresh;
    if (D.offline) fresh = `<b>${esc(t('w_offline_label'))}</b><span>${esc(t('w_offline_vessel'))}</span>`;
    else if (D.errors.length) fresh = `<b>${esc(t('w_err_label'))}</b><span>${D.errors.map((e) => esc(t('w_err_' + e.code)) + (e.detail ? ` <span class="num">(${esc(e.detail)})</span>` : '')).join(' · ')}</span>`;
    else fresh = `<b>${esc(t('w_gfw_delay_label'))}</b><span>${esc(t('w_gfw_delay', { last: day(D.latency?.last_ais), age: age(D.latency?.last_ais_age_s), ev: day(D.latency?.last_event) }))}</span>`;
    h += `<div class="th-fresh${D.offline || D.errors.length ? ' warn' : ''}">${fresh}</div><div class="attr-line">${GFW}</div>`;
  } else if (D.kind === 'point') {
    const s = D.summary;
    st = s?.status || 'unknown';
    const kp = D.kp;
    h = `<div>${h1(titleOf(cur))}<div class="th-ids">${kindTag()}<span>${esc(t('w_center'))} <b>${ll(D.lat, D.lon)}</b></span><span>${esc(t('w_radius'))} <b>${D.radius_nm} NM</b></span>${D.fetched_at ? `<span>ADS-B <b>${full(D.fetched_at).slice(11)} ${esc(tz())}</b></span>` : ''}</div>
      <div class="th-counts"><span class="th-st">${lc(st)}${esc(t('w_fig_adsb'))} <b class="c-${st}">${esc(stL(st))}</b></span>${cnt(s ? s.n_with_integrity : '–', t('w_fig_integrity'))}${cnt(s ? s.n_degraded : '–', t('w_fig_degraded'), s?.n_degraded ? 'c-warning' : '')}${cnt(kp ? fmt(kp.kp, 2) : '–', t('w_fig_kp'), kp?.storm ? 'c-warning' : '')}${cnt(D.events.length, t('w_fig_events'))}</div></div>`;
    const errs = D.errors.map((e) => `${esc(t('w_err_' + e.code))} <span class="num">(${esc(e.detail)})</span>`);
    if (D.offline) h += `<div class="th-fresh warn"><b>${esc(t('w_offline_label'))}</b><span>${esc(t('w_offline_point'))}</span></div>`;
    else if (errs.length) h += `<div class="th-fresh warn"><b>${esc(t('w_err_label'))}</b><span>${errs.join(' · ')}</span></div>`;
    else h += `<div class="th-fresh"><b>${esc(t('w_adsb_label'))}</b><span>${esc(M.lang === 'ro' ? s.reason : s.reason_en)}. ${esc(t('w_adsb_live', { kp: kp ? full(kp.time).slice(0, 16) : '–' }))}</span></div>`;
    if (D.adsb_stub) h += `<div class="th-fresh warn"><b>${esc(t('w_err_label'))}</b><span>${esc(t('w_adsb_stub'))}</span></div>`;
    const ch = D.characterization, tx = ch?.text; // adsb.characterize + adsb.describe on the live reading (server)
    if (tx?.lines?.length) {
      const deg = (ch.intensity?.n_degraded || 0) > 0;
      h += `<details class="th-char"${deg ? ' open' : ''}><summary><b>${esc(t('ch_title'))}</b><span>${esc(tx.brief || tx.lines[0].text)}</span></summary>
        <dl class="dl ch-dl">${tx.lines.map((l) => `<dt>${esc(l.label)}</dt><dd>${esc(l.text)}</dd>`).join('')}</dl>
        <p class="ch-type">${esc(tx.type_note)} ${esc(t('ch_live_note'))}</p></details>`;
    }
    h += `<div class="attr-line">${esc(D.attribution.join(' · '))}${D.dark_passes.some((p) => p.positions.length) ? ' · ' + GFW : ''}</div>`;
  } else {
    st = D.status;
    const k = D.sources.kineis, c = D.sources.cams, hm = D.hmac;
    h = `<div>${h1(siteName(D.site))}<div class="th-ids">${kindTag()}<span>${esc(D.site)}</span><span><b>${ll(D.lat, D.lon)}</b></span><span>${esc(t('w_site_verdict'))} <b class="c-${D.status}">${esc(stL(D.status))}</b></span></div>
      <div class="th-counts">${cnt(hm.accepted, t('w_fig_accepted'))}${cnt(hm.replays, t('w_fig_replays'), hm.replays ? 'c-alert' : '')}${cnt(hm.bad_hmac, t('w_fig_badhmac'), hm.bad_hmac ? 'c-alert' : '')}</div></div>`;
    const lastK = D.kineis[D.kineis.length - 1];
    const sig = hm.last_verified === true ? t('w_hmac_ok', { c: fmt(hm.last_counter), t: full(hm.last_time) }) : hm.last_verified === false ? t('w_hmac_bad', { t: full(hm.last_time) }) : t('w_hmac_none');
    h += `<div class="th-fresh${hm.last_verified === false ? ' warn' : ''}"><b>${esc(t('w_hmac_label'))}</b><span>${esc(sig)}${lastK ? ' · ' + esc(t('w_last_msg', { age: age((now - ms(lastK.time)) / 1000) })) : ''}${lastK?.simulated ? simTag() : ''}</span></div>`;
    if (k?.reason || c?.reason) h += `<div class="th-reason muted">${k ? `${lc(k.status)} ${esc(label('kineis'))}: ${esc(k.reason)}` : ''}<br>${c ? `${lc(c.status)} ${esc(label('cams'))}: ${esc(c.reason)}` : ''}</div>`;
  }
  el.className = 'thead' + (st ? ' s-' + st : '');
  setHTML(el, h);
}
function renderCands() {
  const el = $('#cands');
  if (!D || D.kind !== 'vessel' || D.candidates.length < 2 || cur.picked) { setHTML(el, ''); return; }
  setHTML(el, `<section class="card cands"><div class="card-head"><h2>${esc(t('w_cands', { n: D.candidates.length }))}</h2><span class="hint">${esc(t('w_cands_hint'))}</span></div>
    <div class="tbl-wrap"><table class="tbl"><thead><tr><th>${esc(t('w_name'))}</th><th>MMSI</th><th>IMO</th><th>${esc(t('w_flag'))}</th><th>${esc(t('w_type'))}</th><th>${esc(t('w_ais_window'))}</th><th></th></tr></thead><tbody>
    ${D.candidates.map((c) => `<tr class="${c.id === D.identity?.id ? 'sel' : ''}"><td><b>${esc(c.name || '–')}</b></td><td class="mono">${esc(c.mmsi || '–')}</td><td class="mono">${esc(c.imo || '–')}</td><td>${esc(c.flag || '–')}</td><td>${esc(c.type || '–')}</td>
      <td class="mono t">${esc(c.first ? full(c.first).slice(0, 10) : '')} – ${esc(c.last ? full(c.last).slice(0, 10) : '')}</td>
      <td><button type="button" class="btn" data-pick="${esc(c.id)}">${esc(c.id === D.identity?.id ? t('w_shown') : t('w_pick'))}</button></td></tr>`).join('')}</tbody></table></div></section>`);
}

// ---------- model: one list of records per target; map, strip chart and history all read it ----------
let R = []; // records: {t, time, kind, src, st, title, where, detail, lat, lon, key, raw, sim, file, line, end}
const KLABEL = (k) => t('w_ev_' + k);
function buildModel() {
  R = [];
  if (!D) return;
  const push = (r) => { r.i = R.length; R.push(r); };
  if (D.kind === 'vessel') {
    for (const e of D.events) {
      const where = e.type === 'port_visit' ? `${e.port || '–'}${e.at_dock ? ' · ' + t('w_at_dock') : ''}` : ll(e.lat, e.lon);
      const detail = e.type === 'gap' ? t('w_gap_detail', { h: fmt(e.hours, 1), km: fmt(e.distance_km), int: e.intentional ? t('w_gap_int') : t('w_gap_notint') })
        : e.type === 'encounter' ? t('w_enc_detail', { name: e.other?.name || '–', mmsi: e.other?.mmsi || '–', flag: e.other?.flag || '–', h: fmt(e.hours, 1) })
          : e.type === 'loitering' ? t('w_loiter_detail', { h: fmt(e.hours, 1), kn: fmt(e.avg_kn, 1) })
            : t('w_port_detail', { h: fmt(e.hours, 1), conf: e.confidence || '–' });
      push({ t: ms(e.start), te: e.end ? ms(e.end) : null, time: e.start, end: e.end, kind: e.type, src: 'gfw', st: e.type === 'gap' ? (e.intentional ? 'warning' : 'unknown') : null,
        title: KLABEL(e.type), where, detail, lat: e.lat, lon: e.lon, key: 'ev:' + e.id, raw: e, a: e.a, b: e.b });
    }
    for (const p of D.dark_passes || []) {
      push({ t: ms(p.pass_time), time: p.pass_time, kind: 'pass', src: 'maritime', st: p.status, title: t('w_ev_pass'), sim: p.simulated,
        where: t('w_pass_where'), detail: t('w_pass_detail', { n: p.without_ais ?? '–', all: p.detections ?? '–', near: (D.dark_near || []).filter((x) => x.near).length, nm: M.near_nm }),
        key: 'pass:' + p.pass_time, raw: p, file: p.file, line: p.line });
    }
  } else if (D.kind === 'point') {
    for (const s of D.series) {
      push({ t: ms(s.time), time: s.time, kind: 'adsb', src: s.from, st: s.status, title: t('w_ev_adsb_' + s.from), sim: s.simulated,
        where: `${D.radius_nm} NM`, detail: t('w_adsb_detail', { n: s.n_with_integrity ?? '–', all: s.n_aircraft ?? '–', bad: s.n_degraded ?? '–', kp: s.kp == null ? '–' : fmt(s.kp, 2) }), raw: s, key: 'adsb:' + s.time });
    }
    for (const e of D.events) {
      push({ t: ms(e.time), time: e.time, kind: 'event', src: e.source, st: e.status, title: label(e.source), where: `${siteName(e.site)} · ${fmt(e.dist_nm, 1)} NM`,
        detail: e.reason, lat: e.lat, lon: e.lon, key: `e:${e.file}:${e.line}`, raw: e, sim: e.simulated, file: e.file, line: e.line });
    }
    for (const p of D.dark_passes) {
      push({ t: ms(p.pass_time), time: p.pass_time, kind: 'pass', src: 'maritime', st: p.positions.length ? 'warning' : 'ok', title: t('w_ev_pass'), sim: p.simulated,
        where: t('w_pass_in_radius', { n: p.positions.length }), detail: t('w_pass_detail_pt', { n: p.positions.reduce((a, x) => a + x.n, 0), all: p.detections ?? '–' }), key: 'pass:' + p.pass_time, raw: p, file: p.file, line: p.line });
    }
  } else {
    for (const k of D.kineis) {
      const vals = t('w_kin_detail', { light: fmt(k.light), c: fmt(k.counter), temp: fmt(k.temperature, 1), hum: fmt(k.humidity), p: fmt(k.pressure) });
      push({ t: ms(k.time), time: k.time, kind: 'kineis', src: 'kineis', st: k.status, title: k.reject ? t('w_rej_' + k.reject) : label('kineis'), sim: k.simulated,
        where: k.global ? t('global') : siteName(D.site), detail: `${k.reason} · ${vals}`, key: `e:${k.file}:${k.line}`, raw: k, file: k.file, line: k.line, reject: k.reject });
    }
    for (const c of D.cargo || []) {
      push({ t: ms(c.time), time: c.time, kind: 'cargo', src: 'cargo', st: c.status, title: label('cargo'), sim: c.simulated, where: siteName(D.site),
        detail: `${c.reason} · ${c.door || '–'} · AIS ${c.ais || '–'}`, key: `e:${c.file}:${c.line}`, raw: c, file: c.file, line: c.line });
    }
    for (const c of D.cams) {
      push({ t: ms(c.time), time: c.time, kind: 'cams', src: 'cams', st: c.status, title: label('cams'), sim: c.simulated, where: c.global ? t('global') : siteName(D.site),
        detail: `${c.reason} · ${t('w_cams_detail', { r: fmt(c.ratio, 2), g: fmt(c.ghi_clear), el: fmt(c.sun_el, 1) })}`, key: `e:${c.file}:${c.line}`, raw: c, file: c.file, line: c.line });
    }
  }
  R.sort((a, b) => a.t - b.t);
  R.forEach((r, i) => { r.i = i; });
}

// ---------- map (Esri World Imagery tiles, marks.js + our marks + an SVG overlay for path, ring and area) ----------
const map = { z: 8, cx: 0, cy: 0, fitted: false, imgs: new Map(), marks: [], shapes: [] };
const mapEl = $('#map');
function proj(lat, lon, z) {
  const n = 256 * 2 ** z, s = Math.sin((lat * Math.PI) / 180);
  return [((lon + 180) / 360) * n, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n];
}
function fitPts() {
  if (!D) return [];
  if (D.kind === 'point') return [[D.lat + D.radius_nm / 60, D.lon], [D.lat - D.radius_nm / 60, D.lon], [D.lat, D.lon + D.radius_nm / 60 / Math.cos(D.lat * Math.PI / 180)], [D.lat, D.lon - D.radius_nm / 60 / Math.cos(D.lat * Math.PI / 180)]];
  if (D.kind === 'vessel') {
    const pts = (D.path || []).map((p) => [p.lat, p.lon]);
    return pts.length ? pts : (M.sites.map((s) => [s.lat, s.lon]));
  }
  const pts = [[D.lat, D.lon]];
  for (const k of D.kineis.slice(-1)) if (k.lat != null) pts.push([k.lat, k.lon]);
  return pts;
}
function fitMap() {
  const pts = fitPts(), w = mapEl.clientWidth, h = mapEl.clientHeight;
  if (!pts.length || !w || !h) return;
  for (let z = 12; z >= 2; z--) {
    const xy = pts.map(([a, b]) => proj(a, b, z)), xs = xy.map((p) => p[0]), ys = xy.map((p) => p[1]);
    if (Math.max(...xs) - Math.min(...xs) + 90 <= w && Math.max(...ys) - Math.min(...ys) + 90 <= h) {
      Object.assign(map, { z: Math.min(z, D?.kind === 'site' ? 9 : 12), fitted: true });
      const c = proj((Math.max(...pts.map((p) => p[0])) + Math.min(...pts.map((p) => p[0]))) / 2, (Math.max(...pts.map((p) => p[1])) + Math.min(...pts.map((p) => p[1]))) / 2, map.z);
      map.cx = c[0]; map.cy = c[1];
      return;
    }
  }
}
function drawTiles() {
  const w = mapEl.clientWidth, h = mapEl.clientHeight, x0 = map.cx - w / 2, y0 = map.cy - h / 2, n = 2 ** map.z, want = new Set();
  for (let tx = Math.floor(x0 / 256); tx <= Math.floor((x0 + w) / 256); tx++) {
    for (let ty = Math.floor(y0 / 256); ty <= Math.floor((y0 + h) / 256); ty++) {
      if (ty < 0 || ty >= n) continue;
      const key = `${map.z}/${tx}/${ty}`;
      want.add(key);
      let pair = map.imgs.get(key);
      if (!pair) { pair = tsTileImgs(map.z, tx, ty, $('#tiles')); map.imgs.set(key, pair); } // satellite imagery + labels (marks.js)
      for (const img of pair) { img.style.left = `${tx * 256 - x0}px`; img.style.top = `${ty * 256 - y0}px`; }
    }
  }
  for (const [key, pair] of map.imgs) if (!want.has(key)) { pair.forEach((i) => i.remove()); map.imgs.delete(key); }
}
const scr = (lat, lon) => { const [x, y] = proj(lat, lon, map.z); return [x - map.cx + mapEl.clientWidth / 2, y - map.cy + mapEl.clientHeight / 2]; };
function drawMarks() {
  for (const m of map.marks) {
    const [x, y] = scr(m.lat, m.lon);
    for (const e of [m.el, m.labelEl]) if (e) { e.style.left = `${x}px`; e.style.top = `${y}px`; }
    if (m.labelEl) {
      m.labelEl.hidden = map.z < 8; // zoomed out, the two site names would overprint each other
      m.labelEl.classList.toggle('flip', !m.labelEl.hidden && x + 20 + m.labelEl.offsetWidth > mapEl.clientWidth - 8); // keep it inside the frame
    }
  }
  let s = '';
  for (const sh of map.shapes) {
    if (sh.type === 'line' && sh.pts.length > 1) s += `<polyline class="${sh.cls}" points="${sh.pts.map(([a, b]) => scr(a, b).map((v) => v.toFixed(1)).join(',')).join(' ')}"/>`;
    if (sh.type === 'ring') {
      const [x, y] = scr(sh.lat, sh.lon), [, y2] = scr(sh.lat + sh.nm / 60, sh.lon);
      s += `<circle class="${sh.cls || 'ring'}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${Math.abs(y - y2).toFixed(1)}"/>`;
    }
  }
  $('#ov').innerHTML = s;
}
function redrawMap() { if (D) { drawTiles(); drawMarks(); } }
function renderMap() {
  const marks = [], shapes = [];
  const mk = (cls, lat, lon, color, tip, key, sel, label, icon, rot) => { if (lat != null && lon != null) marks.push({ cls, lat, lon, color, tip, key, sel, label, icon, rot }); };
  if (D) {
    const site = (s) => mk(`mk mk-site st-${s.status} c-${s.status}`, s.lat, s.lon, COLOR[s.status], [siteName(s.id), s.status, t('tt_site_verdict'), '', ''], 'site:' + s.id, null, siteName(s.id));
    if (D.kind === 'vessel') {
      M.sites.filter((s) => s.id === 'constanta-terminal').forEach(site);
      const area = (D.dark_passes[0] || {}).area;
      if (area) shapes.push({ type: 'line', cls: 'area', pts: area.map(([lo, la]) => [la, lo]) });
      shapes.push({ type: 'line', cls: 'path', pts: (D.path || []).map((p) => [p.lat, p.lon]) });
      const evs = R.filter((r) => r.src === 'gfw');
      for (const r of evs) {
        if (r.kind === 'gap' && r.a && r.b) shapes.push({ type: 'line', cls: 'gapline', pts: [r.a, r.b] });
        const cls = { port_visit: 'port', gap: 'gap', loitering: 'loiter', encounter: 'enc' }[r.kind];
        const color = r.kind === 'gap' ? COLOR.warning : r.kind === 'encounter' ? COLOR.text : COLOR.muted;
        const last = r === evs[evs.length - 1] ? ' last' : '';
        mk(`mk mk-ev ${cls}${last}`, r.kind === 'gap' && r.a ? r.a[0] : r.lat, r.kind === 'gap' && r.a ? r.a[1] : r.lon, last ? COLOR.text : color,
          [r.title, null, `${day(r.time)} ${tz()} · ${r.where}`, r.detail, ''], r.key, r.i);
      }
      for (const x of D.dark_near || []) {
        mk(`mk mk-plain mk-ship${x.near ? ' near' : ''}`, x.lat, x.lon, null, [t('tt_vessel_title'), null, t('w_dark_tip', { nm: fmt(x.dist_nm, 1), t: day(x.nearest_time), h: fmt(x.dt_h, 1) }),
          `${t('tt_pass', { t: D.dark_passes[0]?.pass_time || '–' })} · GFW`, D.dark_passes[0]?.simulated ? t('simulated_tag') : ''], 'pass:' + D.dark_passes[0]?.pass_time, null, null, tsSvg('vessel'));
      }
    } else if (D.kind === 'point') {
      shapes.push({ type: 'ring', lat: D.lat, lon: D.lon, nm: D.radius_nm });
      const z = D.characterization?.zone; // area holding the degraded aircraft: where the effect ends, not the jammer
      if (z && z.compact !== false && ['warning', 'alert'].includes(D.summary?.status)) shapes.push({ type: 'ring', cls: `zone st-${D.summary.status}`, lat: z.lat, lon: z.lon, nm: z.radius_km / 1.852 });
      mk('mk mk-center', D.lat, D.lon, null, [titleOf(cur), null, `${ll(D.lat, D.lon)} · ${D.radius_nm} NM`, '', ''], 'center');
      M.sites.forEach(site);
      for (const a of D.aircraft) { // counted degraded: red plane; not counted (SIL 0, v0/v1, always 0): grey dashed outline
        const excl = a.degraded === true && ['avionics', 'always'].includes(a.jam);
        const st = excl ? 'unknown' : a.degraded === true ? 'alert' : a.degraded === false ? 'ok' : 'unknown';
        const cls = excl ? 'excl' : a.degraded === true ? 'bad' : a.degraded == null ? 'small none' : 'small';
        const where = t('w_ac_where', { km: fmt(distNm(D.lat, D.lon, a.lat, a.lon) * 1.852), r: D.radius_nm });
        mk(`mk mk-plain mk-plane ${cls}`, a.lat, a.lon, COLOR[st],
          [a.flight || a.hex || '–', st, `NIC ${a.nic ?? '–'} · NACp ${a.nac_p ?? '–'} · ${a.alt_baro ?? '–'} ft · ${where}`,
            a.degraded ? `${a.why}. ${t('kind_' + (a.jam || 'degraded'))}` : a.why, ''], 'ac:' + a.hex, null, null, tsSvg('aircraft', excl || a.degraded == null ? 'hollow' : ''), a.track);
      }
      for (const r of R.filter((x) => x.kind === 'event')) mk(`mk mk-ic st-${r.st} c-${r.st}${r.sim ? ' sim' : ''}`, r.lat, r.lon, COLOR[r.st], [r.title, r.st, `${full(r.time)} ${tz()} · ${r.where}`, r.detail, r.sim ? t('simulated_tag') : ''], r.key, r.i, null, tsSvg(r.src));
      const p0 = D.dark_passes.find((p) => p.positions.length);
      for (const x of p0?.positions || []) mk('mk mk-plain mk-ship', x.lat, x.lon, null, [t('tt_vessel_title'), null, t('tt_detections', { n: x.n }), `${t('tt_pass', { t: p0.pass_time })} · ${fmt(x.dist_nm, 1)} NM · GFW`, p0.simulated ? t('simulated_tag') : ''], 'pass:' + p0.pass_time);
    } else {
      M.sites.filter((s) => s.id === D.site).forEach(site);
      // the box has no GNSS: its position is DEVICE_LAT/DEVICE_LON from .env, carried by every kineis event
      const k = D.kineis[D.kineis.length - 1];
      if (k && k.lat != null) {
        const r = R.find((x) => x.raw === k);
        mk(`mk mk-ic st-${k.status} c-${k.status}${k.simulated ? ' sim' : ''}`, k.lat, k.lon, COLOR[k.status],
          [t('w_box'), k.status, `${ll(k.lat, k.lon)} · ${t('w_box_pos')}`, k.reason, k.simulated ? t('simulated_tag') : ''], r?.key, r?.i, null, tsSvg('kineis'));
      }
    }
  }
  const layer = $('#marks');
  layer.textContent = '';
  for (const m of marks) {
    m.el = document.createElement(m.sel != null ? 'button' : 'span');
    if (m.sel != null) { m.el.type = 'button'; m.el.dataset.rec = m.sel; }
    m.el.className = m.cls; m.el.dataset.key = m.key;
    if (m.color) m.el.style.color = m.color;
    if (m.icon) m.el.innerHTML = m.icon; // static SVG from marks.js
    tsRotate(m.el, m.rot); // aircraft point where they fly
    m.el.setAttribute('aria-label', m.tip.filter(Boolean).map((x) => (SEV[x] != null ? stL(x) : x)).join(', '));
    layer.append(m.el);
    if (m.label) { m.labelEl = document.createElement('span'); m.labelEl.className = 'mk-label'; m.labelEl.textContent = m.label; layer.append(m.labelEl); }
  }
  map.marks = marks; map.shapes = shapes;
  if (!map.fitted) fitMap();
  redrawMap();
  renderMapFoot();
}
function renderMapFoot() {
  if (!D) { setHTML($('#map-foot'), ''); return; }
  const sw = (cls, style = '') => `<span class="${cls}" style="position:static;display:inline-block;transform:none;${style}"></span>`;
  let leg = '', cap = '';
  if (D.kind === 'vessel') {
    leg = `<span>${sw('mk-ev port', 'color:var(--muted)')}${esc(t('w_ev_port_visit'))}</span><span>${sw('mk-ev gap', 'color:var(--warn)')}${esc(t('w_ev_gap'))}</span><span>${sw('mk-ev', 'color:var(--muted);width:9px;height:9px;border-radius:50%')}${esc(t('w_ev_loitering'))}</span>`
      + `<span><svg width="22" height="8"><line x1="0" x2="22" y1="4" y2="4" stroke="${COLOR.text}" stroke-dasharray="5 4"/></svg>${esc(t('w_map_path'))}</span><span>${sw('mk-vessel', 'border-radius:50%')}${esc(t('map_vessel'))}</span>`;
    cap = `${esc(t('w_map_cap_vessel'))} ${GFW}`;
  } else if (D.kind === 'point') {
    leg = tsLegend([['site', 'lg_site'], ['aircraft', 'lg_aircraft_ok', 'ok'], ['aircraft', 'map_aircraft', 'bad'], ['aircraft', 'lg_aircraft_excl', 'excl'],
      ['aircraft', 'lg_aircraft_none', 'none'], ['vessel', 'map_vessel'], ['galileo', 'lg_galileo'], ['egnos', 'lg_egnos'], ['copernicus', 'lg_copernicus'],
      ['kineis', 'lg_kineis'], ['cams', 'lg_cams'], ['zone', 'map_zone']], t, esc);
    cap = `${esc(t('w_map_cap_point', { r: D.radius_nm }))} ${esc(t('lg_title'))}`;
    if (D.characterization?.zone && D.characterization.zone.compact !== false && ['warning', 'alert'].includes(D.summary?.status)) {
      cap += ' ' + esc(t('map_caption_zone'));
    }
  } else {
    leg = ['ok', 'warning', 'alert', 'unknown'].map((s) => `<span>${lc(s)}${esc(stL(s))}</span>`).join('');
    cap = esc(t('w_map_cap_site'));
  }
  setHTML($('#map-foot'), `<div class="legend">${leg}</div><div>${cap}</div><div class="attr">${esc(t('map_basemap_esri'))}</div>`);
  $('#map-hint').textContent = D.kind === 'point' ? t('w_map_hint_point', { n: D.aircraft.length }) : D.kind === 'vessel' ? t('w_map_hint_vessel', { n: (D.path || []).length }) : '';
}

// tooltip (fixed to the viewport, flips away from edges)
const tip = $('#tip');
function showTip(html, x, y) {
  tip.innerHTML = html; tip.hidden = false;
  const r = tip.getBoundingClientRect(), W = window.innerWidth, H = window.innerHeight;
  tip.style.left = `${x + 16 + r.width > W - 8 ? Math.max(8, x - 16 - r.width) : x + 16}px`;
  tip.style.top = `${y + 16 + r.height > H - 8 ? Math.max(8, y - 16 - r.height) : y + 16}px`;
}
const hideTip = () => { tip.hidden = true; };
const tipHtml = ([title, st, sub, reason, extra]) => `<div class="tip-h"><span>${esc(title)}</span>${st ? `<span class="c-${st}">${esc(stL(st))}</span>` : ''}</div>
  ${sub ? `<div class="tip-r">${esc(sub)}</div>` : ''}${reason ? `<div style="margin-top:4px">${esc(reason)}</div>` : ''}${extra ? `<div class="tip-r"><span class="sim" style="margin:0">${esc(extra)}</span></div>` : ''}`;
mapEl.addEventListener('pointermove', (e) => {
  if (map.drag) { map.cx -= e.clientX - map.drag.x; map.cy -= e.clientY - map.drag.y; map.drag = { x: e.clientX, y: e.clientY }; map.moved = true; redrawMap(); return; }
  const hit = tsHitMark(e, $('#marks')); // point marks win over the zone circle around them (marks.js)
  const m = hit && map.marks.find((k) => k.el === hit);
  m ? showTip(tipHtml(m.tip), e.clientX, e.clientY) : hideTip();
});
mapEl.addEventListener('pointerleave', hideTip);
mapEl.addEventListener('pointerdown', (e) => { if (e.target.closest('.map-zoom') || e.button !== 0) return; map.drag = { x: e.clientX, y: e.clientY }; map.moved = false; mapEl.classList.add('drag'); });
window.addEventListener('pointerup', () => { if (map.drag) { map.drag = null; mapEl.classList.remove('drag'); } });
mapEl.addEventListener('click', (e) => { if (map.moved) { e.stopPropagation(); map.moved = false; } }, true);
function zoom(d) { const z = Math.min(14, Math.max(2, map.z + d)); if (z === map.z) return; const f = 2 ** (z - map.z); map.cx *= f; map.cy *= f; map.z = z; redrawMap(); }
tsMapWheel(mapEl, map, redrawMap, 2, 14); // trackpad pinch (ctrl+wheel, Safari gestures), mouse wheel, two-finger pan
$('#zoom-in').addEventListener('click', () => zoom(1));
$('#zoom-out').addEventListener('click', () => zoom(-1));
$('#zoom-fit').addEventListener('click', () => { map.fitted = false; fitMap(); redrawMap(); });
mapEl.addEventListener('keydown', (e) => {
  const step = { ArrowLeft: [-64, 0], ArrowRight: [64, 0], ArrowUp: [0, -64], ArrowDown: [0, 64] }[e.key];
  if (step) { map.cx += step[0]; map.cy += step[1]; redrawMap(); e.preventDefault(); }
  if (e.key === '+' || e.key === '=') zoom(1);
  if (e.key === '-') zoom(-1);
});
new ResizeObserver(redrawMap).observe(mapEl);

// ---------- strip-chart recorder: every lane of the target on one time axis ----------
const WINS = { site: [1, 6, 24, 0], point: [1, 6, 24, 0], vessel: [7, 30, 90] };
const winOf = (k) => (WINS[k].includes(ui.win[k]) ? ui.win[k] : k === 'vessel' ? 30 : k === 'point' ? 1 : 0);
function lanes() {
  if (!D) return [];
  const L = [];
  const recs = (f) => R.filter(f);
  if (D.kind === 'vessel') {
    const bars = (kind, lbl) => ({ id: kind, label: KLABEL(kind), type: 'bars', pts: recs((r) => r.kind === kind), sub: lbl });
    L.push(bars('port_visit', t('w_lane_port_sub')), bars('loitering', ''), bars('gap', t('w_lane_gap_sub')),
      { id: 'encounter', label: KLABEL('encounter'), type: 'ticks', pts: recs((r) => r.kind === 'encounter') });
    const site = M.sites.find((s) => s.id === 'constanta-terminal');
    if (site && D.path?.length) {
      L.push({ id: 'dist', label: t('w_lane_dist'), sub: t('w_lane_dist_sub'), type: 'line', unit: 'NM', d: 0,
        pts: D.path.map((p) => ({ t: ms(p.time), v: distNm(p.lat, p.lon, site.lat, site.lon), key: 'ev:' + p.id, i: R.find((r) => r.key === 'ev:' + p.id)?.i })) });
    }
    L.push({ id: 'pass', label: t('w_lane_pass'), sub: t('w_lane_pass_sub'), type: 'ticks', color: COLOR.vessel, pts: recs((r) => r.kind === 'pass') });
  } else if (D.kind === 'point') {
    const ser = recs((r) => r.kind === 'adsb');
    L.push({ id: 'adsb', label: t('w_lane_adsb'), sub: t('w_lane_adsb_sub'), type: 'band', limit: 15, pts: ser });
    L.push({ id: 'nint', label: t('w_lane_nint'), type: 'line', d: 0, pts: ser.map((r) => ({ t: r.t, v: r.raw.n_with_integrity, i: r.i, key: r.key })) });
    L.push({ id: 'nbad', label: t('w_lane_nbad'), sub: 'NIC < 7 · NACp < 8', type: 'line', d: 0, min0: true, pts: ser.map((r) => ({ t: r.t, v: r.raw.n_degraded, i: r.i, key: r.key, st: r.raw.n_degraded ? 'warning' : null })) });
    L.push({ id: 'kp', label: t('w_lane_kp'), sub: 'NOAA SWPC', type: 'line', d: 2, min0: true, max: 9, thr: 5, thrLabel: 'G1', pts: ser.filter((r) => r.raw.kp != null).map((r) => ({ t: r.t, v: r.raw.kp, i: r.i, key: r.key })) });
    const evs = recs((r) => r.kind === 'event');
    for (const src of SOURCES.filter((s) => s !== 'adsb' && evs.some((r) => r.src === s))) L.push( // adsb has its own lanes above
      { id: 'src:' + src, label: t('lane_' + src), sub: t('w_lane_in_radius'), type: 'ticks', pts: evs.filter((r) => r.src === src) });
    L.push({ id: 'pass', label: t('w_lane_pass'), sub: t('w_lane_pass_pt_sub'), type: 'ticks', color: COLOR.vessel, pts: recs((r) => r.kind === 'pass') });
  } else {
    const k = recs((r) => r.kind === 'kineis'), c = recs((r) => r.kind === 'cams'), cg = recs((r) => r.kind === 'cargo');
    const line = (id, lbl, sub, f, d, o = {}) => ({ id, label: lbl, sub, type: 'line', d, pts: k.map((r) => ({ t: r.t, v: r.raw[f], i: r.i, key: r.key, st: r.reject ? 'alert' : null })), ...o });
    L.push({ id: 'hmac', label: t('w_lane_hmac'), sub: t('w_lane_hmac_sub'), type: 'band', limit: D.stale_min.kineis, pts: k });
    if (D.mobile) { // the container: signature, cargo check, temperature, door light, counter
      L.push({ id: 'cargo', label: t('lane_cargo'), sub: t('w_lane_cargo_sub'), type: 'band', limit: D.stale_min.cargo, pts: cg });
      L.push(line('light', t('w_lane_door'), t('w_lane_door_sub'), 'light', 0, { min0: true, max: 255 }));
      L.push(line('sound', t('w_lane_jam'), t('w_lane_jam_sub'), 'sound', 0, { min0: true, max: 255, thr: 100, thrLabel: '100' }));
      L.push(line('potentiometer', t('w_lane_cn0'), 'dB-Hz · < 20', 'potentiometer', 0, { min0: true, max: 50, thr: 20, thrLabel: '20' }));
      L.push(line('counter', t('w_lane_counter'), t('w_lane_counter_sub'), 'counter', 0));
      return L;
    }
    L.push(line('light', t('w_lane_light'), '0–255', 'light', 0, { min0: true, max: 255 }));
    L.push({ id: 'camsst', label: t('w_lane_cams'), sub: t('w_lane_cams_sub'), type: 'band', limit: D.stale_min.cams, pts: c });
    L.push({ id: 'ratio', label: t('w_lane_ratio'), sub: t('w_lane_ratio_sub'), type: 'line', d: 2, min0: true, pts: c.map((r) => ({ t: r.t, v: r.raw.ratio, i: r.i, key: r.key })) });
    L.push({ id: 'ghi', label: t('w_lane_ghi'), sub: 'W/m²', type: 'line', d: 0, min0: true, ref: true, pts: c.map((r) => ({ t: r.t, v: r.raw.ghi_clear, i: r.i, key: r.key })) });
    L.push(line('counter', t('w_lane_counter'), t('w_lane_counter_sub'), 'counter', 0));
    L.push(line('temperature', t('w_lane_temp'), '°C', 'temperature', 1));
    L.push(line('humidity', t('w_lane_hum'), '%', 'humidity', 0));
    L.push(line('pressure', t('w_lane_press'), 'hPa', 'pressure', 0));
  }
  return L;
}
let hoverT = null, SV = null; // the time under the pointer; the drawn scale
function renderStrip() {
  const el = $('#strip');
  const k = cur.kind, w = winOf(k);
  setHTML($('#win'), WINS[k].map((v) => `<button type="button" data-win="${v}" aria-pressed="${v === w}">${v === 0 ? esc(t('win_all')) : k === 'vessel' ? esc(t('w_days', { n: v })) : `${v} h`}</button>`).join(''));
  if (!D) { el.innerHTML = `<p class="strip-empty">${esc(errCode ? t('w_bad_' + errCode) : t('w_loading'))}</p>`; setHTML($('#strip-legend'), ''); return; }
  const L = lanes().filter((l) => l.pts.length || l.type === 'bars' || l.type === 'ticks'); // an empty series or state band is left out
  const now = ms(D.now);
  const all = L.flatMap((l) => l.pts.map((p) => p.t)).filter(Number.isFinite);
  if (!all.length) {
    el.innerHTML = `<p class="strip-empty"><b>${esc(t('w_strip_empty'))}</b> ${esc(t('w_strip_empty_' + k))}</p>`;
    setHTML($('#strip-legend'), ''); $('#strip-hint').textContent = ''; return;
  }
  const start = k === 'vessel' ? now - w * 864e5 : w ? now - w * 3600e3 : Math.min(...all);
  const pad = Math.max((now - start) / 40, 60e3), d0 = start - pad, d1 = now + pad;
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 15;
  const W = Math.max(el.clientWidth - 32, 320), LW = Math.round(rem * 10.5), RW = Math.round(rem * 4.2), top = 4;
  const x = (v) => LW + ((Math.min(Math.max(v, d0), d1) - d0) / (d1 - d0)) * (W - LW - RW);
  const inWin = (p) => p.t >= d0 && p.t <= d1;
  let y = top, body = '';
  const geo = [];
  for (const l of L) {
    const H = Math.round(rem * (l.type === 'line' ? 2.7 : 2.15));
    const pts = l.pts.filter((p) => Number.isFinite(p.t) && (inWin(p) || (p.te && p.te >= d0 && p.t <= d1)));
    let g = `<g class="lane" data-lane="${esc(l.id)}"><rect class="lane-bg" x="0" y="${y}" width="${W}" height="${H}" rx="4"/>
      <line class="lane-rule" x1="0" x2="${W}" y1="${y + H}" y2="${y + H}"/>
      <text class="lane-label" x="6" y="${y + rem * 1.05}">${esc(l.label)}</text>${l.sub ? `<text class="lane-sub" x="6" y="${y + rem * 2}">${esc(l.sub)}</text>` : ''}`;
    const mid = y + H / 2;
    if (l.type === 'line') {
      const vs = pts.map((p) => p.v).filter((v) => v != null && Number.isFinite(v));
      let lo = l.min0 ? 0 : Math.min(...vs), hi = l.max != null ? Math.max(l.max, ...vs) : Math.max(...vs);
      if (!vs.length) { lo = 0; hi = 1; }
      if (hi === lo) { hi += 1; lo = l.min0 ? 0 : lo - 1; }
      const yv = (v) => y + H - 6 - ((v - lo) / (hi - lo)) * (H - 12);
      let dpath = '', prev = null;
      const gap = Math.max((d1 - d0) / 12, 3 * 3600e3 / (k === 'vessel' ? 1 : 12));
      for (const p of pts) {
        if (p.v == null || !Number.isFinite(p.v)) { prev = null; continue; }
        dpath += `${prev && p.t - prev.t < gap ? 'L' : 'M'}${x(p.t).toFixed(1)} ${yv(p.v).toFixed(1)}`;
        prev = p;
      }
      if (l.thr != null && l.thr <= hi) g += `<line class="thr" x1="${LW}" x2="${W - RW}" y1="${yv(l.thr)}" y2="${yv(l.thr)}"/><text class="thr-t" x="${LW + 4}" y="${yv(l.thr) - 3}">${esc(l.thrLabel || l.thr)}</text>`;
      g += `<path class="series${l.ref ? ' ref' : ''}" d="${dpath}"/>`;
      const dots = pts.length <= 80;
      for (const p of pts) {
        if (p.v == null || !Number.isFinite(p.v)) continue;
        if (p.st) g += `<circle cx="${x(p.t).toFixed(1)}" cy="${yv(p.v).toFixed(1)}" r="3.2" fill="none" stroke="${COLOR[p.st]}" stroke-width="1.6"/>`;
        else if (dots) g += `<circle cx="${x(p.t).toFixed(1)}" cy="${yv(p.v).toFixed(1)}" r="1.8" fill="${l.ref ? COLOR.muted : COLOR.text}"/>`;
      }
      const last = [...pts].reverse().find((p) => p.v != null && Number.isFinite(p.v));
      g += `<text class="lane-val" x="${W - RW + 4}" y="${y + rem * 1.05}">${last ? fmt(last.v, l.d) : '–'}${l.unit ? ' ' + esc(l.unit) : ''}</text>`;
      g += `<text class="scale" x="${W - RW + 4}" y="${y + H - 4}">${fmt(lo, l.d)}–${fmt(hi, l.d)}</text>`;
      geo.push({ l, pts, yv });
    } else if (l.type === 'band') {
      const lim = l.limit ? l.limit * 60e3 : 0;
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i], end = i + 1 < pts.length ? pts[i + 1].t : now;
        const segs = lim && end - p.t > lim ? [[p.t, p.t + lim, p.st], [p.t + lim, end, 'unknown']] : [[p.t, end, p.st]];
        for (const [a, b, st] of segs) {
          const xa = x(a), wd = Math.max(x(b) - xa, 1.5);
          g += st === 'unknown' ? `<rect x="${xa}" y="${mid - 4}" width="${wd}" height="7" fill="none" stroke="${COLOR.unknown}" stroke-dasharray="3 3"/>`
            : `<rect x="${xa}" y="${mid - 4.5}" width="${wd}" height="8" fill="${st === 'ok' ? COLOR.ok : `url(#p-${st === 'alert' ? 'alert' : 'warn'})`}"/>`;
        }
        g += p.sim ? `<path d="M${x(p.t).toFixed(1)} ${mid + 7}l2.5 4h-5z" fill="${COLOR[p.st]}" opacity=".8"/>` : `<line x1="${x(p.t).toFixed(1)}" x2="${x(p.t).toFixed(1)}" y1="${mid + 7}" y2="${mid + 12}" stroke="${COLOR[p.st]}"/>`;
      }
      const last = pts[pts.length - 1];
      if (last) g += `<text class="lane-val" x="${W - RW + 4}" y="${y + rem * 1.05}" fill="${COLOR[last.st]}" style="fill:${COLOR[last.st]}">${esc(CHAR[last.st])}</text>`;
      geo.push({ l, pts });
    } else if (l.type === 'bars') {
      for (const p of pts) {
        const xa = x(p.t), xb = x(p.te || p.t), wd = Math.max(xb - xa, 3);
        const fill = p.kind === 'gap' ? (p.st === 'warning' ? 'url(#p-warn)' : 'none') : p.kind === 'loitering' ? COLOR.muted : COLOR.text;
        g += p.kind === 'gap' && p.st !== 'warning' ? `<rect x="${xa}" y="${mid - 4}" width="${wd}" height="8" fill="none" stroke="${COLOR.unknown}" stroke-dasharray="3 3" data-key="${esc(p.key)}"/>`
          : `<rect x="${xa}" y="${mid - 5}" width="${wd}" height="10" rx="1" fill="${fill}" opacity="${p.kind === 'loitering' ? .7 : .92}" data-key="${esc(p.key)}"/>`;
        if (p.kind === 'port_visit' && wd > rem * 4 && p.raw.port) g += `<text class="bar-t" x="${xa + 4}" y="${mid + 4}">${esc(String(p.raw.port).slice(0, Math.floor(wd / (rem * .55))))}</text>`;
      }
      g += `<text class="lane-val" x="${W - RW + 4}" y="${y + rem * 1.05}">${pts.length}</text>`;
      geo.push({ l, pts });
    } else {
      for (const p of pts) {
        const c = l.color || COLOR[p.st] || COLOR.text, xp = x(p.t).toFixed(1), big = p.reject || (p.kind === 'pass' && p.st === 'warning');
        g += p.sim ? `<path d="M${xp} ${mid - 6}l4 8h-8z" fill="${c}" opacity=".9"/>` : `<line x1="${xp}" x2="${xp}" y1="${mid - (big ? 8 : 6)}" y2="${mid + (big ? 8 : 6)}" stroke="${c}" stroke-width="${big ? 2.5 : 1.6}"/>`;
      }
      g += `<text class="lane-val" x="${W - RW + 4}" y="${y + rem * 1.05}">${pts.length}</text>`;
      geo.push({ l, pts });
    }
    geo[geo.length - 1].y = y; geo[geo.length - 1].H = H;
    body += g + '</g>';
    y += H;
  }
  const span = d1 - d0, step = niceStep(span, Math.max(2, Math.min(9, Math.floor((W - LW - RW) / (rem * 5.5)))));
  let axis = '';
  for (const v of tsTicks(d0, d1, step)) { // round Romania-time ticks (days start at local midnight)
    const f = full(v), lbl = span > 2 * 864e5 ? f.slice(5, 10) : span > 864e5 ? `${f.slice(5, 10)} ${f.slice(11, 16)}` : f.slice(11, 16);
    axis += `<line class="grid" x1="${x(v)}" x2="${x(v)}" y1="0" y2="${y}"/><text class="axis" x="${x(v)}" y="${y + rem * 1.1}" text-anchor="middle">${lbl}</text>`;
  }
  // vessel: after GFW's last AIS position nothing is published yet; zero counts must not seem to cover that span
  let unpub = '';
  // from the earlier of GFW's last event and last AIS position: event lanes are unpublished from there too
  const lastAis = D.kind === 'vessel' && D.latency?.last_ais ? Math.min(...[D.latency.last_ais, D.latency.last_event].filter(Boolean).map(ms)) : null;
  if (lastAis && lastAis < now) {
    const xa = x(lastAis), wd = x(now) - xa;
    unpub = `<rect class="unpub" x="${xa}" y="1" width="${wd}" height="${y - 2}"/>`
      + (wd > t('w_unpub').length * rem * 0.45 ? `<text class="unpub-t" x="${xa + 5}" y="${y - 6}">${esc(t('w_unpub'))}</text>` : '');
  }
  el.innerHTML = `<svg height="${y + rem * 1.5}" role="img" aria-label="${esc(t('w_sec_signals'))}: ${esc(L.map((l) => l.label).join(', '))}">
    <defs><pattern id="p-alert" width="6" height="8" patternUnits="userSpaceOnUse"><rect width="3" height="8" fill="${COLOR.alert}"/></pattern>
    <pattern id="p-warn" width="18" height="10" patternUnits="userSpaceOnUse"><rect width="12" height="10" fill="${COLOR.warning}"/></pattern></defs>
    ${axis}${body}${unpub}<line class="now" x1="${x(now)}" x2="${x(now)}" y1="0" y2="${y}"/>
    <line class="cursor" id="cursor" x1="0" x2="0" y1="0" y2="${y}" visibility="hidden"/>
    <rect class="hit" x="${LW}" y="0" width="${W - LW - RW}" height="${y}"/></svg>`;
  SV = { d0, d1, LW, RW, W, geo, x };
  if (hoverT != null) moveCursor(hoverT);
  const leg = ['ok', 'warning', 'alert', 'unknown'].map((s) => `<span>${lc(s)}${esc(stL(s))} <span class="num">${CHAR[s]}</span></span>`).join('')
    + `<span><svg width="10" height="10"><line x1="5" x2="5" y1="1" y2="9" stroke="${COLOR.muted}"/></svg>${esc(t('tl_real'))}</span>`
    + `<span><svg width="10" height="10"><path d="M5 2l3.5 6h-7z" fill="${COLOR.muted}"/></svg>${esc(t('tl_simulated'))}</span>`
    + (k === 'site' ? `<span><svg width="10" height="10"><circle cx="5" cy="5" r="3.2" fill="none" stroke="${COLOR.alert}" stroke-width="1.6"/></svg>${esc(t('w_leg_rejected'))}</span>` : '')
    + (k === 'vessel' ? `<span><svg width="22" height="10"><rect x="1" y="1" width="20" height="8" fill="none" stroke="${COLOR.unknown}" stroke-dasharray="3 3"/></svg>${esc(t('w_unpub'))}</span>` : '')
    + `<span style="color:var(--focus)">┆ ${esc(t('tl_now'))}</span>`;
  setHTML($('#strip-legend'), leg);
  $('#strip-hint').textContent = t('w_strip_hint');
}
function niceStep(spanMs, maxTicks) {
  const mins = [1, 2, 5, 10, 15, 30, 60, 120, 180, 360, 720, 1440, 2880, 4320, 10080, 20160];
  return (mins.find((m) => spanMs / (m * 60e3) <= maxTicks) || 20160) * 60e3;
}
// the cursor: one time across every lane, with each lane's reading at that moment
function readAt(g, tm) {
  const tol = (SV.d1 - SV.d0) / 60;
  if (g.l.type === 'bars') return g.pts.find((p) => tm >= p.t - tol && tm <= (p.te || p.t) + tol) || null;
  if (g.l.type === 'band') { let best = null; for (const p of g.pts) if (p.t <= tm + tol) best = p; return best; }
  let best = null;
  for (const p of g.pts) if (!best || Math.abs(p.t - tm) < Math.abs(best.t - tm)) best = p;
  return best && Math.abs(best.t - tm) <= Math.max(tol, g.l.type === 'line' ? (SV.d1 - SV.d0) / 25 : tol) ? best : null;
}
function moveCursor(tm, cx, cy) {
  const c = $('#cursor');
  if (!c || !SV) return;
  const xp = SV.x(tm);
  c.setAttribute('x1', xp); c.setAttribute('x2', xp); c.setAttribute('visibility', 'visible');
  if (cx == null) return;
  const rows = SV.geo.map((g) => {
    const p = readAt(g, tm);
    if (!p) return `<div class="tip-r">${esc(g.l.label)}: –</div>`;
    const rec = p.i != null && p.v !== undefined ? R[p.i] : p;
    const val = g.l.type === 'line' ? `${fmt(p.v, g.l.d)}${g.l.unit ? ' ' + g.l.unit : ''}` : g.l.type === 'band' ? stL(p.st) : rec?.where || rec?.title || '';
    return `<div class="tip-r"><span style="color:var(--text)">${esc(g.l.label)}</span>: ${esc(val)}${p.st && g.l.type !== 'band' && SEV[p.st] != null ? ` <span class="c-${p.st}">${esc(stL(p.st))}</span>` : ''}</div>`;
  }).join('');
  showTip(`<div class="tip-h"><span class="num">${esc(full(tm))} ${esc(tz())}</span></div>${rows}`, cx, cy);
}
function laneAt(clientY) {
  const r = $('#strip svg').getBoundingClientRect(), yy = clientY - r.top;
  return SV.geo.find((g) => yy >= g.y && yy < g.y + g.H) || null;
}
$('#strip').addEventListener('pointermove', (e) => {
  if (!SV || !e.target.closest('svg')) return;
  const r = $('#strip svg').getBoundingClientRect(), xx = e.clientX - r.left;
  if (xx < SV.LW || xx > SV.W - SV.RW) { hideTip(); return; }
  hoverT = SV.d0 + ((xx - SV.LW) / (SV.W - SV.LW - SV.RW)) * (SV.d1 - SV.d0);
  moveCursor(hoverT, e.clientX, e.clientY);
  const g = laneAt(e.clientY), p = g && readAt(g, hoverT);
  for (const el of $$('#strip .lane.lit')) el.classList.remove('lit');
  if (g) $(`#strip .lane[data-lane="${CSS.escape(g.l.id)}"]`)?.classList.add('lit');
  setLit(p?.key || null);
});
$('#strip').addEventListener('pointerleave', () => { hoverT = null; hideTip(); $('#cursor')?.setAttribute('visibility', 'hidden'); for (const el of $$('#strip .lane.lit')) el.classList.remove('lit'); setLit(null); });
$('#strip').addEventListener('click', (e) => {
  if (!SV || hoverT == null) return;
  const g = laneAt(e.clientY), p = g && readAt(g, hoverT);
  const i = p ? (p.i != null ? p.i : R.indexOf(p)) : -1;
  if (i >= 0) openRec(i);
});
new ResizeObserver(() => D && renderStrip()).observe($('#strip'));

// ---------- history ----------
function renderHist() {
  const el = $('#hist');
  if (!D) { setHTML(el, `<p class="empty">${esc(errCode ? t('w_bad_' + errCode) : t('w_loading'))}</p>`); return; }
  const rows = [...R].reverse();
  $('#hist-hint').textContent = rows.length ? t('w_hist_hint', { n: rows.length }) : '';
  if (!rows.length) { setHTML(el, `<p class="empty">${esc(t('w_strip_empty_' + cur.kind))}</p>`); return; }
  const shown = rows.slice(0, 300);
  setHTML(el, `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>${esc(t('th_time'))}</th><th>${esc(t('w_th_signal'))}</th><th>${esc(t('th_status'))}</th><th>${esc(t('w_th_where'))}</th><th>${esc(t('w_th_detail'))}</th><th>${esc(t('w_th_origin'))}</th></tr></thead><tbody>
    ${shown.map((r) => `<tr class="pick" tabindex="0" data-rec="${r.i}" data-key="${esc(r.key)}">
      <td class="num t">${full(r.time)}${r.end ? `<div class="muted">→ ${full(r.end)}</div>` : ''}</td>
      <td class="hist-k"><span class="src-name">${esc(r.title)}</span>${r.sim ? simTag() : ''}</td>
      <td>${r.st ? `<div class="state c-${r.st}">${lc(r.st)}<div>${esc(stCap(r.st))}</div></div>` : '<span class="muted">–</span>'}</td>
      <td>${esc(r.where || '–')}</td><td class="r"><div class="reason">${esc(r.detail || '–')}</div></td>
      <td class="num t muted">${r.file ? `${esc(r.file)}:${r.line}` : esc(r.src === 'gfw' ? 'GFW API' : r.src === 'watch' ? 'adsb.lol' : r.src === 'monitor' ? 'adsb.jsonl' : r.src)}</td></tr>`).join('')}
    </tbody></table></div>${rows.length > shown.length ? `<p class="empty">${esc(t('w_hist_more', { n: shown.length, m: rows.length }))}</p>` : ''}`);
  markSel();
}

// ---------- details drawer (not modal) ----------
function openRec(i) { ui.sel = R[i] ? R[i].key : null; ui.selFrom = document.activeElement; renderDrawer(); $('#drawer-close')?.focus(); markSel(); }
function closeDrawer() { ui.sel = null; renderDrawer(); markSel(); ui.selFrom?.focus?.(); }
function markSel() { for (const r of $$('#hist tr[data-rec]')) r.classList.toggle('sel', !!ui.sel && r.dataset.key === ui.sel); }
function renderDrawer() {
  const d = $('#drawer');
  const r = ui.sel && R.find((x) => x.key === ui.sel);
  if (!r) { d.hidden = true; d.innerHTML = ''; return; }
  const fields = [[t('th_time'), `${full(r.time)} ${tz()}`], ...(r.end ? [[t('w_end'), `${full(r.end)} ${tz()}`]] : []), [t('w_th_where'), r.where],
    ...(r.lat != null ? [[t('w_position'), ll(r.lat, r.lon)]] : []), [t('w_th_origin'), r.file ? `${r.file}:${r.line}` : r.src === 'gfw' ? 'GFW API v3 /v3/events' : r.src],
    [t('det_data'), r.sim ? t('det_simulated') : t('det_real')]];
  const html = `<div class="dr-head"><div class="grow"><h2 id="drawer-title">${esc(r.title)}</h2><div class="dr-sub">${r.st ? `<div class="state c-${r.st}">${lc(r.st)}<div>${esc(stCap(r.st))}<small>${CHAR[r.st]}</small></div></div>` : ''}<span>${esc(titleOf(cur))}</span>${r.sim ? simTag() : ''}</div></div>
    <button type="button" class="icon-btn" id="drawer-close" aria-label="${esc(t('det_close'))}" title="${esc(t('det_close'))}">${ICON.close}</button></div>
    <div class="dr-sec"><p class="dr-reason">${esc(r.detail || '–')}</p></div>
    <div class="dr-sec"><dl class="dl">${fields.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl></div>
    <div class="dr-sec"><details open><summary>${esc(t('det_json'))}</summary><pre class="json">${esc(JSON.stringify(r.raw, null, 2))}</pre></details></div>
    ${r.src === 'gfw' || r.kind === 'pass' ? `<div class="dr-sec limits">${GFW}</div>` : ''}`;
  setHTML(d, html);
  d.hidden = false;
}

// ---------- interaction ----------
let litKey = null;
function setLit(k) {
  if (k === litKey) return;
  litKey = k;
  for (const el of $$('.lit:not(.lane)')) el.classList.remove('lit');
  if (k) for (const el of $$(`[data-key="${CSS.escape(k)}"]`)) el.classList.add('lit');
}
document.addEventListener('pointerover', (e) => { if (e.target.closest?.('#strip')) return; setLit(e.target.closest?.('[data-key]')?.dataset.key || null); });
document.addEventListener('click', (e) => {
  if (e.target.closest('#drawer-close')) return closeDrawer();
  const rm = e.target.closest('[data-rm]');
  if (rm) {
    const x = watchlist[Number(rm.dataset.rm)];
    watchlist.splice(Number(rm.dataset.rm), 1); saveWatch();
    if (x && keyOf(x) === keyOf(cur) && watchlist.length) switchTo(watchlist[0]); else renderRail();
    return;
  }
  const ti = e.target.closest('[data-ti]');
  if (ti) { const x = watchlist[Number(ti.dataset.ti)]; if (x && keyOf(x) !== keyOf(cur)) switchTo(x); return; }
  const pick = e.target.closest('[data-pick]');
  if (pick && D?.kind === 'vessel') {
    const c = D.candidates.find((x) => x.id === pick.dataset.pick);
    if (c) { const w = watchlist.find((x) => keyOf(x) === keyOf(cur) || (x.kind === 'vessel' && x.q === cur.q)); if (w) Object.assign(w, { id: c.id, label: c.name, picked: true }); saveWatch(); switchTo({ ...cur, id: c.id, label: c.name, picked: true }); }
    return;
  }
  const rec = e.target.closest('[data-rec]');
  if (rec && !e.target.closest('a')) return openRec(Number(rec.dataset.rec));
  const col = e.target.closest('.collapse');
  if (col) {
    const card = col.closest('.card'), id = card.dataset.panel;
    card.classList.toggle('closed');
    const closed = card.classList.contains('closed');
    col.setAttribute('aria-expanded', !closed);
    closed ? ui.closed.add(id) : ui.closed.delete(id);
    store.set('ts.wclosed', [...ui.closed]);
    if (!closed && id === 'wmap') redrawMap();
    if (!closed && id === 'strip' && D) renderStrip();
    return;
  }
  const kb = e.target.closest('#add-kind button');
  if (kb) { ui.addKind = kb.dataset.kind; renderAdd(); $('#add-err').hidden = true; return; }
  const b = e.target.closest('button[data-mode],button[data-lang],button[data-win]');
  if (!b) return;
  if (b.dataset.mode && b.dataset.mode !== ui.mode) { ui.mode = b.dataset.mode; D = null; ui.sel = null; map.fitted = false; render(); loadMeta().then(loadTarget); }
  if (b.dataset.lang && b.dataset.lang !== ui.lang) { ui.lang = b.dataset.lang; loadMeta().then(() => { render(); loadTarget(); }); }
  if (b.dataset.win) {
    ui.win[cur.kind] = Number(b.dataset.win); store.set('ts.wwin', ui.win);
    if (cur.kind === 'vessel') { D = null; render(); loadTarget(); } else renderStrip();
  }
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && ui.sel) return closeDrawer();
  const row = e.target.closest?.('tr[data-rec], .ti[data-ti]');
  if (row && (e.key === 'Enter' || e.key === ' ') && !e.target.closest('button')) { e.preventDefault(); row.click(); }
});
$('#add').addEventListener('submit', (e) => {
  e.preventDefault();
  const err = $('#add-err');
  for (const i of $$('#add input')) i.removeAttribute('aria-invalid');
  let x = null, bad = null;
  if (ui.addKind === 'vessel') {
    const q = $('#f-q').value.trim();
    if (/^\d+$/.test(q) && !MMSI.test(q) && q.length !== 7) bad = ['f-q', 'vessel_digits'];
    else if (!q) bad = ['f-q', 'vessel_empty'];
    else x = validTarget({ kind: 'vessel', q, label: '' }) || (bad = ['f-q', 'vessel_name'], null);
  } else if (ui.addKind === 'point') {
    const lat = $('#f-lat').value.trim(), lon = $('#f-lon').value.trim(), r = $('#f-r').value.trim() || String(M.radius_default);
    if (!(lat !== '' && Math.abs(+lat) <= 90)) bad = ['f-lat', 'lat'];
    else if (!(lon !== '' && Math.abs(+lon) <= 180)) bad = ['f-lon', 'lon'];
    else if (!(+r >= 1 && +r <= M.radius_max)) bad = ['f-r', 'radius'];
    else x = validTarget({ kind: 'point', lat, lon, r, label: $('#f-label').value.trim() });
  } else x = validTarget({ kind: 'site', site: $('#f-site').value });
  if (!x) { err.textContent = t('w_bad_' + (bad?.[1] || 'kind'), { max: M.radius_max }); err.hidden = false; if (bad) { $('#' + bad[0]).setAttribute('aria-invalid', 'true'); $('#' + bad[0]).focus(); } return; }
  err.hidden = true;
  const known = watchlist.find((w) => keyOf(w) === keyOf(x) || (x.kind === 'vessel' && w.kind === 'vessel' && w.q === x.q));
  if (!known) { watchlist.push(x); saveWatch(); }
  for (const i of $$('#add input')) i.value = '';
  switchTo(known || x);
});

// ---------- start ----------
$('#zoom-in').innerHTML = ICON.plus; $('#zoom-out').innerHTML = ICON.minus; $('#zoom-fit').innerHTML = ICON.fit;
for (const b of $$('.collapse')) b.innerHTML = ICON.chev;
for (const card of $$('.card[data-panel]')) if (ui.closed.has(card.dataset.panel)) { card.classList.add('closed'); $('.collapse', card).setAttribute('aria-expanded', 'false'); }
(async function start() {
  await loadMeta();
  render();
  loadTarget();
  setInterval(loadMeta, META_MS);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) loadMeta().then(loadTarget); });
})();
