/* TrueSignal /story: one use case in four steps (normal, attack, detection, response) for the pitch.
   Renders /api/story (dashboard/story.py); the verdict at each step is computed in Python with the dashboard code.
   Charts are plain SVG, no library. Event text is escaped before it reaches the DOM. */
'use strict';

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const tok = (n) => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim(); // colours come from the palette in style.css
const C = { scada: tok('muted'), box: tok('text'), bone: tok('text'), ok: tok('ok'), warning: tok('warn'), alert: tok('alert'), unknown: tok('unk'), faint: tok('faint'), focus: tok('focus'), panel: tok('panel'), map: tok('map'), vessel: tok('vessel'), raised: tok('raised'), rule: tok('rule') };
const DOWN = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.5v8M4.5 7.5L8 11l3.5-3.5M3 13.5h10"/></svg>';

const params = new URLSearchParams(location.search);
const ui = { case: params.get('case') === 'cargo' ? 'cargo' : 'wind', lang: params.get('lang') === 'ro' ? 'ro' : 'en', step: 0 };
let D = null;
const t = (k, v) => { let s = D?.t?.[k] ?? k; if (v) for (const [a, b] of Object.entries(v)) s = s.replaceAll(`{${a}}`, b); return s; };
const ms = (iso) => Date.parse(iso);
const hm = (iso) => tsLocal(iso).slice(11, 16) || '–'; // Romania time (time.js); story data stays UTC

// On stage a failed request must never leave an empty page: keep the last good story, say what failed, retry.
const FAIL = { en: 'Could not load the story', ro: 'Povestea nu s-a putut încărca' };
const RETRY = { en: 'retrying in a few seconds', ro: 'reîncerc în câteva secunde' };
let retry = null;
async function load() {
  clearTimeout(retry);
  try {
    const r = await fetch(`/api/story?case=${ui.case}&lang=${ui.lang}`, { cache: 'no-store' });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const data = await r.json();
    if (!data || typeof data !== 'object' || !data.t) throw new Error('bad response');
    D = data;
  } catch (e) {
    showError(e);
    retry = setTimeout(load, 4000);
    return;
  }
  $('#st-error')?.remove();
  const n = parseInt(location.hash.slice(1), 10);
  ui.step = Number.isFinite(n) ? Math.min(Math.max(n - 1, 0), (D.steps?.length || 1) - 1) : Math.min(ui.step, (D.steps?.length || 1) - 1);
  render();
  autoplay();
}
// hands-free demo video (scripts/demo-video.sh): ?autoplay=8 advances one step every 8 s and stops on the last;
// &next=/path (same site only) opens that page after the last step. Without ?autoplay nothing changes.
const AUTO = Math.max(Number(params.get('autoplay')) || 0, 0) * 1000;
const NEXT = /^\/(?![\/\\])/.test(params.get('next') || '') ? params.get('next') : '';
let autoT = null;
function autoplay() {
  if (!AUTO || autoT || !D?.ready) return;
  autoT = setInterval(() => {
    if (ui.step < D.steps.length - 1) return go(ui.step + 1);
    clearInterval(autoT);
    if (NEXT) location.href = NEXT;
  }, AUTO);
}
function showError(e) {
  let el = $('#st-error');
  if (!el) {
    el = Object.assign(document.createElement('div'), { id: 'st-error', className: 'st-error' });
    el.setAttribute('role', 'status');
    document.body.append(el);
  }
  el.textContent = `${FAIL[ui.lang]} (${e?.message || e}); ${RETRY[ui.lang]}.`;
  if (!D) $('#st-headline').textContent = el.textContent;
}

function go(i) {
  if (!D?.ready) return;
  ui.step = Math.min(Math.max(i, 0), D.steps.length - 1);
  history.replaceState(null, '', `?case=${ui.case}&lang=${ui.lang}#${ui.step + 1}`);
  render();
}

