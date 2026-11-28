/* TrueSignal dashboard. Renders /api/state (dashboard/server.py); all verdict logic stays in Python.
   Everything that comes from events is escaped (esc) before it reaches the DOM (C4). */
'use strict';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const SOURCES = ['galileo', 'copernicus', 'kineis', 'cams', 'egnos', 'maritime', 'adsb', 'scada', 'cargo'];
const MODES = ['live', 'drill', 'mock', 'wind', 'cargo'];
const SEV = { ok: 0, unknown: 1, warning: 2, alert: 3 };
const CHAR = { ok: 'F G', warning: 'Fl Y', alert: 'Q R', unknown: 'Unlit' }; // IALA light characteristics
const tok = (n) => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim(); // colours come from the palette in style.css
const COLOR = { ok: tok('ok'), warning: tok('warn'), alert: tok('alert'), unknown: tok('unk'), muted: tok('muted') };
const REFRESH_MS = 5000;
const ROWS = 200;
// GFW: attribution + the non-commercial note, in the chosen language at render time (an object, so ${GFW} still works)
const GFW = { toString: () => 'Powered by <a href="https://globalfishingwatch.org" target="_blank" rel="noopener">Global Fishing Watch</a>. <span class="muted">' + esc(t('gfw_noncommercial')) + '</span>' };
const svg = (d) => `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const ICON = {
  close: svg('<path d="M4 4l8 8M12 4l-8 8"/>'),
  full: svg('<path d="M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10"/>'),
  exit: svg('<path d="M6 2.5V6H2.5M13.5 6H10V2.5M10 13.5V10h3.5M2.5 10H6v3.5"/>'),
  plus: svg('<path d="M8 3.5v9M3.5 8h9"/>'),
  minus: svg('<path d="M3.5 8h9"/>'),
  chev: svg('<path d="M4 6l4 4 4-4"/>'),
  down: svg('<path d="M8 2.5v8M4.5 7.5L8 11l3.5-3.5M3 13.5h10"/>'),
};

// ---------- UI state (mode and language in the URL, so they survive a reload) ----------
// localStorage can be blocked (Safari with site data blocked, embedded previews) or hold a bad value: never fatal
const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* not stored: the choice lasts for this page only */ } },
};
const WINS = [0, 1, 6, 24];
function storedClosed() {
  try { const a = JSON.parse(store.get('ts.closed') || '[]'); return Array.isArray(a) ? a.filter((x) => typeof x === 'string') : []; } catch { return []; }
}
const params = new URLSearchParams(location.search);
const ui = {
  mode: MODES.includes(params.get('mode')) ? params.get('mode') : null, // null: server default
  lang: params.get('lang') === 'ro' ? 'ro' : 'en',
  win: WINS.includes(Number(store.get('ts.win') ?? 6)) ? Number(store.get('ts.win') ?? 6) : 6,
  rec: 'alerts', recAll: false,
  sel: null, // {kind:'source', site, source} | {kind:'event', file, line} | {kind:'corr', site, type}
  closed: new Set(storedClosed()),
  openPlans: new Set(),
  jsonOpen: false, // the drawer's "Raw JSON" <details>: stays open across refreshes

};
let S = null; // last good state
let T = {};
let lostAt = null;
let reqId = 0;

function t(key, vars) {
  let s = T[key] ?? key;
  if (vars) s = s.replace(/\{(\w+)(?::(\w+))?\}/g, (m, k, spec) => (k in vars ? (spec === '02d' ? String(vars[k]).padStart(2, '0') : vars[k]) : m));
  return s;
}
const label = (src) => t('src_' + src);
const siteName = (id) => (id ? t('site_' + id) : t('global'));
const stL = (st) => t('st_' + st);
// times on screen: Romania time (time.js); the data and the API stay UTC
const full = (iso) => tsLocal(iso) || '–';
const hms = (iso) => full(iso).slice(11, 19) || '–';
const hm = (iso) => full(iso).slice(11, 16) || '–';
const dayOf = (iso) => full(iso).slice(0, 10);
const fullTz = (iso) => `${full(iso)} ${t('tz')}`;
const ms = (iso) => Date.parse(iso);
const sinceStr = (iso) => (!iso ? '–' : S && dayOf(iso) !== dayOf(S.now) ? full(iso) : hms(iso)); // a dispatcher must not read an old start as today
function age(sec) {
  if (sec == null) return '–';
  const s = Math.max(Math.floor(sec), 0);
  if (s < 60) return t('age_s', { n: s });
  if (s < 3600) return t('age_m', { n: Math.floor(s / 60) });
  if (s < 86400) return t('age_h', { h: Math.floor(s / 3600), m: Math.floor((s % 3600) / 60) });
  return t('age_d', { d: Math.floor(s / 86400), h: Math.floor((s % 86400) / 3600) });
}
const lc = (st) => `<span class="lc ${st}" aria-hidden="true"></span>`;
const stCap = (st) => (st === 'ok' ? 'OK' : stL(st).charAt(0).toUpperCase() + stL(st).slice(1));
const stateCell = (st) => `<div class="state c-${st}">${lc(st)}<div>${esc(stCap(st))}<small>${CHAR[st]}</small></div></div>`;
const simTag = () => `<span class="sim">${esc(t('simulated_tag'))}</span>`;
// Which piece of the product a source belongs to (docs/use-cases.md): the GNSS sensor at the site, the signed field box,
// our analysis, the operator's own system, or free public data. A Galileo stream at the site is the sensor; the global feed is public.
const PIECE = { kineis: 'box', cargo: 'analysis', scada: 'ops', copernicus: 'public', cams: 'public', egnos: 'public', maritime: 'public', adsb: 'public' };
const pieceOf = (r) => (r.source === 'galileo' ? (r.decided_by === 'site' ? 'sensor' : 'public') : PIECE[r.source] || 'public');
const pieceTag = (r) => `<span class="piece-tag p-${pieceOf(r)}">${esc(t('piece_' + pieceOf(r)))}</span>`;
// a Kineis message that arrived over USB (details.source_path), not through the satellite
const usbTag = (ev) => (ev?.source === 'kineis' && ev?.details?.source_path === 'usb' ? `<span class="sim">${esc(t('usb_tag'))}</span>` : '');
// evidence published after "now" (details.available_at): listed, but not part of the verdict yet
const laterTag = (e) => (e.later ? `<span class="sim" title="${esc(t('later_tip'))}">${esc(t('later_tag', { t: full(e.later) }))}</span>` : '');
const altTags = (c) => (c.alt_cause || []).map((a) => `<span class="sim nat">${esc(t('corr_alt_' + a))}</span>`).join('');
const natTag = () => `<span class="sim nat">${esc(t('natural_tag'))}</span>`; // Kp storm on a degraded ADS-B reading
// "In plain words" (docs/plain-language.json, loaded by server.py): only the texts that exist, never a made-up one
function plainHtml(p, natural) {
  const rows = p ? [['plain_what', p.what_happened], ['plain_why', p.why_it_matters], ['plain_first', p.first_action]].filter(([, v]) => v) : [];
  const nat = natural && S.plain?.natural_cause ? `<p class="plain-nat">${esc(S.plain.natural_cause)}</p>` : '';
  if (!rows.length && !nat) return '';
  return `<div class="dr-sec plain"><h3>${esc(t('plain_title'))}</h3>${rows.map(([k, v]) => `<div class="plain-row"><b>${esc(t(k))}</b><p>${esc(v)}</p></div>`).join('')}${nat}</div>`;
}
// ADS-B "Characterization" (adsb.characterize + adsb.describe on the server): where, how long, how bad, jamming or
// spoofing hint. The jamming type is never claimed: ADS-B sees the effect on aircraft, not the signal.
function charHtml(ch, stale) {
  const tx = ch?.text;
  if (!tx?.lines?.length) return '';
  return `<div class="dr-sec charz"><h3>${esc(t('ch_title'))}</h3>${stale ? `<p class="muted ch-old">${esc(t('ch_stale'))}</p>` : ''}
    <dl class="dl ch-dl">${tx.lines.map((l) => `<dt>${esc(l.label)}</dt><dd>${esc(l.text)}</dd>`).join('')}</dl>
    <p class="ch-type">${esc(tx.type_note)}</p></div>`;
}
// Replace a region only when its HTML changed: hover, open <details> and the focused row survive a refresh.
function setHTML(el, html) { if (el._html !== html) { el.innerHTML = html; el._html = html; } }
const worst = (xs) => xs.reduce((a, b) => (SEV[b] > SEV[a] ? b : a), 'ok');

// Response plans come from docs/response-plan*.md (repo text, not events); escaped, then a small Markdown subset.
function md(text) {
  const inline = (s) => s.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, a, h) => (/^https?:/.test(h) ? `<a href="${h}" target="_blank" rel="noopener">${a}</a>` : a));
  let out = '', list = null, para = [];
  const flushP = () => { if (para.length) { out += `<p>${inline(para.join(' '))}</p>`; para = []; } };
  const flushL = () => { if (list) { out += `</${list}>`; list = null; } };
  for (const l of esc(text).split('\n')) {
    let m;
    if (!l.trim()) { flushP(); flushL(); continue; }
    if ((m = l.match(/^(#{1,4})\s+(.*)/))) { flushP(); flushL(); out += `<h3>${inline(m[2])}</h3>`; continue; }
    if ((m = l.match(/^\s*(?:\d+\.|[-*])\s+(.*)/))) {
      flushP();
      const type = /^\s*\d/.test(l) ? 'ol' : 'ul';
      if (list !== type) { flushL(); out += `<${type}>`; list = type; }
      out += `<li>${inline(m[1])}</li>`;
      continue;
    }
    flushL(); para.push(l.trim());
  }
  flushP(); flushL();
  return out;
}
const planHtml = (key) => (S.plans[key] ? `<div class="md">${md(S.plans[key])}</div>`
  : `<p class="muted">${esc(t('plan_missing', { key, file: S.plan_file }))}</p>`);

// ---------- data ----------
async function load() {
  const id = ++reqId;
  const q = new URLSearchParams({ lang: ui.lang });
  if (ui.mode) q.set('mode', ui.mode);
  try {
    const r = await fetch('/api/state?' + q, { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const data = await r.json();
    if (id !== reqId) return; // a newer request (mode/language change) is on its way
    S = data; T = S.t; ui.mode = S.mode; lostAt = null;
    history.replaceState(null, '', `?mode=${S.mode}&lang=${S.lang}${location.hash}`);
    render();
  } catch (e) {
    if (id !== reqId) return;
    lostAt = lostAt || new Date();
    if (S) renderNotices();
    else document.getElementById('notices').innerHTML = `<div class="notice warn"><b>Connection lost</b><span>${esc(e.message)}</span></div>`;
  }
}
// no polling while the tab is hidden; a fresh state as soon as it is visible again
async function tick() { if (!document.hidden) await load(); setTimeout(tick, REFRESH_MS); }
document.addEventListener('visibilitychange', () => { if (!document.hidden && S) load(); });

// /api/state carries no details for the event list (it was ~1.7 MB every 5 s live); the drawer asks for one event
const evCache = new Map();
function eventDetails(ev) {
  const key = `${S.mode}|${S.lang}|${ev.file}|${ev.line}`;
  const hit = evCache.get(key);
  if (hit) return hit;
  if (evCache.size > 200) evCache.clear();
  evCache.set(key, { pending: true });
  const q = new URLSearchParams({ mode: S.mode, lang: S.lang, file: ev.file, line: ev.line });
  fetch('/api/event?' + q, { cache: 'no-store' })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('HTTP ' + r.status))))
    .then((full) => evCache.set(key, { ev: full }))
    .catch((e) => evCache.set(key, { error: e.message || String(e) }))
    .finally(() => { if (ui.sel?.kind === 'event') renderDrawer(); });
  return evCache.get(key);
}

// ---------- render ----------
function render() {
  document.documentElement.lang = S.lang;
  for (const el of $$('[data-t]')) if (el.dataset.t in T) el.textContent = t(el.dataset.t);
  for (const el of $$('[data-tip]')) { el.title = t(el.dataset.tip); el.setAttribute('aria-label', t(el.dataset.tip)); }
  for (const b of $$('.collapse')) b.setAttribute('aria-label', t('ui_collapse'));
  $('#zoom-in').setAttribute('aria-label', t('ui_zoom_in')); $('#zoom-out').setAttribute('aria-label', t('ui_zoom_out'));
  const focused = document.activeElement?.dataset?.sel, focusedIn = document.activeElement?.closest?.('[id]')?.id;
  renderTop(); renderNotices(); renderSites(); renderMap(); renderTimeline(); renderActive(); renderRecords(); renderDrawer();
  // a refresh that rebuilt the focused row puts keyboard focus back on its replacement
  if (focused && document.activeElement === document.body) $(`#${focusedIn} [data-sel="${CSS.escape(focused)}"]`)?.focus();
  markSel(); relight();
  window.dispatchEvent(new Event('ts:render')); // globe.js follows the sites and the language
}

