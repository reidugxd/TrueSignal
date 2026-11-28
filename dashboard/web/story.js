/* TrueSignal /story: one use case in four steps (normal, attack, detection, response) for the pitch.
   Renders /api/story (dashboard/story.py); the verdict at each step is computed in Python with the dashboard code.
   Charts are plain SVG, no library. Event text is escaped before it reaches the DOM. */
'use strict';

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const tok = (n) => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim(); // colours come from the palette in style.css
const C = { scada: tok('muted'), box: tok('text'), bone: tok('text'), ok: tok('ok'), warning: tok('warn'), alert: tok('alert'), unknown: tok('unk'), faint: tok('faint'), focus: tok('focus'), panel: tok('panel'), map: tok('map') };
const DOWN = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.5v8M4.5 7.5L8 11l3.5-3.5M3 13.5h10"/></svg>';

const params = new URLSearchParams(location.search);
const ui = { case: params.get('case') === 'cargo' ? 'cargo' : 'wind', lang: params.get('lang') === 'ro' ? 'ro' : 'en', step: 0 };
let D = null;
const t = (k, v) => { let s = D?.t?.[k] ?? k; if (v) for (const [a, b] of Object.entries(v)) s = s.replaceAll(`{${a}}`, b); return s; };
const ms = (iso) => Date.parse(iso);
const hm = (iso) => (iso ? iso.slice(11, 16) : '–');

async function load() {
  const r = await fetch(`/api/story?case=${ui.case}&lang=${ui.lang}`, { cache: 'no-store' });
  D = await r.json();
  const n = parseInt(location.hash.slice(1), 10);
  ui.step = Number.isFinite(n) ? Math.min(Math.max(n - 1, 0), (D.steps?.length || 1) - 1) : Math.min(ui.step, (D.steps?.length || 1) - 1);
  render();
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
  $('#st-kicker').innerHTML = `${esc(t('step_of', { n: ui.step + 1, m: D.steps.length }))} · <b>${esc(t('step_' + st.id))}</b> · <span class="num">${esc(st.at.slice(0, 16).replace('T', ' '))} ${esc(t('time_utc'))}</span>`;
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
  for (let x = Math.ceil(X0 / step) * step; x <= X1; x += step) {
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
      for (const p of bx) g += `<circle class="pt" cx="${fx(p.t)}" cy="${fy(p.mw)}" r="5" fill="${C.box}" stroke="${C.panel}" stroke-width="2"><title>${hm(p.t)} · ${p.mw} MW · ${esc(t('ch_box'))} #${p.counter}</title></circle>`;
      const lb = bx.at(-1);
      if (lb) g += `<text class="lbl" x="${fx(lb.t) + 8}" y="${fy(lb.mw) + 4}" style="fill:${C.box}">${lb.mw} MW</text>`;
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
    for (const p of tp.filter((_, i) => i % 3 === 0 || i === tp.length - 1)) g += `<circle class="hit" cx="${fx(p.t)}" cy="${fy(p.us)}" r="8"><title>${hm(p.t)} · ${p.us} µs · ${p.status}</title></circle>`;
    const l = tp.at(-1);
    if (l) g += `<circle cx="${fx(l.t)}" cy="${fy(l.us)}" r="5" fill="${C[l.status]}" stroke="${C.panel}" stroke-width="2"/><text class="lbl" x="${fx(l.t) + 9}" y="${fy(l.us) + 4}">${Math.abs(l.us) < 1 ? l.us.toFixed(2) : l.us.toFixed(1)} µs</text>`;
    return g;
  } });
}