function render() {
  document.documentElement.lang = ui.lang;
  for (const b of document.querySelectorAll('#case button')) { b.setAttribute('aria-pressed', b.dataset.case === ui.case); b.textContent = t('case_' + b.dataset.case); }
  for (const b of document.querySelectorAll('#lang button')) b.setAttribute('aria-pressed', b.dataset.lang === ui.lang);
  $('#brand-sub').textContent = t('brand_sub');
  $('#nav-sites').textContent = t('nav_sites'); $('#nav-watch').textContent = t('nav_watch'); $('#nav-story').textContent = t('nav_story');
  $('#nav-sites').href = `/?mode=${ui.case}&lang=${ui.lang}`;
  $('#nav-watch').href = `/watch?mode=${ui.case}&lang=${ui.lang}&kind=site&site=${D.site || ''}`;
  $('#sim-badge').textContent = t('simulated');
  $('#prev').textContent = '← ' + t('prev'); $('#next').textContent = t('next') + ' →';
  if (!D.ready) {
    $('#st-title').textContent = t('title_' + ui.case); $('#st-headline').textContent = t('no_data');
    for (const id of ['#st-beats', '#st-fig', '#pieces', '#st-verdict', '#stepper', '#st-exports']) $(id).innerHTML = '';
    return;
  }
  const st = D.steps[ui.step];
  document.title = `${D.title} · ${t('step_' + st.id)} · TrueSignal`;
  $('#st-title').textContent = D.title;
  $('#st-sub').textContent = D.subtitle;
  $('#stepper').innerHTML = D.steps.map((s, i) => `<li><button type="button" data-step="${i}" ${i === ui.step ? 'aria-current="step"' : ''} class="${i < ui.step ? 'done' : ''}"><span class="n">${i + 1}</span>${esc(t('step_' + s.id))}</button></li>`).join('');
  $('#st-kicker').innerHTML = `${esc(t('step_of', { n: ui.step + 1, m: D.steps.length }))} · <b>${esc(t('step_' + st.id))}</b> · <span class="num">${esc(tsLocal(st.at).slice(0, 16))} ${esc(t('tz'))}</span>`;
  $('#st-headline').textContent = st.headline;
  $('#st-beats').innerHTML = st.beats.map((b) => `<li>${esc(b).replace(/^(\d\d:\d\d)/, '<b>$1</b>')}</li>`).join('');
  const w = $('#st-without');
  w.hidden = !st.without;
  w.innerHTML = st.without ? `<span class="k">${esc(t('without'))}</span>${esc(st.without)}` : '';
  $('#st-note').hidden = !st.note; $('#st-note').textContent = st.note || '';
  $('#st-exports').innerHTML = exportsHtml(st);
  $('#pieces').innerHTML = D.pieces.map((p) => `<div class="piece${st.pieces.includes(p) ? ' on' : ''}"><b>${esc(t('piece_' + p))}</b><span>${esc(t('piece_' + p + '_sub'))}</span></div>`).join('');
  $('#st-verdict').className = 'st-verdict ' + (st.hide_verdict ? 'screen' : st.status);
  $('#st-verdict').innerHTML = st.hide_verdict
    ? `<span class="k">${esc(t('without'))}</span><span class="w">${esc(t('no_alarm'))}</span>`
    : `<span class="k">${esc(t('verdict'))} · ${esc(D.site_name)}</span><span class="w"><span class="lc ${st.status}"></span><span class="c-${st.status}">${esc(t('st_' + st.status))}</span></span>`
      + `<span class="c">${Object.values(st.sources).map((x) => `${esc(x.label)}: <span class="c-${x.status}">${esc(t('st_' + x.status).toLowerCase())}</span>`).join(' · ')}</span>`
      + st.correlations.map((c) => `<span class="c"><b>${esc(c.title)}</b></span>`).join('');
  $('#st-count').textContent = `${ui.step + 1} / ${D.steps.length}`;
  $('#prev').disabled = ui.step === 0; $('#next').disabled = ui.step === D.steps.length - 1;
  $('#st-small').innerHTML = `<span>${esc(t('simulated_long'))}</span><a href="/?mode=${ui.case}&lang=${ui.lang}">${esc(t('open_full'))}</a><span class="num">${esc(D.events_dir)}</span>`;
  drawFig(st);
  requestAnimationFrame(() => drawFig(st)); // second pass once the grid has its final size
}