// header clock: date (shown from 1680px) + time; the full stamp stays in the title
function renderClock(iso) {
  const el = $('#clock'), f = full(iso);
  el.replaceChildren(Object.assign(document.createElement('span'), { className: 'clock-d', textContent: f.slice(0, 11) }), f.slice(11));
  el.title = `${f} ${t('tz')} (${(iso || '').slice(0, 19).replace('T', ' ')} UTC)`;
}
function renderTop() {
  $('#clock-label').textContent = t('clock_' + S.clock);
  renderClock(S.now);
  setHTML($('#data'), `<span class="num">${esc(S.events_dir)}</span> · ${esc(t('data_val', { events: S.n_events, files: S.n_files }))}`);
  for (const b of $$('#mode button')) { b.textContent = t('mode_' + b.dataset.mode); b.setAttribute('aria-pressed', b.dataset.mode === S.mode); }
  for (const b of $$('#lang button')) b.setAttribute('aria-pressed', b.dataset.lang === S.lang);
  for (const b of $$('#win button')) b.setAttribute('aria-pressed', Number(b.dataset.win) === ui.win);
  $('#nav-watch').href = `/watch?mode=${S.mode}&lang=${S.lang}`; // Watch: one target followed in time (watch.js)
  $('#nav-story').href = `/story?case=${S.story || 'wind'}&lang=${S.lang}`; // the two use cases in four steps (story.js)
  const o = $('#overall');
  o.className = 'overall ' + S.overall;
  o.innerHTML = `${lc(S.overall)}<span class="k">${esc(t('overall'))}</span><span class="c-${S.overall}">${esc(stL(S.overall).toUpperCase())}</span>${S.overall_simulated ? simTag() : ''}`;
  document.title = `${stL(S.overall).toUpperCase()} · TrueSignal`;
}

function renderNotices() {
  const n = [];
  // i18n.py strings may carry <code>: they are repo text, not event data
  if (lostAt) n.push(`<div class="notice warn"><b>${esc(t('ui_conn_lost_label'))}</b><span>${esc(t('ui_conn_lost', { t: hms(lostAt) + ' ' + t('tz') }))}</span></div>`);
  if (S.mode === 'drill') n.push(`<div class="notice"><b>${esc(t('notice_drill_label'))}</b><span>${t('notice_drill')}</span></div>`);
  if (S.story) n.push(`<div class="notice"><b>${esc(t('notice_story_label'))}</b><span>${t('notice_story')} <a href="/story?case=${S.story}&lang=${S.lang}">${esc(t('nav_story'))} →</a></span></div>`);
  if (!S.dir_exists) n.push(`<div class="notice warn"><b>${esc(t('notice_nodata_label'))}</b><span>${t('notice_nodata', { dir: esc(S.events_dir) })}</span></div>`);
  if (!Object.keys(S.plans).length) n.push(`<div class="notice warn"><b>${esc(t('notice_noplan_label'))}</b><span>${t('notice_noplan', { file: esc(S.plan_file) })}</span></div>`);
  setHTML($('#notices'), n.join(''));
}