function drawCargo(fig, st) {
  const show = new Set(st.show), now = st.at, M = D.meta, S = D.series;
  fig.className = 'st-fig two';
  const lg = [];
  if (show.has('signed')) lg.push(`<span class="lg"><span class="sw dot" style="color:${C.box}"></span>${esc(t('ch_signed'))}</span>`);
  if (show.has('screen')) lg.push(`<span class="lg"><span class="sw" style="color:${C.scada}"></span>${esc(t('ch_screen'))}</span>`);
  if (show.has('claimed')) lg.push(`<span class="lg"><span class="sw x" style="color:${C.alert}">×</span>${esc(t('ch_claimed'))}</span>`);
  if (show.has('without')) lg.push(`<span class="lg"><span class="sw dash" style="color:${C.faint}"></span>${esc(t('ch_without'))}</span>`);
  const mlg = [`<span class="lg"><span class="sw dot" style="color:${C.box}"></span>${esc(t('map_trusted'))}</span>`, `<span class="lg"><span class="sw x" style="color:${show.has('trusted') ? C.alert : C.scada}">×</span>${esc(t('map_reported'))}</span>`];
  if (show.has('route')) mlg.push(`<span class="lg"><span class="sw dash" style="color:${C.faint}"></span>${esc(t('map_route'))}</span>`);
  fig.innerHTML = `<div class="panel"><h3>${mlg.join('')}</h3><svg class="chart map" id="c-map" role="img" aria-label="${esc(t('map_reported'))}"></svg></div>
    <div class="panel"><h3>${esc(t('ch_temp'))}${lg.join('')}</h3><svg class="chart" id="c-temp" role="img" aria-label="${esc(t('ch_temp'))}"></svg></div>`;
  drawMap($('#c-map'), st, show);
  timeChart($('#c-temp'), { y0: -20, y1: -10, ticks: [-20, -18, -16, -14, -12, -10], now, layers: (fx, fy, d) => {
    let g = '';
    if (show.has('bands')) {
      const bl = [];
      if (ms(now) >= ms(M.door[0])) bl.push(band(M.door[0], M.door[1], t('ch_door'), fx, d));
      if (ms(now) >= ms(M.power_off)) bl.push(band(M.power_off, ms(now) < ms(M.power_on) ? now : M.power_on, t('ch_power_off'), fx, d));
      if (ms(now) >= ms(M.spoof[0])) bl.push(band(M.spoof[0], ms(now) < ms(M.spoof[1]) ? now : M.spoof[1], t('ch_spoof'), fx, d, true));
      g += bands(bl);
    }
    g += `<line x1="${d.m.l}" x2="${d.w - d.m.r}" y1="${fy(M.limit)}" y2="${fy(M.limit)}" stroke="${C.warning}" stroke-dasharray="12 6"/><text class="thr" x="${d.m.l + 6}" y="${fy(M.limit) - 6}" style="fill:${C.warning}">${esc(t('ch_limit'))}</text>`;
    if (show.has('without')) {
      const a = M.without[0], b = M.without[1], end = lastTime();
      const f = (ms(end) - ms(a.time)) / (ms(b.time) - ms(a.time)), vEnd = a.temperature + f * (b.temperature - a.temperature);
      g += `<path d="M${fx(a.time)},${fy(a.temperature)}L${fx(end)},${fy(Math.min(vEnd, -10))}" stroke="${C.faint}" stroke-width="2" stroke-dasharray="6 5" fill="none"/>`
        + `<text class="lbl" x="${fx(end) + 6}" y="${fy(Math.min(vEnd, -10)) + 4}" style="fill:${C.scada}">≈ ${Math.round(b.temperature)} °C</text>`
        + `<text class="band-t" x="${fx(end) + 6}" y="${fy(Math.min(vEnd, -10)) + 19}">${esc(hm(M.arrival))}</text>`;
    }
    if (show.has('screen')) { // what the ordinary tracker shows: the fake -18 °C, flat
      g += `<path d="M${fx(D.meta.t0)},${fy(-18)}H${fx(now)}" stroke="${C.scada}" stroke-width="2" fill="none"/><text class="lbl" x="${fx(now) - 6}" y="${fy(-18) - 9}" text-anchor="end">-18 °C · ${esc(t('ch_screen'))}</text>`;
    }
    if (show.has('signed')) {
      const sg = S.signed.filter((p) => p.t <= now && p.temp != null);
      g += `<path d="${path(sg, fx, fy, 'temp')}" fill="none" stroke="${C.box}" stroke-width="2"/>`;
      for (const p of sg) g += `<circle class="hit" cx="${fx(p.t)}" cy="${fy(p.temp)}" r="7"><title>${hm(p.t)} · ${p.temp} °C · ${p.door} · OSNMA ${p.osnma}</title></circle>`;
      const l = sg.at(-1);
      if (l) g += `<circle cx="${fx(l.t)}" cy="${fy(l.temp)}" r="5" fill="${C.box}" stroke="${C.panel}" stroke-width="2"/><text class="lbl" x="${fx(l.t) + 9}" y="${fy(l.temp) + 4}" style="fill:${C.box}">${l.temp.toFixed(1)} °C</text>`;
    }
    if (show.has('claimed')) {
      for (const p of S.claimed.filter((x) => x.t <= now)) {
        const x = fx(p.t), y = fy(p.temp);
        g += `<g><title>${hm(p.t)} · ${p.temp} °C · ${esc(t('ch_rejected'))} (${p.kind})</title><path d="M${x - 5},${y - 5}L${x + 5},${y + 5}M${x + 5},${y - 5}L${x - 5},${y + 5}" stroke="${C.alert}" stroke-width="2.2"/></g>`;
      }
      const c = S.claimed.filter((x) => x.t <= now);
      if (c.length) g += `<text class="lbl" x="${fx(c[0].t) - 6}" y="${fy(-18) + 22}" text-anchor="end" style="fill:${C.alert}">${esc(t('ch_rejected'))} ×${c.length}</text>`;
    }
    return g;
  } });
}