function exportsHtml(st) {
  if (st.export === 'nis2') {
    const q = new URLSearchParams({ mode: 'wind', lang: ui.lang, site: D.site, stage: 'early_warning', fmt: 'md' });
    return `<a class="btn" href="/api/report?${q}" download>${DOWN}${esc(t('nis2'))}</a>`;
  }
  if (st.export === 'custody') {
    const u = (fmt) => `/api/custody?${new URLSearchParams({ mode: 'cargo', lang: ui.lang, site: D.site, fmt })}`;
    return `<a class="btn" href="${u('md')}" download>${DOWN}${esc(t('custody_md'))}</a><a class="btn" href="${u('json')}" download>${DOWN}${esc(t('custody_json'))}</a>`;
  }
  return '';
}

// ---------- charts ----------
function size(el) { const r = el.getBoundingClientRect(); return { w: Math.max(r.width, 320), h: Math.max(r.height, 150) }; }

/* One time chart: x = story time, y = one measure (never two scales). opts: {y0, y1, ticks, unit, now, layers(fx, fy)} */
function timeChart(svg, o) {
  const { w, h } = size(svg);
  const m = { l: 46, r: 70, t: 10, b: 24 };
  const X0 = ms(D.meta.t0), X1 = ms(o.x1 || lastTime());
  const fx = (iso) => m.l + ((ms(iso) - X0) / (X1 - X0)) * (w - m.l - m.r);
  const fy = (v) => m.t + (1 - (v - o.y0) / (o.y1 - o.y0)) * (h - m.t - m.b);
  let g = '';
  for (const v of o.ticks) g += `<line class="grid" x1="${m.l}" x2="${w - m.r}" y1="${fy(v)}" y2="${fy(v)}"/><text x="${m.l - 6}" y="${fy(v) + 4}" text-anchor="end">${v}</text>`;
  const step = (X1 - X0) / 3.6e6 > 6 ? 2 * 3.6e6 : (X1 - X0) / 3.6e6 > 2 ? 3.6e6 : 15 * 6e4;
  for (const x of tsTicks(X0, X1, step)) { // round Romania-time ticks
    const iso = new Date(x).toISOString();
    g += `<line class="ax" x1="${fx(iso)}" x2="${fx(iso)}" y1="${h - m.b}" y2="${h - m.b + 4}"/><text x="${fx(iso)}" y="${h - 6}" text-anchor="middle">${hm(iso)}</text>`;
  }
  g += `<line class="ax" x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}"/>`;
  g += o.layers(fx, fy, { w, h, m });
  // the future of the story is dimmed, the step time is the "now" line
  const nx = fx(o.now);
  g += `<rect class="future" x="${nx}" y="${m.t}" width="${Math.max(w - m.r - nx, 0)}" height="${h - m.t - m.b}"/><line class="now" x1="${nx}" x2="${nx}" y1="${m.t}" y2="${h - m.b}"/>`;
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
  svg.innerHTML = g;
}
const lastTime = () => (D.case === 'wind' ? D.series.time.at(-1)?.t : D.series.signed.at(-1)?.t) || D.steps.at(-1).at;
const path = (pts, fx, fy, key) => pts.map((p, i) => `${i ? 'L' : 'M'}${fx(p.t).toFixed(1)},${fy(p[key]).toFixed(1)}`).join('');
// a shaded interval; rects first, labels after all rects (so a later band never covers an earlier label)
const band = (a, b, label, fx, d, low = false) => ({ r: `<rect class="band" x="${fx(a)}" y="${d.m.t}" width="${Math.max(fx(b) - fx(a), 2)}" height="${d.h - d.m.t - d.m.b}"/>`,
  l: `<text class="band-t" x="${fx(a) + 4}" y="${low ? d.h - d.m.b - 6 : d.m.t + 13}">${esc(label)}</text>` });
const bands = (list) => list.map((x) => x.r).join('') + list.map((x) => x.l).join('');