function scopeText(r) {
  if (!r.decided_by) return t('scope_none');
  let s = t('scope_' + r.decided_by);
  for (const [k, st] of Object.entries(r.other || {})) s += ' · ' + t('scope_other', { scope: k === 'global' ? t('global') : t('scope_site'), status: stL(st) });
  return s;
}
const siteSince = (site) => site.sources.filter((r) => r.status === site.status && r.since).map((r) => r.since).sort()[0];
const sheetUrl = (site, fmt) => `/api/sheet?${new URLSearchParams({ mode: S.mode, lang: S.lang, site, fmt })}`;
const reportUrl = (site, stage, fmt) => `/api/report?${new URLSearchParams({ mode: S.mode, lang: S.lang, site, stage, fmt })}`;
// NIS2/CER report draft (report/nis2.py), only for a degraded site: an ok verdict does not call for a report
const reportBtns = (site) => (!S.report_stages?.length || !['alert', 'warning'].includes(site.status) ? ''
  : `<span class="rep rep-${site.status}" role="group" aria-label="${esc(t('rep_label'))}"><span class="rep-k">${esc(t('rep_label'))}</span>${S.report_stages.map((st) => `<a class="btn" href="${reportUrl(site.id, st, 'md')}" download title="${esc(t('rep_tip_' + st))}" aria-label="${esc(t('rep_label') + ' · ' + t('rep_tip_' + st))}">${ICON.down}${esc(t('rep_' + st))}</a>`).join('')}</span>`);

const custodyUrl = (site, fmt) => `/api/custody?${new URLSearchParams({ mode: S.mode, lang: S.lang, site, fmt })}`;
const custodyBtns = (site) => `<span class="rep"><a class="btn" href="${custodyUrl(site.id, 'md')}" download>${ICON.down}${esc(t('btn_custody_md'))}</a><a class="btn" href="${custodyUrl(site.id, 'json')}" download>${ICON.down}${esc(t('btn_custody_json'))}</a></span>`;

function renderSites() {
  setHTML($('#sites'), S.sites.map((site) => {
    const since = siteSince(site);
    const now = (src) => site.sources.find((r) => r.source === src)?.status || 'unknown';
    const adsbRow = site.sources.find((r) => r.source === 'adsb');
    const chLine = (c) => { // short characterization under a GNSS incident that includes ADS-B
      const b = adsbRow?.characterization?.text?.brief;
      return c.type === 'gnss_interference' && b && c.sources.some((x) => x.source === 'adsb')
        ? `<div class="incident-ch"><b>${esc(t('ch_banner'))}</b> ${esc(b)}. <span class="ch-type">${esc(t('ch_type_short'))}</span></div>` : '';
    };
    const incidents = S.correlations.filter((c) => c.site === site.id).map((c) => `
      <div class="incident s-${worst(c.sources.map((x) => x.status))}${chLine(c) ? ' has-ch' : ''}" title="${esc(t('corr_explain_' + c.type))}">
        <div class="incident-t">${esc(t('corr_short_' + c.type))}<div class="incident-k">${esc(t('corr_conf_' + c.confidence))}${c.simulated ? simTag() : ''}${c.natural ? natTag() : ''}${altTags(c)}</div>${S.plain?.correlations?.[c.type]?.what_happened ? `<div class="incident-p">${esc(S.plain.correlations[c.type].what_happened)}</div>` : ''}</div>
        <div class="chips">${c.sources.map((x) => `<span class="tag c-${now(x.source)}" title="${esc(stL(now(x.source)))}">${lc(now(x.source))}${esc(t('lane_' + x.source))}<span class="num">${x.delayed ? esc(dayOf(x.pass_time || x.time)) : x.since && dayOf(x.since) !== dayOf(S.now) ? esc(full(x.since).slice(0, 16)) : hm(x.since)}</span></span>`).join('')}</div>
        <button type="button" class="btn" data-corr="${esc(c.site)}|${esc(c.type)}">${esc(t('ui_open_plan'))}</button>
        ${chLine(c)}
      </div>`).join('');
    const rows = site.sources.map((r) => `
      <tr class="pick" tabindex="0" data-sel="source|${site.id}|${r.source}" data-key="${site.id}:${r.source}">
        <td class="st">${stateCell(r.status)}</td>
        <td><span class="src-name">${esc(label(r.source))}</span>${pieceTag(r)}${r.simulated ? simTag() : ''}${usbTag(r.event)}${r.natural ? natTag() : ''}<div class="reason" title="${esc(r.reason)}">${esc(r.reason || '–')}</div></td>
        <td class="age num"><b>${age(r.age_s)}</b>${r.since ? esc(t('since', { t: sinceStr(r.since) })) : ''}<div class="scope">${esc(scopeText(r))}</div></td>
      </tr>`).join('');
    const gfw = site.sources.some((r) => r.source === 'maritime') ? `<span>${esc(t('gfw_card'))} ${GFW}</span>` : '';
    return `<article class="site s-${site.status}">
      <div class="site-head">
        <div><h2>${esc(siteName(site.id))}</h2>
          <div class="site-id num">${site.id} · ${site.lat.toFixed(3)}, ${site.lon.toFixed(3)} · ${esc(t('tt_sources_live', { live: site.live, total: site.total }))}</div>
          <div class="site-note">${esc(t('note_' + site.id))}</div></div>
        <div class="verdict"><div class="verdict-w c-${site.status}">${esc(stL(site.status))}</div>
          <div class="verdict-c">${lc(site.status)}<span class="num">${CHAR[site.status]}</span>${since ? esc(t('since', { t: hm(since) })) : ''}${site.simulated ? simTag() : ''}</div></div>
      </div>
      ${incidents}
      <table class="src-rows"><thead><tr><th>${esc(t('th_status'))}</th><th>${esc(t('th_source_reason'))}</th><th style="text-align:right">${esc(t('th_last_event'))}</th></tr></thead><tbody>${rows}</tbody></table>
      <div class="site-foot">${gfw}${site.mobile ? custodyBtns(site) : reportBtns(site)}<span class="btns">
        <a class="btn" href="${sheetUrl(site.id, 'md')}" download>${ICON.down}${esc(t('btn_sheet_md'))}</a>
        <a class="btn" href="${sheetUrl(site.id, 'json')}" download>${ICON.down}${esc(t('btn_sheet_json'))}</a></span></div>
    </article>`;
  }).join(''));
}

