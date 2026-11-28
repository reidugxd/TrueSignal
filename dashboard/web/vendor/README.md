# Vendored files for the satellite globe (`web/globe.js`)

Everything the globe needs is served from this folder by `server.py`; the browser makes no request to another host
(CSP `script-src 'self'`, `img-src 'self'`). Downloaded on 28 Nov 2026, approved by the team.

| Folder | What | Source | Version | Licence | Check |
| --- | --- | --- | --- | --- | --- |
| `globe.gl/` | `globe.gl.min.js` (UMD bundle: globe.gl, three-globe, three.js r185, kapsule, tween.js, d3 parts, h3-js) | npm tarball `https://registry.npmjs.org/globe.gl/-/globe.gl-2.46.2.tgz` (23.4 MB; only `dist/globe.gl.min.js`, 1.9 MB, copied) | 2.46.2 | MIT (`LICENSE`); bundled h3-js is Apache-2.0 | npm `integrity` `sha512-oh5fx/sTVtFa06OrLXxgfZ5TV1xhDzLKw0muc0fxJfpHrvfDNRspGqrgURpEBBYWS7REzQA78vodUrjbpfYoqA==` matched |
| `three/` | `LICENSE` only: three.js is inside the globe.gl bundle (`REVISION "185"`) | npm tarball `https://registry.npmjs.org/three/-/three-0.185.0.tgz` | 0.185.0 | MIT | npm `integrity` `sha512-+yRrcRO2iZa8uzvNNl0d7cL4huhgKgBvVJ0njcTe8xFqZ6DMAFZdCKDP91SEAuj25bNAj7k1QQdf+srZywVK6w==` matched |
| `satellite.js/` | SGP4 propagation, ES modules from `dist/` (the WASM build is not copied; `globe.js` imports `io.js`, `propagation.js`, `transforms.js` directly) | npm tarball `https://registry.npmjs.org/satellite.js/-/satellite.js-7.2.0.tgz` (167 KB) | 7.2.0 | MIT (`LICENSE.md`) | npm `integrity` `sha512-O0GqxEU3SZ6ez1JPYyptPboZMZ6xK1xGEOm+OjUHgi1CuqDEVr+SRQXlbT2eApeoQ7HLh7yFiXR4S8M/+tpVaQ==` matched |
| `nasa/` | `blue-marble-2004-11-4096.jpg`: NASA Blue Marble Next Generation, topography and bathymetry, November 2004, resized from 5400x2700 to 4096x2048 with `sips` (quality 82) | `https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/november/world.topo.bathy.200411.3x5400x2700.jpg` (2,540,426 bytes, sha256 `388422e3bfc62517af2a9d538989a2f859fc193e6f6cde72c3d230ef29c2e69f`), linked from visibleearth.nasa.gov | Nov 2004 | Public domain (NASA Earth Observatory, credit "NASA") | file 1.8 MB |

The page draws the Blue Marble in its own colours, desaturated and darkened by a shader change in `globe.js`
(`GROUND`), so it sits in the Graphite Neutral palette (`DESIGN.md`, Satellite globe).

TLEs are not here: `web/tle/` (CelesTrak GP), refreshed by `dashboard/tle.py` (daily by `.github/workflows/tle-refresh.yml`, and by `server.py` when older than 20 h).