function drawFig(st) {
  const fig = $('#st-fig');
  if (D.case === 'wind') return drawWind(fig, st);
  return drawCargo(fig, st);
}

function drawWind(fig, st) {
  const show = new Set(st.show), now = st.at, M = D.meta, S = D.series;
  fig.className = 'st-fig';
  fig.innerHTML = `<div class="panel"><h3>${esc(t('ch_power'))}<span class="lg"><span class="sw" style="color:${C.scada}"></span>${esc(t('ch_scada'))}</span>${show.has('box') ? `<span class="lg"><span class="sw dot" style="color:${C.box}"></span>${esc(t('ch_box'))}</span>` : ''}</h3><svg class="chart" id="c-power" role="img" aria-label="${esc(t('ch_power'))}"></svg></div>
    <div class="panel"><h3>${esc(t('ch_time'))}</h3>${show.has('time') ? '<svg class="chart" id="c-time" role="img"></svg>' : `<div class="empty">${esc(t('ch_time_none'))}</div>`}</div>`;
  timeChart($('#c-power'), { y0: 0, y1: 16, ticks: [0, 4, 8, 12, 16], now, layers: (fx, fy, d) => {
    let g = '';
    const sc = S.scada.filter((p) => p.t <= now);
    if (ms(now) > ms(M.scada_silent_at) && !show.has('frozen')) g += bands([band(M.scada_silent_at, now, t('ch_silent'), fx, d)]);
    g += `<path d="${path(sc, fx, fy, 'mw')}" fill="none" stroke="${C.scada}" stroke-width="2"/>`;
    const last = sc.at(-1);
    if (last && show.has('frozen')) {
      g += `<path d="M${fx(last.t)},${fy(last.mw)}H${fx(now)}" stroke="${C.scada}" stroke-width="2" stroke-dasharray="5 5" fill="none"/>`
        + `<text class="lbl" x="${fx(now) - 6}" y="${fy(last.mw) - 9}" text-anchor="end">${esc(t('ch_frozen'))}</text>`;
    } else if (sc.length > 4) { const q = sc[Math.floor(sc.length / 4)]; g += `<text class="lbl" x="${fx(q.t)}" y="${fy(q.mw) + 22}" style="fill:${C.scada}">SCADA</text>`; }
    if (show.has('box')) {
      const bx = S.box.filter((p) => p.t <= now);
      g += `<path d="${path(bx, fx, fy, 'mw')}" fill="none" stroke="${C.box}" stroke-width="1.5" opacity=".6"/>`;
      for (const p of bx) g += `<circle class="pt" cx="${fx(p.t)}" cy="${fy(p.mw)}" r="5" fill="${C.box}" stroke="${C.panel}" stroke-width="2"><title>${hm(p.t)} · ${esc(p.mw)} MW · ${esc(t('ch_box'))} #${esc(p.counter)}</title></circle>`;
      const lb = bx.at(-1);
      if (lb) g += `<text class="lbl" x="${fx(lb.t) + 8}" y="${fy(lb.mw) + 4}" style="fill:${C.box}">${esc(lb.mw)} MW</text>`;
    }
    return g;
  } });
  if (!show.has('time')) return;
  timeChart($('#c-time'), { y0: 0, y1: 32, ticks: [0, 10, 20, 30], now, layers: (fx, fy, d) => {
    let g = '';
    if (ms(now) >= ms(M.holdover_at)) g += bands([band(M.holdover_at, now, t('ch_holdover'), fx, d, true)]);
    g += `<line x1="${d.m.l}" x2="${d.w - d.m.r}" y1="${fy(M.warn_us)}" y2="${fy(M.warn_us)}" stroke="${C.warning}" stroke-dasharray="12 6"/><text class="thr" x="${d.m.l + 6}" y="${fy(M.warn_us) - 5}" style="fill:${C.warning}">${esc(t('ch_warn'))}</text>`;
    g += `<line x1="${d.m.l}" x2="${d.w - d.m.r}" y1="${fy(M.alert_us)}" y2="${fy(M.alert_us)}" stroke="${C.alert}" stroke-dasharray="3 3"/><text class="thr" x="${d.m.l + 6}" y="${fy(M.alert_us) - 5}" style="fill:${C.alert}">${esc(t('ch_alert'))}</text>`;
    const tp = S.time.filter((p) => p.t <= now);
    g += `<path d="${path(tp, fx, fy, 'us')}" fill="none" stroke="${C.bone}" stroke-width="2"/>`;
    for (const p of tp.filter((_, i) => i % 3 === 0 || i === tp.length - 1)) g += `<circle class="hit" cx="${fx(p.t)}" cy="${fy(p.us)}" r="8"><title>${hm(p.t)} · ${esc(p.us)} µs · ${esc(p.status)}</title></circle>`;
    const l = tp.at(-1);
    if (l) g += `<circle cx="${fx(l.t)}" cy="${fy(l.us)}" r="5" fill="${C[l.status]}" stroke="${C.panel}" stroke-width="2"/><text class="lbl" x="${fx(l.t) + 9}" y="${fy(l.us) + 4}">${Math.abs(l.us) < 1 ? l.us.toFixed(2) : l.us.toFixed(1)} µs</text>`;
    return g;
  } });
}