// ---------- map: Esri World Imagery tiles (marks.js) + our own markers (no library, no CDN script) ----------
const map = { z: 9, cx: 0, cy: 0, fitted: false, imgs: new Map(), marks: [] };
const mapEl = $('#map');
function proj(lat, lon, z) {
  const n = 256 * 2 ** z, s = Math.sin((lat * Math.PI) / 180);
  return [((lon + 180) / 360) * n, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n];
}
function fitMap() {
  const pts = [...S.sites.map((s) => [s.lat, s.lon]), ...S.vessels.map((v) => [v.lat, v.lon]), ...S.aircraft.map((a) => [a.lat, a.lon]),
    ...(S.zones || []).flatMap((z) => [[z.lat + z.radius_km / 111.32, z.lon], [z.lat - z.radius_km / 111.32, z.lon]])];
  const w = mapEl.clientWidth, h = mapEl.clientHeight;
  if (!w || !h) return;
  for (let z = 12; z >= 3; z--) {
    const xy = pts.map(([a, b]) => proj(a, b, z));
    const xs = xy.map((p) => p[0]), ys = xy.map((p) => p[1]);
    if (Math.max(...xs) - Math.min(...xs) + 160 <= w && Math.max(...ys) - Math.min(...ys) + 160 <= h) {
      Object.assign(map, { z, cx: (Math.max(...xs) + Math.min(...xs)) / 2, cy: (Math.max(...ys) + Math.min(...ys)) / 2, fitted: true });
      return;
    }
  }
}
function drawTiles() {
  const w = mapEl.clientWidth, h = mapEl.clientHeight, x0 = map.cx - w / 2, y0 = map.cy - h / 2, n = 2 ** map.z;
  const want = new Set();
  for (let tx = Math.floor(x0 / 256); tx <= Math.floor((x0 + w) / 256); tx++) {
    for (let ty = Math.floor(y0 / 256); ty <= Math.floor((y0 + h) / 256); ty++) {
      if (ty < 0 || ty >= n) continue;
      const key = `${map.z}/${tx}/${ty}`;
      want.add(key);
      let pair = map.imgs.get(key);
      if (!pair) { // satellite imagery + labels (marks.js)
        pair = tsTileImgs(map.z, tx, ty, $('#tiles'));
        map.imgs.set(key, pair);
      }
      for (const img of pair) { img.style.left = `${tx * 256 - x0}px`; img.style.top = `${ty * 256 - y0}px`; }
    }
  }
  for (const [key, pair] of map.imgs) if (!want.has(key)) { pair.forEach((i) => i.remove()); map.imgs.delete(key); }
}
function drawMarks() {
  const w = mapEl.clientWidth, h = mapEl.clientHeight;
  for (const m of map.marks) {
    const [x, y] = proj(m.lat, m.lon, map.z);
    m.el.style.left = `${x - map.cx + w / 2 + (m.dx || 0)}px`;
    m.el.style.top = `${y - map.cy + h / 2 + (m.dy || 0)}px`;
    if (m.km) { const d = 2 * Math.abs(proj(m.lat + m.km / 111.32, m.lon, map.z)[1] - y); m.el.style.width = m.el.style.height = `${d.toFixed(1)}px`; }
    if (m.labelEl) { m.labelEl.style.left = m.el.style.left; m.labelEl.style.top = m.el.style.top; }
  }
}
function redrawMap() { if (S) { drawTiles(); drawMarks(); } }

function renderMap() {
  if (!map.fitted) fitMap();
  const marks = [];
  for (const site of S.sites) {
    const issues = site.sources.filter((r) => r.status !== 'ok').sort((a, b) => SEV[b.status] - SEV[a.status]).slice(0, 4)
      .map((r) => `${stL(r.status)}: ${label(r.source)}`).join(' · ');
    marks.push({ cls: `mk mk-site${site.mobile ? ' mk-mobile' : ''} st-${site.status} c-${site.status}`, lat: site.lat, lon: site.lon, key: `site:${site.id}`, label: siteName(site.id),
      tip: [siteName(site.id), site.status, `${t('tt_site_verdict')} · ${t('tt_sources_live', { live: site.live, total: site.total })}`, issues, ''] });
    // each source orbits its site marker at a fixed angle, so the sources at one place stay readable
    site.sources.forEach((r) => {
      const ev = r.event;
      if (!ev || ev.lat == null) return;
      const atSite = Math.abs(ev.lat - site.lat) < 0.02 && Math.abs(ev.lon - site.lon) < 0.02;
      const a = ((-90 + (SOURCES.indexOf(r.source) * 360) / SOURCES.length) * Math.PI) / 180;
      // shape = source (marks.js glyph), colour and badge border = state, rounded square = simulated
      marks.push({ cls: `mk mk-ic st-${r.status} c-${r.status}${r.simulated ? ' sim' : ''}`, icon: tsSvg(r.source), lat: atSite ? site.lat : ev.lat, lon: atSite ? site.lon : ev.lon,
        dx: atSite ? 36 * Math.cos(a) : 0, dy: atSite ? 36 * Math.sin(a) : 0, key: `${site.id}:${r.source}`, sel: `source|${site.id}|${r.source}`,
        tip: [label(r.source), r.status, `${siteName(site.id)} · ${fullTz(ev.time)}`, r.reason, r.simulated ? t('simulated_tag') : ''] });
    });
  }
  for (const v of S.vessels) {
    marks.push({ cls: 'mk mk-plain mk-ship', icon: tsSvg('vessel'), lat: v.lat, lon: v.lon, key: `${v.site}:maritime`, sel: `source|${v.site}|maritime`,
      tip: [t('tt_vessel_title'), null, t('tt_detections', { n: v.n }), `${t('tt_pass', { t: v.pass_time || '–' })} · GFW`, v.simulated ? t('simulated_tag') : ''] });
  }
  for (const a of S.aircraft) { // aircraft from the site's last ADS-B reading: anywhere in the reading's radius, not at the site
    const where = t('tt_aircraft_where', { r: a.radius_nm ?? '–', site: t('site_gen_' + a.site), km: a.dist_km ?? '–' });
    marks.unshift({ cls: `mk mk-plain mk-plane${a.excluded ? ' excl' : ' bad'}`, icon: tsSvg('aircraft', a.excluded ? 'hollow' : ''), rot: a.track, lat: a.lat, lon: a.lon,
      key: `${a.site}:adsb`, sel: `source|${a.site}|adsb`, color: a.excluded ? COLOR.unknown : COLOR.alert,
      tip: [a.flight || t('tt_aircraft_title'), null, `${t(a.excluded ? 'tt_aircraft_excl_title' : 'tt_aircraft_title')} · ${where}`,
        `${t('tt_aircraft', { nic: a.nic ?? '–', nacp: a.nac_p ?? '–', t: hm(a.time) })}. ${t('kind_' + a.kind)}`, a.simulated ? t('simulated_tag') : ''] });
  }
  for (const z of S.zones || []) { // area holding the degraded aircraft: a rough hint of where the effect ends, not the jammer
    marks.unshift({ cls: `mk mk-zone st-${z.status}`, lat: z.lat, lon: z.lon, km: z.radius_km, key: `${z.site}:adsb`, color: COLOR[z.status],
      tip: [t('map_zone'), z.status, `~${Math.round(z.radius_km)} km · ${siteName(z.site)}`, '', z.simulated ? t('simulated_tag') : ''] });
  }
  const layer = $('#marks');
  const sig = JSON.stringify(marks.map((m) => [m.cls, m.lat, m.lon, m.key, m.sel, m.tip, m.color, m.dx, m.dy, m.km, m.label]));
  if (sig === map.sig && layer.childElementCount) { redrawMap(); renderMapFoot(); return; } // same marks: keep the elements (hover, focus)
  map.sig = sig;
  layer.textContent = '';
  for (const m of marks) {
    m.el = document.createElement(m.sel ? 'button' : 'span');
    if (m.sel) { m.el.type = 'button'; m.el.dataset.sel = m.sel; }
    m.el.className = m.cls; m.el.dataset.key = m.key; m.el.style.color = m.color || (m.cls.includes('mk-ship') ? '' : COLOR[m.tip[1]] || '');
    if (m.icon) m.el.innerHTML = m.icon; // static SVG from marks.js, no event data in it
    tsRotate(m.el, m.rot); // aircraft point where they fly
    m.el.setAttribute('aria-label', m.tip.filter(Boolean).join(', ').replace(/,\s*(ok|warning|alert|unknown),/, (x, s) => `, ${stL(s)},`));
    layer.append(m.el);
    if (m.label) { m.labelEl = document.createElement('span'); m.labelEl.className = 'mk-label'; m.labelEl.textContent = m.label; layer.append(m.labelEl); }
  }
  map.marks = marks;
  redrawMap();
  renderMapFoot();
}
function renderMapFoot() {
  const states = ['ok', 'warning', 'alert', 'unknown'].map((s) => `<span>${lc(s)}${esc(stL(s))}</span>`).join('');
  const icons = tsLegend([['site', 'lg_site'], ['aircraft', 'map_aircraft', 'bad'], ['aircraft', 'lg_aircraft_excl', 'excl'], ['vessel', 'map_vessel'],
    ['galileo', 'lg_galileo'], ['egnos', 'lg_egnos'], ['copernicus', 'lg_copernicus'], ['kineis', 'lg_kineis'], ['cams', 'lg_cams'], ['zone', 'map_zone'],
    ...(S.sites.some((x) => x.sources.some((r) => r.source === 'scada')) ? [['scada', 'lg_scada']] : []),
    ...(S.sites.some((x) => x.mobile) ? [['cargo', 'lg_cargo'], ['site-mobile', 'lg_container']] : [])], t, esc);
  const north = [...S.sites].sort((a, b) => b.lat - a.lat).map((s) => `<span>${esc(siteName(s.id))} <b class="c-${s.status}">${esc(stL(s.status))}</b></span>`).join('');
  setHTML($('#map-foot'), `<div class="legend"><span class="muted">${esc(t('map_sites'))}</span>${north}</div>
    <div class="legend lg-icons">${icons}</div>
    <div class="legend">${states}<span class="muted">${esc(t('lg_title'))}</span></div>
    <div>${esc(t('map_caption'))}${S.vessels.length ? ' ' + esc(t('map_caption_vessels')) + ' ' + GFW : ''}${S.aircraft.length ? ' ' + esc(t('map_caption_aircraft')) : ''}${(S.zones || []).length ? ' ' + esc(t('map_caption_zone')) : ''}</div>
    <div class="attr">${esc(t('map_basemap_esri'))}</div>`);
}

