/* TrueSignal map marks, shared by the Sites page (app.js) and Watch (watch.js).
   Shape says WHAT it is (one inline SVG glyph per kind); colour and the badge border say the STATE, as in DESIGN.md
   (solid ok, dashed warning, dotted alert, thin dashed unknown); a rounded-square badge means simulated.
   No emoji, no library. Also: wheel / trackpad zoom for both maps. */
'use strict';

const TS_GLYPH = {
  // filled silhouettes (aircraft, vessel) read at 12-14px; the rest are 1.6px strokes
  aircraft: '<path fill="currentColor" stroke="none" d="M8 1.2c.7 0 1.1.7 1.1 1.4v3.5l5.4 3.1v1.5L9.1 9.1V12l1.7 1.3v1.2L8 13.8l-2.8.7v-1.2L6.9 12V9.1l-5.4 1.6V9.2l5.4-3.1V2.6c0-.7.4-1.4 1.1-1.4z"/>',
  vessel: '<path fill="currentColor" stroke="none" d="M1.5 9.2h13l-2.3 4.3H3.8z"/><path d="M5 8.6V5.2h5.5v3.4M7.7 5.2V2"/>',
  galileo: '<rect x="6" y="6" width="4" height="4"/><path d="M1.5 5.5h3v5h-3zM11.5 5.5h3v5h-3zM4.5 8H6M10 8h1.5M8 6V3.5M6.8 3.5h2.4"/>',
  egnos: '<circle cx="8" cy="12" r="1.4" fill="currentColor"/><path d="M5.2 9.3a4 4 0 0 1 5.6 0M2.8 6.8a7.4 7.4 0 0 1 10.4 0M8 10.5V7"/>',
  copernicus: '<rect x="2" y="3" width="12" height="10" rx="1"/><path d="M2.6 11.6l3.5-4 2.8 2.8 1.9-1.9 2.6 3"/><circle cx="11" cy="6" r="1"/>',
  kineis: '<rect x="2" y="4" width="12" height="8.5" rx="1"/><path d="M2.6 4.6L8 9l5.4-4.4"/>',
  // SCADA link: a monitor screen; cargo check: a container with corrugations
  scada: '<rect x="2" y="2.5" width="12" height="8.5" rx="1"/><path d="M5.5 14h5M8 11v3M4.5 8.5l2.2-2.4 2 1.6 2.8-3"/>',
  cargo: '<rect x="1.5" y="4" width="13" height="8.5" rx=".8"/><path d="M4.5 4v8.5M7 4v8.5M9.5 4v8.5M12 4v8.5"/>',
  cams: '<circle cx="8" cy="8" r="2.8"/><path d="M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2M3.4 3.4l1.4 1.4M11.2 11.2l1.4 1.4M3.4 12.6l1.4-1.4M11.2 4.8l1.4-1.4"/>',
};
TS_GLYPH.maritime = TS_GLYPH.vessel;
TS_GLYPH.adsb = TS_GLYPH.aircraft;

const tsSvg = (kind, cls = '') => `<svg class="gl ${cls}" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${TS_GLYPH[kind] || '<circle cx="8" cy="8" r="3.5" fill="currentColor"/>'}</svg>`;

// One legend row per kind; `label(key)` is the page's t(). Items: [kind, labelKey, extraClass].
function tsLegend(items, label, esc) {
  return items.map(([kind, key, cls]) => {
    let sw;
    if (kind === 'site') sw = '<span class="lg-sw lg-site"></span>';
    else if (kind === 'site-mobile') sw = '<span class="lg-sw lg-site lg-mobile"></span>';
    else if (kind === 'zone') sw = '<span class="lg-sw lg-zone"></span>';
    else if (kind === 'aircraft' || kind === 'vessel') sw = `<span class="lg-sw lg-plain ${cls || ''}">${tsSvg(kind, cls === 'excl' || cls === 'none' ? 'hollow' : '')}</span>`;
    else sw = `<span class="lg-sw mk-ic st-ok ${cls || ''}" style="color:var(--text)">${tsSvg(kind)}</span>`;
    return `<span class="lg-it">${sw}${esc(label(key))}</span>`;
  }).join('');
}