function drawCargo(fig, st) {
  const show = new Set(st.show);
  fig.className = 'st-fig two';
  const mlg = [`<span class="lg"><span class="sw dash" style="color:${C.faint}"></span>${esc(t('map_route'))}</span>`];
  if (show.has('fix')) mlg.push(`<span class="lg"><span class="sw dot" style="color:${C.box}"></span>${esc(t('map_fix'))}</span>`);
  mlg.push(show.has('ais_screen') ? `<span class="lg"><span class="sw" style="color:${C.scada}"></span>${esc(t('map_onscreen'))}</span>`
    : `<span class="lg"><span class="sw x" style="color:${C.alert}">×</span>${esc(t('map_ais_bad'))}</span>`);
  if (show.has('s1')) mlg.push(`<span class="lg"><span class="sw dot" style="color:${C.vessel}"></span>Sentinel-1</span>`);
  fig.innerHTML = `<div class="panel"><h3>${mlg.join('')}</h3><svg class="chart map" id="c-map" role="img" aria-label="${esc(t('map_fix'))}"></svg></div>
    <div class="panel"><svg class="chart" id="c-lanes" role="img" aria-label="${esc(t('lane_ais'))}"></svg></div>`;
  drawMap($('#c-map'), st, show);
  laneChart($('#c-lanes'), st, show);
}

/* Lanes on one time axis (small multiples, one measure each): what the vessel says (AIS), what an ordinary tracker
   sees, and what the signed box reports (C/N0, hatch, Kineis messages). At the attack step only the first two exist. */