// tooltip: one element, fixed to the viewport (moved into the fullscreen element when there is one), flips away from edges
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
  if (map.drag) {
    map.cx -= e.clientX - map.drag.x; map.cy -= e.clientY - map.drag.y; map.drag = { x: e.clientX, y: e.clientY }; map.moved = true; redrawMap(); return;
  }
  const hit = tsHitMark(e, $('#marks')); // point marks win over the zone circle around them (marks.js)
  const m = hit && map.marks.find((k) => k.el === hit);
  m ? showTip(tipHtml(m.tip), e.clientX, e.clientY) : hideTip();
});
mapEl.addEventListener('pointerleave', hideTip);
mapEl.addEventListener('pointerdown', (e) => {
  if (e.target.closest('.map-zoom') || e.button !== 0) return;
  map.drag = { x: e.clientX, y: e.clientY }; map.moved = false; mapEl.classList.add('drag');
});
window.addEventListener('pointerup', () => { if (map.drag) { map.drag = null; mapEl.classList.remove('drag'); } });
mapEl.addEventListener('click', (e) => { if (map.moved) { e.stopPropagation(); map.moved = false; } }, true);
function zoom(d) {
  const z = Math.min(14, Math.max(3, map.z + d));
  if (z === map.z) return;
  const f = 2 ** (z - map.z); map.cx *= f; map.cy *= f; map.z = z; redrawMap();
}
tsMapWheel(mapEl, map, redrawMap, 3, 14); // trackpad pinch (ctrl+wheel, Safari gestures), mouse wheel, two-finger pan
$('#zoom-in').addEventListener('click', () => zoom(1));
$('#zoom-out').addEventListener('click', () => zoom(-1));
mapEl.addEventListener('keydown', (e) => {
  const step = { ArrowLeft: [-64, 0], ArrowRight: [64, 0], ArrowUp: [0, -64], ArrowDown: [0, 64] }[e.key];
  if (step) { map.cx += step[0]; map.cy += step[1]; redrawMap(); e.preventDefault(); }
  if (e.key === '+' || e.key === '=') zoom(1);
  if (e.key === '-') zoom(-1);
});
// full screen; where the browser refuses (an embedded view), the panel fills the window instead
function setMax(on) {
  $('#card-map').classList.toggle('max', on);
  const b = $('#map-full'); b.innerHTML = on ? ICON.exit : ICON.full; b.dataset.tip = on ? 'ui_exit_fullscreen' : 'ui_fullscreen';
  b.title = t(b.dataset.tip); b.setAttribute('aria-label', b.title);
  map.fitted = false; if (S) { fitMap(); redrawMap(); }
}
$('#map-full').addEventListener('click', () => {
  if (document.fullscreenElement) return document.exitFullscreen();
  if ($('#card-map').classList.contains('max')) return setMax(false);
  $('#card-map').requestFullscreen().catch(() => setMax(true));
});
document.addEventListener('fullscreenchange', () => {
  (document.fullscreenElement || document.body).append(tip);
  setMax(false); $('#card-map').classList.remove('max');
  if (document.fullscreenElement === $('#card-map')) { const b = $('#map-full'); b.innerHTML = ICON.exit; b.dataset.tip = 'ui_exit_fullscreen'; b.title = t(b.dataset.tip); b.setAttribute('aria-label', b.title); }
});
new ResizeObserver(redrawMap).observe(mapEl);

