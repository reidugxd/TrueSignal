/* TrueSignal: every time on screen is Romania time (Europe/Bucharest: EET, EEST in summer, switched by the browser's
   time-zone data, never by the system clock's zone). Events, the contract and the API stay UTC; only display changes.
   Shared by app.js, watch.js and story.js. */
'use strict';

const TS_TZ = 'Europe/Bucharest';
const TS_FMT = new Intl.DateTimeFormat('en-GB', {
  timeZone: TS_TZ, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
});
const TS_CACHE = new Map();

// A time (ISO string, Date or ms) -> 'YYYY-MM-DD HH:MM:SS' in Bucharest; '' when missing or invalid.
function tsLocal(x) {
  if (x == null || x === '') return '';
  const v = x instanceof Date ? x.getTime() : typeof x === 'number' ? x : Date.parse(x);
  if (!Number.isFinite(v)) return '';
  const k = Math.floor(v / 1000);
  let s = TS_CACHE.get(k);
  if (s === undefined) {
    const p = Object.fromEntries(TS_FMT.formatToParts(new Date(k * 1000)).map((o) => [o.type, o.value]));
    s = `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}:${p.second}`;
    if (TS_CACHE.size > 20000) TS_CACHE.clear();
    TS_CACHE.set(k, s);
  }
  return s;
}

// Bucharest minus UTC at that moment, in ms (+2 h in winter, +3 h in summer).
function tsOffset(v) {
  const s = tsLocal(v);
  if (!s) return 0;
  const k = Math.floor(v / 1000) * 1000;
  return Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10), +s.slice(11, 13), +s.slice(14, 16), +s.slice(17, 19)) - k;
}

// Axis ticks every `step` ms between d0 and d1, on round Bucharest wall-clock times (midnight, 06:00, ... not UTC).
function tsTicks(d0, d1, step) {
  const out = [], off = tsOffset(d0);
  for (let v = Math.ceil((d0 + off) / step) * step - off; v <= d1 && out.length < 500; v += step) out.push(v);
  return out;
}