function laneChart(svg, st, show) {
  const { w, h } = size(svg);
  const M = D.meta, S = D.series, now = st.at, box = show.has('lanes_box');
  const m = { l: 150, r: 24, t: 8, b: 24 };
  const X0 = ms(D.meta.t0), X1 = ms(D.steps.at(-1).at);
  const fx = (iso) => m.l + ((Math.min(Math.max(ms(iso), X0), X1) - X0) / (X1 - X0)) * (w - m.l - m.r);
  const lanes = ['ais', 'tracker'].concat(box ? ['cn0', 'hatch', 'kineis'] : []);
  const gap = 10, H = Math.min(78, (h - m.t - m.b - gap * (lanes.length - 1)) / lanes.length);
  let g = '', y = m.t;
  const seg = (a, b, yy, hh, fill, label, cls = '') => `<rect class="${cls}" x="${fx(a)}" y="${yy}" width="${Math.max(fx(b) - fx(a), 6)}" height="${hh}" rx="3" fill="${fill}"/>`
    + (label && fx(b) - fx(a) > 54 ? `<text class="band-t" x="${fx(a) + 6}" y="${yy + hh / 2 + 4}" style="fill:${C.bone}">${esc(label)}</text>` : '');
  const hollow = (a, b, yy, hh, col, label) => `<rect x="${fx(a)}" y="${yy}" width="${Math.max(fx(b) - fx(a), 2)}" height="${hh}" rx="3" fill="none" stroke="${col}" stroke-dasharray="4 3"/>`
    + (label && fx(b) - fx(a) > 54 ? `<text class="band-t" x="${fx(a) + 6}" y="${yy + hh / 2 + 4}">${esc(label)}</text>` : '');
  const min = (a, b) => (ms(a) < ms(b) ? a : b);
  for (const lane of lanes) {
    const bh = Math.max(Math.min(26, H - 18), 4), by = y + (H - bh) / 2 + 6; // never negative on the first, small layout pass
    g += `<text class="lbl" x="0" y="${y + 14}">${esc(t('lane_' + lane))}</text>`;
    if (lane === 'ais') {
      const [off0, off1] = M.ais_off, [sp0, sp1] = M.ais_spoof, t0 = M.t0;
      g += seg(t0, min(off0, now), by, bh, C.raised, t('b_ais_on'));
      if (ms(now) > ms(off0)) g += hollow(off0, min(off1, now), by, bh, C.unknown, t('b_ais_off'));
      if (ms(now) > ms(sp0)) {
        g += show.has('ais_screen') ? seg(sp0, min(sp1, now), by, bh, C.raised, t('b_ais_screen'))
          : seg(sp0, min(sp1, now), by, bh, C.alert, t('b_spoof_caught'), 'q');
      }
      if (ms(now) > ms(sp1)) g += seg(sp1, now, by, bh, C.raised, '');
    } else if (lane === 'tracker') {
      const j0 = M.jam[0], j1 = M.jam[1];
      g += seg(M.t0, min(j0, now), by, bh, C.raised, t('b_ok'));
      if (ms(now) > ms(j0)) g += hollow(j0, min(j1, now), by, bh, C.unknown, t('b_lost'));
      if (ms(now) > ms(j1)) g += seg(j1, now, by, bh, C.raised, '');
    } else if (lane === 'cn0') {
      const pts = S.msgs.filter((p) => p.t <= now && p.cn0 != null);
      const fy = (v) => y + 16 + (1 - v / 50) * (H - 20);
      g += `<line x1="${m.l}" x2="${w - m.r}" y1="${fy(20)}" y2="${fy(20)}" stroke="${C.warning}" stroke-dasharray="12 6"/><text class="thr" x="${w - m.r}" y="${fy(20) - 4}" text-anchor="end" style="fill:${C.warning}">20</text>`;
      g += `<path d="${pts.map((p, i) => `${i ? 'L' : 'M'}${fx(p.t).toFixed(1)},${fy(p.cn0).toFixed(1)}`).join('')}" fill="none" stroke="${C.bone}" stroke-width="2"/>`;
      for (const p of pts) g += `<circle class="hit" cx="${fx(p.t)}" cy="${fy(p.cn0)}" r="7"><title>${hm(p.t)} · C/N0 ${esc(p.cn0)} dB-Hz · ${esc(t('lane_cn0'))} · jam ${esc(p.jam)}/255</title></circle>`;
      const jl = pts.filter((p) => p.jamming);
      if (jl.length) g += `<text class="lbl" x="${fx(jl[0].t) + 6}" y="${fy(jl[0].cn0) + 16}" style="fill:${C.alert}">${esc(t('b_jam'))} · ${esc(jl[0].cn0)} dB-Hz</text>`;
    } else if (lane === 'hatch') {
      const op = S.msgs.filter((p) => p.t <= now && p.open);
      if (op.length) {
        const end = S.msgs.find((p) => p.t > op.at(-1).t && !p.open);
        g += seg(op[0].t, end && end.t <= now ? end.t : now, by, bh, C.alert, t('b_open'), 'q');
      }
      g += `<line x1="${m.l}" x2="${w - m.r}" y1="${by + bh / 2}" y2="${by + bh / 2}" stroke="${C.rule}" />`;
    } else if (lane === 'kineis') {
      for (const p of S.msgs.filter((x) => x.t <= now)) {
        const col = p.theft ? C.alert : p.status === 'warning' ? C.warning : C.bone;
        g += `<g><title>${hm(p.t)} · ${esc(t('lane_kineis'))} · ${esc(p.status)}</title><line x1="${fx(p.t)}" x2="${fx(p.t)}" y1="${by}" y2="${by + bh}" stroke="${col}" stroke-width="2"/></g>`;
      }
    }
    y += H + gap;
  }
  const step = 2 * 3.6e6;
  for (const x of tsTicks(X0, X1, step)) {
    const iso = new Date(x).toISOString();
    g += `<text x="${fx(iso)}" y="${h - 6}" text-anchor="middle">${hm(iso)}</text>`;
  }
  const nx = fx(now);
  g += `<rect class="future" x="${nx}" y="${m.t}" width="${Math.max(w - m.r - nx, 0)}" height="${h - m.t - m.b}"/><line class="now" x1="${nx}" x2="${nx}" y1="${m.t}" y2="${h - m.b}"/>`;
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
  svg.innerHTML = g;
}