// ---------- timeline: one lane per source, state drawn as a band whose length is the time spent in it ----------
function laneSegments(evs, now, limitMin) {
  const streams = new Map(), pts = [];
  for (const e of evs) { streams.set(e.site || '', e.status); pts.push({ t: ms(e.time), st: worst([...streams.values()]) }); }
  const segs = [], lim = limitMin ? limitMin * 60e3 : 0;
  pts.forEach((p, i) => {
    const end = i + 1 < pts.length ? pts[i + 1].t : now;
    if (lim && end - p.t > lim) { segs.push({ a: p.t, b: p.t + lim, st: p.st }, { a: p.t + lim, b: end, st: 'unknown' }); } // silent source: unknown, never green
    else segs.push({ a: p.t, b: end, st: p.st });
  });
  const merged = [];
  for (const s of segs) {
    const last = merged[merged.length - 1];
    if (last && last.st === s.st && last.b === s.a) last.b = s.b; else if (s.b > s.a || !merged.length) merged.push({ ...s });
  }
  return merged;
}
function niceStep(spanMs, maxTicks) {
  const mins = [1, 2, 5, 10, 15, 30, 60, 120, 180, 360, 720, 1440, 2880, 10080];
  return (mins.find((m) => spanMs / (m * 60e3) <= maxTicks) || 10080) * 60e3;
}
function renderTimeline() {
  const el = $('#timeline');
  const evs = [...S.events].reverse(); // oldest first
  const now = ms(S.now);
  if (!evs.length) { el.innerHTML = `<p class="empty"><b>${esc(t('notice_noevents_label'))}.</b> ${t('notice_noevents')}</p>`; setHTML($('#tl-legend'), ''); return; }
  const start = ui.win ? now - ui.win * 3600e3 : ms(evs[0].time);
  const inWin = evs.filter((e) => ms(e.time) >= start);
  const t0 = inWin.length ? ms(inWin[0].time) : start;
  const pad = Math.max((now - t0) / 30, 60e3);
  const d0 = t0 - pad, d1 = now + pad;
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 15;
  const W = Math.max(el.clientWidth - 32, 300), LW = Math.round(rem * 8.2), H = Math.round(rem * 2.4), top = 6;
  const x = (v) => LW + ((Math.min(Math.max(v, d0), d1) - d0) / (d1 - d0)) * (W - LW - 8);
  const lanes = SOURCES.filter((s) => evs.some((e) => e.source === s));
  const sevFill = { ok: COLOR.ok, warning: 'url(#p-warn)', alert: 'url(#p-alert)' };
  let body = '';
  lanes.forEach((src, i) => {
    const y = top + i * H, own = evs.filter((e) => e.source === src);
    const segs = laneSegments(own, now, S.stale_min[src]).filter((s) => s.b > d0 && s.a < d1);
    const lastT = ms(own[own.length - 1].time);
    const quiet = lastT < start ? `<text class="lane-sub" x="${LW}" y="${y + rem * 1.95}">${esc(t('tl_quiet', { age: age((now - lastT) / 1000) }))}</text>` : '';
    const sim = own.some((e) => e.simulated && ms(e.time) >= d0);
    body += `<g class="lane" data-src="${src}"><rect class="lane-bg" x="0" y="${y - 2}" width="${W}" height="${H - 2}" rx="4"/>
      <text class="lane-label" x="6" y="${y + rem * 0.9}">${esc(t('lane_' + src))}</text>
      ${sim ? `<text class="lane-sub" x="6" y="${y + rem * 1.85}">${esc(t('tl_simulated'))}</text>` : ''}
      ${segs.map((s) => (s.st === 'unknown'
        ? `<rect class="band" data-src="${src}" x="${x(s.a)}" y="${y + 5.5}" width="${Math.max(x(s.b) - x(s.a), 1)}" height="7" fill="none" stroke="${COLOR.unknown}" stroke-dasharray="3 3"/>`
        : `<rect class="band" data-src="${src}" x="${x(s.a)}" y="${y + 5}" width="${Math.max(x(s.b) - x(s.a), 1.5)}" height="8" fill="${sevFill[s.st]}"/>`)).join('')}
      ${own.filter((e) => ms(e.time) >= d0).map((e) => {
        const ex = x(ms(e.time)).toFixed(1);
        return e.simulated ? `<path d="M${ex} ${y + 16}l2.5 4h-5z" fill="${COLOR[e.status]}" opacity=".8"/>` : `<line x1="${ex}" x2="${ex}" y1="${y + 16}" y2="${y + 21}" stroke="${COLOR[e.status]}"/>`;
      }).join('')}
      ${quiet}</g>`;
  });
  const step = niceStep(d1 - d0, Math.max(2, Math.min(8, Math.floor((W - LW) / (rem * 5))))), ticksY = top + lanes.length * H + rem;
  let axis = '';
  for (const v of tsTicks(d0, d1, step)) { // round Romania-time ticks; a span over a day also shows the date
    const f = full(v), lbl = d1 - d0 > 864e5 ? `${f.slice(5, 10)} ${f.slice(11, 16)}` : f.slice(11, 16);
    axis += `<line class="grid" x1="${x(v)}" x2="${x(v)}" y1="0" y2="${ticksY - 12}"/><text class="axis" x="${x(v)}" y="${ticksY}" text-anchor="middle">${lbl}</text>`;
  }
  el.innerHTML = `<svg height="${ticksY + 6}" role="img" aria-label="${esc(t('sec_timeline'))}">
    <defs><pattern id="p-alert" width="6" height="8" patternUnits="userSpaceOnUse"><rect width="3" height="8" fill="${COLOR.alert}"/></pattern>
    <pattern id="p-warn" width="18" height="8" patternUnits="userSpaceOnUse"><rect width="12" height="8" fill="${COLOR.warning}"/></pattern></defs>
    ${axis}${body}<line class="now" x1="${x(now)}" x2="${x(now)}" y1="0" y2="${ticksY - 12}"/></svg>`;
  el.dataset.d0 = d0; el.dataset.d1 = d1; el.dataset.lw = LW; el.dataset.w = W;
  const hidden = evs.length - evs.filter((e) => ms(e.time) >= d0).length;
  $('#tl-legend').className = 'legend tl-legend';
  setHTML($('#tl-legend'), ['ok', 'warning', 'alert', 'unknown'].map((s) => `<span>${lc(s)}${esc(stL(s))} <span class="num">${CHAR[s]}</span></span>`).join('')
    + `<span><svg width="10" height="10"><line x1="5" x2="5" y1="2" y2="9" stroke="${COLOR.muted}"/></svg>${esc(t('tl_real'))}</span>`
    + `<span><svg width="10" height="10"><path d="M5 2l3.5 6h-7z" fill="${COLOR.muted}"/></svg>${esc(t('tl_simulated'))}</span>`
    + `<span style="color:var(--focus)">┆ ${esc(t('tl_now'))}</span>` + (hidden ? `<span>${esc(t('tl_hidden', { n: hidden }))}</span>` : ''));
}
function nearestEvent(src, clientX) {
  const el = $('#timeline'), r = el.querySelector('svg').getBoundingClientRect();
  const d0 = +el.dataset.d0, d1 = +el.dataset.d1, LW = +el.dataset.lw, W = +el.dataset.w;
  const v = d0 + ((clientX - r.left - LW) / (W - LW - 8)) * (d1 - d0);
  let best = null;
  for (const e of S.events) if (e.source === src && (!best || Math.abs(ms(e.time) - v) < Math.abs(ms(best.time) - v))) best = e;
  return best;
}
$('#timeline').addEventListener('pointermove', (e) => {
  const b = e.target.closest('.band');
  if (!b) return hideTip();
  const ev = nearestEvent(b.dataset.src, e.clientX);
  if (ev) showTip(tipHtml([label(ev.source), ev.status, `${siteName(ev.site)} · ${fullTz(ev.time)}`, ev.reason, ev.simulated ? t('simulated_tag') : '']), e.clientX, e.clientY);
});
$('#timeline').addEventListener('pointerleave', hideTip);
$('#timeline').addEventListener('click', (e) => {
  const b = e.target.closest('.band');
  const ev = b && nearestEvent(b.dataset.src, e.clientX);
  if (ev) openSel({ kind: 'event', file: ev.file, line: ev.line });
});
new ResizeObserver(() => S && renderTimeline()).observe($('#timeline'));