function drawMap(svg, st, show) {
  const { w, h } = size(svg);
  const M = D.meta, now = st.at;
  const b = { la0: 42.55, la1: 44.45, lo0: 27.7, lo1: 29.75 };
  const kx = Math.cos((44 * Math.PI) / 180);
  const sx = (w - 20) / ((b.lo1 - b.lo0) * kx), sy = (h - 20) / (b.la1 - b.la0), s = Math.min(sx, sy);
  const ox = (w - (b.lo1 - b.lo0) * kx * s) / 2, oy = (h - (b.la1 - b.la0) * s) / 2;
  const px = (lo) => ox + (lo - b.lo0) * kx * s, py = (la) => oy + (b.la1 - la) * s;
  const coast = M.coast.filter((p) => p.lat >= b.la0 - 0.3 && p.lat <= b.la1 + 0.3);
  const x0 = Math.max(px(b.lo0), 0);
  let g = `<clipPath id="mapclip"><rect x="${x0}" y="${py(b.la1)}" width="${px(b.lo1) - x0}" height="${py(b.la0) - py(b.la1)}" rx="6"/></clipPath>`
    + `<rect x="${x0}" y="${py(b.la1)}" width="${px(b.lo1) - x0}" height="${py(b.la0) - py(b.la1)}" rx="6" fill="${C.map}"/>`
    + `<path class="land" clip-path="url(#mapclip)" d="M${x0},${py(b.la1 + 1)} ${coast.map((p) => `L${px(p.lon)},${py(p.lat)}`).join(' ')} L${x0},${py(b.la0 - 1)}Z"/>`;
  g += `<text class="land-t" x="${px(27.95)}" y="${py(44.3)}">${esc(t('map_land'))}</text><text class="sea-t" x="${px(29.25)}" y="${py(43.5)}">${esc(t('map_sea'))}</text>`;
  for (const [n, la, lo] of [['Constanța', 44.17, 28.63], ['Eforie', 44.06, 28.63], ['Mangalia', 43.81, 28.58], ['Varna', 43.21, 27.92]]) {
    g += `<circle class="town" cx="${px(lo)}" cy="${py(la)}" r="2.5"/><text class="town-t" x="${px(lo) - 6}" y="${py(la) + 4}" text-anchor="end">${n}</text>`;
  }
  if (show.has('route')) {
    const rt = M.route_true.filter((p) => p.time <= now);
    if (rt.length) g += `<path d="${rt.map((p, i) => `${i ? 'L' : 'M'}${px(p.lon)},${py(p.lat)}`).join('')}" stroke="${C.faint}" stroke-width="2" stroke-dasharray="4 5" fill="none"/>`;
  }
  const pos = D.series.positions.filter((p) => p.t <= now);
  if (show.has('reported')) {
    const sp = pos.filter((p) => !p.trusted);
    const col = show.has('trusted') ? C.alert : C.scada;
    if (!show.has('trusted')) { // the ordinary tracker draws its track through the fake points
      const tr = pos.filter((p) => p.t >= M.sail_at);
      g += `<path d="${tr.map((p, i) => `${i ? 'L' : 'M'}${px(p.lon)},${py(p.lat)}`).join('')}" stroke="${C.scada}" stroke-width="1.5" fill="none" opacity=".8"/>`;
    }
    for (const p of sp) { const x = px(p.lon), y = py(p.lat); g += `<g><title>${hm(p.t)} · ${p.lat.toFixed(3)}, ${p.lon.toFixed(3)}</title><path d="M${x - 4},${y - 4}L${x + 4},${y + 4}M${x + 4},${y - 4}L${x - 4},${y + 4}" stroke="${col}" stroke-width="2"/></g>`; }
    if (sp.length) { const p = sp[0]; g += `<text class="lbl" x="${px(p.lon) - 10}" y="${py(p.lat) - 12}" text-anchor="end" style="fill:${col}">${esc(t('ch_on_land'))} · ${hm(p.t)}</text>`; }
  }
  // the container: last trusted position (blue). Before any trust check (attack step) it is the tracker's last point.
  const trusted = pos.filter((p) => p.trusted);
  const lt = trusted.at(-1);
  if (lt) {
    g += `<circle cx="${px(lt.lon)}" cy="${py(lt.lat)}" r="7" fill="${C.box}" stroke="${C.panel}" stroke-width="2"/>`;
    const right = px(lt.lon) > w * 0.6; // near the right edge the label goes on the left of the mark
    if (show.has('trusted')) g += `<text class="lbl" x="${px(lt.lon) + (right ? 0 : 12)}" y="${py(lt.lat) + (right ? 24 : 4)}" text-anchor="${right ? 'middle' : 'start'}" style="fill:${C.box}">${esc(t('ch_trusted_at', { t: hm(lt.t) }))}</text>`;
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
  else if (e.key === 'End') go(D.steps.length - 1);
});
let rz; window.addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => D?.ready && drawFig(D.steps[ui.step]), 120); });
window.addEventListener('hashchange', () => { const n = parseInt(location.hash.slice(1), 10); if (Number.isFinite(n) && n - 1 !== ui.step) go(n - 1); });
load();