function drawMap(svg, st, show) {
  const { w, h } = size(svg);
  const M = D.meta, now = st.at, S = D.series;
  const b = { la0: 42.55, la1: 44.45, lo0: 27.7, lo1: 29.95 };
  const kx = Math.cos((44 * Math.PI) / 180);
  const s = Math.min((w - 20) / ((b.lo1 - b.lo0) * kx), (h - 20) / (b.la1 - b.la0));
  const ox = (w - (b.lo1 - b.lo0) * kx * s) / 2, oy = (h - (b.la1 - b.la0) * s) / 2;
  const px = (lo) => ox + (lo - b.lo0) * kx * s, py = (la) => oy + (b.la1 - la) * s;
  const coast = M.coast.filter((p) => p.lat >= b.la0 - 0.3 && p.lat <= b.la1 + 0.3);
  const x0 = Math.max(px(b.lo0), 0);
  let g = `<clipPath id="mapclip"><rect x="${x0}" y="${py(b.la1)}" width="${px(b.lo1) - x0}" height="${py(b.la0) - py(b.la1)}" rx="6"/></clipPath>`
    + `<rect x="${x0}" y="${py(b.la1)}" width="${px(b.lo1) - x0}" height="${py(b.la0) - py(b.la1)}" rx="6" fill="${C.map}"/>`
    + `<path class="land" clip-path="url(#mapclip)" d="M${x0},${py(b.la1 + 1)} ${coast.map((p) => `L${px(p.lon)},${py(p.lat)}`).join(' ')} L${x0},${py(b.la0 - 1)}Z"/>`;
  g += `<text class="land-t" x="${px(27.95)}" y="${py(44.3)}">${esc(t('map_land'))}</text><text class="sea-t" x="${px(29.3)}" y="${py(43.1)}">${esc(t('map_sea'))}</text>`;
  for (const [n, la, lo] of [['Constanța', 44.17, 28.63], ['Mangalia', 43.81, 28.58], ['Varna', 43.21, 27.92]]) {
    g += `<circle class="town" cx="${px(lo)}" cy="${py(la)}" r="2.5"/><text class="town-t" x="${px(lo) - 6}" y="${py(la) + 4}" text-anchor="end">${n}</text>`;
  }
  const line = (pts, col, dash = '', wdt = 1.6) => (pts.length > 1 ? `<path d="${pts.map((p, i) => `${i ? 'L' : 'M'}${px(p.lon).toFixed(1)},${py(p.lat).toFixed(1)}`).join('')}" stroke="${col}" stroke-width="${wdt}" fill="none" ${dash ? `stroke-dasharray="${dash}"` : ''}/>` : '');
  g += line(M.route_planned, C.faint, '4 5');
  const ais = M.ais.filter((a) => a.time <= now);
  if (show.has('ais_screen')) { // the screen: one AIS track, with a short gap, still on route
    g += line(ais.filter((a) => a.time < M.ais_off[0]), C.scada) + line(ais.filter((a) => a.time >= M.ais_spoof[0]), C.scada);
    const l = ais.at(-1);
    if (l) g += `<circle cx="${px(l.lon)}" cy="${py(l.lat)}" r="5" fill="${C.scada}"/><text class="lbl" x="${px(l.lon) + 10}" y="${py(l.lat) + 4}">AIS · ${hm(l.time)}</text>`;
  } else if (show.has('ais')) {
    const bad = ais.filter((a) => a.truth === 'spoofed');
    for (const a of bad.filter((_, i) => i % 3 === 0)) { const x = px(a.lon), y = py(a.lat); g += `<path d="M${x - 3.5},${y - 3.5}L${x + 3.5},${y + 3.5}M${x + 3.5},${y - 3.5}L${x - 3.5},${y + 3.5}" stroke="${C.alert}" stroke-width="1.8"><title>AIS ${hm(a.time)}</title></path>`; }
    if (bad.length) { const a = bad.at(-1); g += `<text class="lbl" x="${px(a.lon) + 10}" y="${py(a.lat) - 12}" style="fill:${C.alert}">${esc(t('map_ais_bad'))} · ${hm(a.time)}</text>`; } // above its point: the last-fix label sits below the box's fix
  }
  if (show.has('fix')) {
    const fx_ = S.msgs.filter((p) => p.t <= now && p.fix && p.lat != null);
    g += line(fx_, C.box, '', 2);
    for (const p of fx_) g += `<circle class="hit" cx="${px(p.lon)}" cy="${py(p.lat)}" r="6"><title>${hm(p.t)} · ${p.lat.toFixed(3)}, ${p.lon.toFixed(3)}</title></circle>`;
    const l = fx_.at(-1);
    if (l) {
      g += `<circle cx="${px(l.lon)}" cy="${py(l.lat)}" r="7" fill="${C.box}" stroke="${C.panel}" stroke-width="2"/>`;
      if (show.has('last')) g += `<text class="lbl" x="${px(l.lon)}" y="${py(l.lat) + 24}" text-anchor="middle">${esc(t('map_last', { t: hm(l.t) }))}</text>`;
    }
  }
  if (show.has('s1')) {
    for (const d of S.s1) for (const p of d.positions) g += `<circle cx="${px(p.lon)}" cy="${py(p.lat)}" r="5" fill="none" stroke="${C.vessel}" stroke-width="2"/>`;
    if (S.s1.length) { const p = S.s1[0].positions[0]; g += `<text class="band-t" x="${px(p.lon) - 14}" y="${py(p.lat) - 12}" text-anchor="end" style="fill:${C.vessel}">${esc(t('map_s1', { t: hm(S.s1[0].t) }))}</text>`; }
  }
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
  svg.innerHTML = g;
}