// ---------- active alerts and response plans (one plan per key: no duplicates) ----------
function renderActive() {
  const a = S.active, n = (st) => a.filter((r) => r.status === st).length;
  $('#active-hint').textContent = t('sec_active_hint', { a: n('alert'), w: n('warning'), u: n('unknown') });
  if (!a.length && !S.plan_groups.length) {
    setHTML($('#active'), `<p class="empty"><b>${esc(t('notice_clear_label'))}.</b> ${esc(t('notice_clear'))}</p>`);
    return;
  }
  const rows = a.map((r) => `<tr class="pick" tabindex="0" data-sel="source|${r.site}|${r.source}" data-key="${r.site}:${r.source}">
    <td>${stateCell(r.status)}</td><td>${esc(siteName(r.site))}</td><td><span class="src-name">${esc(label(r.source))}</span>${r.simulated ? simTag() : ''}</td>
    <td class="num">${sinceStr(r.since)}</td><td class="num">${age(r.age_s)}</td><td class="r"><div class="reason">${esc(r.reason)}</div></td></tr>`).join('');
  const groups = S.plan_groups.map((g) => {
    const srcs = [...new Set(g.items.map((i) => i.source))].map(label);
    const sites = [...new Set(g.items.map((i) => i.site))].map(siteName);
    const corrTitles = S.correlations.filter((c) => c.plan_key === g.key).map((c) => c.title);
    const title = g.items.length ? [`${stL(g.status).toUpperCase()} · ${srcs.join(', ')} · ${sites.join(', ')}`, ...corrTitles].join(' · ')
      : corrTitles.join(' · ');
    return `<details class="plan" data-plan="${esc(g.key)}" ${ui.openPlans.has(g.key) ? 'open' : ''}>
      <summary>${lc(g.status)}<span>${esc(title)}</span>${g.incident ? `<span class="tag">${esc(t('corr_label'))}</span>` : ''}</summary>${planHtml(g.key)}</details>`;
  }).join('');
  setHTML($('#active'), (a.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>${esc(t('th_status'))}</th><th>${esc(t('th_site'))}</th><th>${esc(t('th_source'))}</th>
    <th>${esc(t('th_since'))}</th><th>${esc(t('th_last_event'))}</th><th>${esc(t('th_reason'))}</th></tr></thead><tbody>${rows}</tbody></table></div>` : '')
    + `<p class="plans-title">${esc(t('det_steps'))} <code>${esc(S.plan_file)}</code></p><div class="plans">${groups}</div>`);
}
$('#drawer').addEventListener('toggle', (e) => { if (e.target.classList?.contains('dr-json')) ui.jsonOpen = e.target.open; }, true);
$('#active').addEventListener('toggle', (e) => {
  const k = e.target.dataset?.plan;
  if (k) e.target.open ? ui.openPlans.add(k) : ui.openPlans.delete(k);
}, true);

// ---------- records ----------
function renderRecords() {
  const alerts = S.events.filter((e) => e.status === 'alert' || e.status === 'warning');
  const counts = { alerts: alerts.length, all: S.n_events, ignored: S.rejected.length };
  for (const b of $$('#rec-filter button')) { b.textContent = `${t('ui_filter_' + b.dataset.rec)} (${counts[b.dataset.rec]})`; b.setAttribute('aria-pressed', b.dataset.rec === ui.rec); }
  $('#records-hint').textContent = ui.rec === 'ignored' ? '' : t('rec_select');
  if (ui.rec === 'ignored') {
    setHTML($('#records'), S.rejected.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>${esc(t('th_file'))}</th><th>${esc(t('th_reason'))}</th><th>JSON</th></tr></thead><tbody>
      ${S.rejected.map((r) => `<tr><td class="num t">${esc(r.file)}:${esc(r.line)}</td><td>${esc(r.reason)}</td><td class="num r">${esc(r.text || '')}</td></tr>`).join('')}</tbody></table></div>`
      : `<p class="empty">${esc(t('rec_ignored_none'))}</p>`);
    return;
  }
  const list = ui.rec === 'alerts' ? alerts : S.events;
  if (!list.length) { setHTML($('#records'), `<p class="empty">${esc(t(ui.rec === 'alerts' ? 'rec_alerts_none' : 'notice_noevents_label'))}</p>`); return; }
  const shown = ui.recAll ? list : list.slice(0, ROWS);
  setHTML($('#records'), `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>${esc(t('th_time'))}</th><th>${esc(t('th_site'))}</th><th>${esc(t('th_source'))}</th>
    <th>${esc(t('th_status'))}</th><th>${esc(t('th_reason'))}</th><th>${esc(t('th_file'))}</th></tr></thead><tbody>
    ${shown.map((e) => `<tr class="pick" tabindex="0" data-sel="event|${esc(e.file)}|${e.line}">
      <td class="num t">${full(e.time)}</td><td>${esc(siteName(e.site))}</td><td>${esc(label(e.source))}${e.simulated ? simTag() : ''}${laterTag(e)}</td>
      <td>${stateCell(e.status)}</td><td class="r"><div class="reason">${esc(e.reason)}</div></td><td class="num t muted">${esc(e.file)}:${e.line}</td></tr>`).join('')}
    </tbody></table></div>`
    + (shown.length < list.length ? `<div class="more"><button type="button" class="btn" id="rec-more">${esc(t('ui_show_all', { n: list.length }))}</button></div>` : '')
    + (S.events_truncated && ui.rec === 'all' ? `<p class="empty">${esc(t('ui_truncated', { n: S.events.length, m: S.events_truncated }))}</p>` : ''));
}