/* Zoom with the wheel and the trackpad, centred on the cursor. Pinch on a Mac trackpad arrives as `wheel` with
   ctrlKey (Chrome, Firefox, Edge) or as gesture* events (Safari). A mouse wheel notch zooms one level; a two-finger
   trackpad scroll pans the map. Listeners sit on the map only, so the page scrolls normally elsewhere.
   `map` holds {z, cx, cy}; `redraw()` repaints; zoom levels stay integers (raster tiles). */
function tsMapWheel(mapEl, map, redraw, zmin = 3, zmax = 14) {
  let acc = 0, gestureBase = null;
  const zoomAt = (d, clientX, clientY) => {
    const z = Math.min(zmax, Math.max(zmin, map.z + d));
    if (z === map.z) return;
    const r = mapEl.getBoundingClientRect(), mx = clientX - r.left - r.width / 2, my = clientY - r.top - r.height / 2;
    const f = 2 ** (z - map.z);
    map.cx = (map.cx + mx) * f - mx; map.cy = (map.cy + my) * f - my; map.z = z;
    redraw();
  };
  mapEl.addEventListener('wheel', (e) => {
    if (e.target.closest?.('.map-zoom')) return;
    e.preventDefault();
    const px = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1;
    const dy = e.deltaY * px, dx = e.deltaX * px;
    const mouseNotch = !e.ctrlKey && (e.deltaMode !== 0 || (dx === 0 && Math.abs(dy) >= 50 && Number.isInteger(e.deltaY)));
    if (e.ctrlKey || mouseNotch) {
      acc += dy;
      const step = e.ctrlKey ? 40 : 50;
      while (Math.abs(acc) >= step) { zoomAt(acc < 0 ? 1 : -1, e.clientX, e.clientY); acc -= Math.sign(acc) * step; if (!e.ctrlKey) { acc = 0; break; } }
    } else { // two-finger scroll on a trackpad: pan
      map.cx += dx; map.cy += dy; redraw();
    }
  }, { passive: false });
  // Safari: pinch is a gesture event with a cumulative scale
  mapEl.addEventListener('gesturestart', (e) => { e.preventDefault(); gestureBase = 1; });
  mapEl.addEventListener('gesturechange', (e) => {
    e.preventDefault();
    if (gestureBase == null) return;
    if (e.scale / gestureBase >= 1.4) { zoomAt(1, e.clientX, e.clientY); gestureBase = e.scale; }
    else if (e.scale / gestureBase <= 0.7) { zoomAt(-1, e.clientX, e.clientY); gestureBase = e.scale; }
  });
  mapEl.addEventListener('gestureend', (e) => { e.preventDefault(); gestureBase = null; });
  return zoomAt;
}

// Hover hit-test for both maps: an area mark (the zone of degraded aircraft) must not hide the marks drawn inside it.
// Zones take no pointer events (CSS); a point mark under the cursor wins, and only on empty ground inside a zone
// does the zone itself answer, by geometry.
function tsHitMark(e, layer) {
  for (const el of document.elementsFromPoint(e.clientX, e.clientY)) {
    const mk = el.closest?.('.mk');
    if (mk && layer.contains(mk) && !mk.classList.contains('mk-zone')) return mk;
  }
  for (const z of layer.querySelectorAll('.mk-zone')) {
    const r = z.getBoundingClientRect();
    if (Math.hypot(e.clientX - (r.left + r.width / 2), e.clientY - (r.top + r.height / 2)) <= r.width / 2) return z;
  }
  return null;
}

// Basemap for both maps: Esri World Imagery (satellite) with Esri's boundaries-and-places labels on top.
const TS_TILE_LAYERS = [
  'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile',
  'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile',
];
function tsTileImgs(z, tx, ty, parent) {
  const n = 2 ** z, x = ((tx % n) + n) % n;
  return TS_TILE_LAYERS.map((base, i) => {
    const img = new Image(); img.alt = ''; img.draggable = false;
    if (i) img.className = 'lbl';
    img.src = `${base}/${z}/${ty}/${x}`;
    parent.append(img); return img;
  });
}

// Turn a mark's glyph to a direction (degrees from north, clockwise); the aircraft glyph is drawn nose-up.
// Only a finite number is used, so a missing or odd track leaves the icon upright.
function tsRotate(el, deg) {
  const svg = el && el.firstElementChild;
  if (svg && typeof deg === 'number' && Number.isFinite(deg)) svg.style.transform = `rotate(${deg}deg)`;
}