// ---------- interaction ----------
document.addEventListener('click', (e) => {
  const s = e.target.closest('[data-step]'); if (s) return go(Number(s.dataset.step));
  if (e.target.closest('#prev')) return go(ui.step - 1);
  if (e.target.closest('#next')) return go(ui.step + 1);
  const c = e.target.closest('[data-case]');
  if (c && c.dataset.case !== ui.case) { ui.case = c.dataset.case; ui.step = 0; history.replaceState(null, '', `?case=${ui.case}&lang=${ui.lang}#1`); return load(); }
  const l = e.target.closest('[data-lang]');
  if (l && l.dataset.lang !== ui.lang) { ui.lang = l.dataset.lang; history.replaceState(null, '', `?case=${ui.case}&lang=${ui.lang}#${ui.step + 1}`); return load(); }
});
document.addEventListener('keydown', (e) => {
  if (e.altKey || e.metaKey || e.ctrlKey) return;
  if (['ArrowRight', 'PageDown', ' '].includes(e.key)) { e.preventDefault(); go(ui.step + 1); }
  else if (['ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); go(ui.step - 1); }
  else if (e.key === 'Home') go(0);
  else if (e.key === 'End' && D?.steps) go(D.steps.length - 1);
});
let rz; window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => D?.ready && drawFig(D.steps[ui.step]), 120); });
window.addEventListener('hashchange', () => { const n = parseInt(location.hash.slice(1), 10); if (Number.isFinite(n) && n - 1 !== ui.step) go(n - 1); });
load();