// ---------- details drawer ----------
// the open panel is also in the URL (#sel=source|dobrogea-wind|cams), so a link opens it directly
const selKey = (sel) => (sel.kind === 'source' ? `source|${sel.site}|${sel.source}` : sel.kind === 'event' ? `event|${sel.file}|${sel.line}` : `corr|${sel.site}|${sel.type}`);
function parseSel(k) {
  const [kind, a, b] = k.split('|');
  return kind === 'source' ? { kind, site: a, source: b } : kind === 'event' ? { kind, file: a, line: Number(b) } : kind === 'corr' ? { kind, site: a, type: b } : null;
}
function openSel(sel, from) {
  for (const [k, v] of evCache) if (v.error) evCache.delete(k); // a failed details load is retried on reopen
  ui.sel = sel; ui.selFrom = from || document.activeElement;
  history.replaceState(null, '', `${location.search}#sel=${encodeURIComponent(selKey(sel))}`);
  renderDrawer(); $('#drawer-close')?.focus(); markSel();
}
function closeDrawer() { ui.sel = null; history.replaceState(null, '', location.search); renderDrawer(); markSel(); ui.selFrom?.focus?.(); }
function markSel() {
  for (const r of $$('tr.sel')) r.classList.remove('sel');
  if (!ui.sel) return;
  const k = selKey(ui.sel);
  for (const r of $$('tr[data-sel]')) if (r.dataset.sel === k) r.classList.add('sel');
}
function renderDrawer() {
  const d = $('#drawer');
  if (!ui.sel || !S) { d.hidden = true; setHTML(d, ''); return; }
  const sel = ui.sel;
  let head, src, status, site, sim, reason, fields = [], ev = null, planKey = null, extra = '', loadNote = '';
  if (sel.kind === 'corr') {
    const c = S.correlations.find((x) => x.site === sel.site && x.type === sel.type);
    if (!c) return drawerGone();
    head = c.title;
    const notes = [t('corr_window', { n: c.window_min, now: hm(S.now) }),
      ...c.sources.filter((x) => x.delayed).map((x) => t('corr_delayed', { label: label(x.source), t: fullTz(x.pass_time || x.time) }))];
    putDrawer(drawerHead(head, `${lc(c.confidence === 'high' ? 'alert' : 'warning')}<span>${esc(t('corr_conf_' + c.confidence))}</span><span>${esc(siteName(c.site))}</span>${c.simulated ? simTag() : ''}${altTags(c)}`)
      + plainHtml(S.plain?.correlations?.[c.type], c.natural)
      + `<div class="dr-sec"><p class="dr-reason">${esc(t('corr_explain_' + c.type))}</p><p class="muted" style="margin-top:8px;font-size:.87rem">${notes.map(esc).join('<br>')}</p>${c.natural ? `<p class="plain-nat">${esc(t('corr_natural'))}</p>` : ''}${(c.alt_cause || []).map((x) => `<p class="plain-nat">${esc(t('corr_alt_note_' + x))}</p>`).join('')}</div>`
      + `<div class="dr-sec"><h3>${esc(t('th_source_reason'))}</h3><table class="src-rows"><tbody>${c.sources.map((x) => `<tr class="pick" tabindex="0" data-sel="source|${c.site}|${x.source}">
          <td class="st" style="padding-left:0">${stateCell(x.status)}</td><td><span class="src-name">${esc(label(x.source))}</span>${x.simulated ? simTag() : ''}${x.natural ? natTag() : ''}<div class="reason">${esc(x.reason)}</div></td>
          <td class="age num" style="padding-right:0">${x.delayed ? esc(x.pass_time ? dayOf(x.pass_time) : '') : esc(t('since', { t: hm(x.since) }))}</td></tr>`).join('')}</tbody></table></div>`
      + `<div class="dr-sec"><h3>${esc(t('det_steps'))}</h3>${planHtml(c.plan_key)}</div>`);
    return;
  }
  if (sel.kind === 'source') {
    const s = S.sites.find((x) => x.id === sel.site), r = s?.sources.find((x) => x.source === sel.source);
    if (!r) return drawerGone();
    ({ source: src, status } = r); site = sel.site; sim = r.simulated; reason = r.reason; ev = r.event; planKey = r.plan_key;
    if (src === 'adsb') extra = charHtml(r.characterization, r.stale);
    fields = [[t('det_since'), full(r.since)], [t('det_age'), age(r.age_s)], [t('det_scope'), scopeText(r)]];
  } else {
    ev = S.events.find((x) => x.file === sel.file && x.line === sel.line);
    if (!ev) return drawerGone();
    if (ev.details == null) { // the list has no details: the full event comes from /api/event (cached)
      const got = eventDetails(ev);
      if (got.ev) ev = got.ev; else loadNote = got.error ? t('det_load_failed', { e: got.error }) : t('det_loading');
    }
    ({ source: src, status, site, simulated: sim, reason, plan_key: planKey } = ev);
  }
  fields = [[t('det_source'), label(src)], [t('det_site'), siteName(site)], [t('det_status'), stCap(status)], [t('det_time'), ev ? full(ev.time) : '–'], ...fields,
    [t('det_data'), sim ? t('det_simulated') : t('det_real')], [t('det_file'), ev ? `${ev.file}:${ev.line}` : '–']];
  const det = ev?.details || {};
  const keys = (S.evidence_keys[src] || []).filter((k) => k in det);
  const val = (v) => (typeof v === 'object' ? JSON.stringify(v) : String(v)).slice(0, 400);
  const natural = src === 'adsb' && ['warning', 'alert'].includes(status) && (det.possible_natural_cause === true || det.storm === true);
  putDrawer(drawerHead(label(src), `${stateCell(status)}<span>${esc(siteName(site))}</span>${sim ? simTag() : ''}${usbTag(ev)}${ev?.later ? laterTag(ev) : ''}${natural ? natTag() : ''}`)
    + plainHtml(S.plain?.sources?.[src === 'galileo' && det.check === 'time' ? 'galileo_time' : src]?.[status], natural)
    + `<div class="dr-sec"><h3>${esc(t('det_reason'))}</h3><p class="dr-reason">${esc(reason || '–')}</p>${natural && !S.plain?.natural_cause ? `<p class="plain-nat">${esc(t('natural_note', { kp: det.kp ?? '–' }))}</p>` : ''}</div>`
    + extra
    + `<div class="dr-sec"><dl class="dl">${fields.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl></div>`
    + (loadNote ? `<div class="dr-sec muted">${esc(loadNote)}</div>` : ev ? (keys.length ? `<div class="dr-sec"><h3>${esc(t('det_key'))}</h3><table class="ev"><tbody>${keys.map((k) => `<tr><td>${esc(k)}</td><td>${esc(val(det[k]))}</td></tr>`).join('')}</tbody></table></div>` : '')
      + `<div class="dr-sec"><details class="dr-json"${ui.jsonOpen ? ' open' : ''}><summary>${esc(t('det_json'))}</summary><pre class="json">${esc(JSON.stringify(det, null, 2))}</pre></details></div>`
      : `<div class="dr-sec muted">${esc(t('det_noevent'))}</div>`)
    + (S.limits[src] ? `<div class="dr-sec"><h3>${esc(t('sh_unknown'))}</h3><p class="limits">${esc(S.limits[src])}</p></div>` : '')
    + `<div class="dr-sec"><h3>${esc(t('det_steps'))}</h3>${status === 'ok' || !planKey ? `<p class="muted">${esc(t('det_steps_ok'))}</p>` : planHtml(planKey)}</div>`);
}
// Replace the drawer only when its HTML changed, and keep its scroll and keyboard focus (the page refreshes every 5 s
// behind an open drawer; a plain innerHTML closed the open <details> and dropped focus to <body>).
function putDrawer(html) {
  const d = $('#drawer'), top = d.scrollTop, fid = d.contains(document.activeElement) ? document.activeElement.id : null;
  setHTML(d, html);
  d.hidden = false;
  d.scrollTop = top;
  if (fid && !d.contains(document.activeElement)) document.getElementById(fid)?.focus({ preventScroll: true });
}
function drawerHead(title, sub) {
  return `<div class="dr-head"><div class="grow"><h2 id="drawer-title">${esc(title)}</h2><div class="dr-sub">${sub}</div></div>
    <button type="button" class="icon-btn" id="drawer-close" aria-label="${esc(t('det_close'))}" title="${esc(t('det_close'))}">${ICON.close}</button></div>`;
}
function drawerGone() {
  putDrawer(drawerHead(t('det_title'), '') + `<div class="dr-sec muted">${esc(t('det_gone'))}</div>`);
}

// ---------- interaction ----------
document.addEventListener('click', (e) => {
  if (e.target.closest('#drawer-close')) return closeDrawer();
  const corr = e.target.closest('[data-corr]');
  if (corr) return openSel(parseSel('corr|' + corr.dataset.corr), corr);
  const row = e.target.closest('[data-sel]');
  if (row && !e.target.closest('a')) {
    return openSel(parseSel(row.dataset.sel), row);
  }
  const col = e.target.closest('.collapse');
  if (col) {
    const card = col.closest('.card'), id = card.dataset.panel;
    card.classList.toggle('closed');
    const closed = card.classList.contains('closed');
    col.setAttribute('aria-expanded', !closed);
    closed ? ui.closed.add(id) : ui.closed.delete(id);
    store.set('ts.closed', JSON.stringify([...ui.closed]));
    if (!closed && id === 'map') redrawMap();
    if (!closed && id === 'timeline' && S) renderTimeline();
    return;
  }
  if (e.target.closest('#rec-more')) { ui.recAll = true; return renderRecords(); }
  const b = e.target.closest('button[data-mode],button[data-lang],button[data-win],button[data-rec]');
  if (!b) return;
  if (b.dataset.mode && b.dataset.mode !== ui.mode) { ui.mode = b.dataset.mode; ui.sel = null; history.replaceState(null, '', location.search); map.fitted = false; renderDrawer(); load(); }
  if (b.dataset.lang && b.dataset.lang !== ui.lang) { ui.lang = b.dataset.lang; load(); }
  if (b.dataset.win && WINS.includes(Number(b.dataset.win))) { ui.win = Number(b.dataset.win); store.set('ts.win', ui.win); renderTop(); renderTimeline(); }
  if (b.dataset.rec) { ui.rec = b.dataset.rec; ui.recAll = false; renderRecords(); markSel(); }
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && $('#card-map').classList.contains('max')) return setMax(false);
  if (e.key === 'Escape' && ui.sel) return closeDrawer();
  const row = e.target.closest?.('tr[data-sel]');
  if (row && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); row.click(); }
});
// hover linking: a source row, its map mark and its timeline lane are one object
let litKey = null;
function relight() {
  for (const el of $$('.lit')) el.classList.remove('lit');
  if (!litKey) return;
  for (const el of $$(`[data-key="${CSS.escape(litKey)}"]`)) el.classList.add('lit');
  const src = litKey.split(':')[1];
  for (const el of $$(`#timeline .lane[data-src="${CSS.escape(src)}"]`)) el.classList.add('lit');
}
document.addEventListener('pointerover', (e) => {
  const k = e.target.closest?.('[data-key]')?.dataset.key || null;
  if (k !== litKey) { litKey = k; relight(); }
});

// ---------- start ----------
$('#map-full').innerHTML = ICON.full;
$('#zoom-in').innerHTML = ICON.plus;
$('#zoom-out').innerHTML = ICON.minus;
for (const b of $$('.collapse')) b.innerHTML = ICON.chev;
for (const card of $$('.card[data-panel]')) if (ui.closed.has(card.dataset.panel)) { card.classList.add('closed'); $('.collapse', card).setAttribute('aria-expanded', 'false'); }
if (location.hash.startsWith('#sel=')) ui.sel = parseSel(decodeURIComponent(location.hash.slice(5)));
tick();
