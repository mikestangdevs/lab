// App shell: loads city.wasm (no bindings, plain exports), drives the frame loop,
// 3D camera + input, HUD, video capture and the window.__SIM__ automation API.
import { Renderer, cameraMatrices } from './render.js';

const $ = (id) => document.getElementById(id);
const canvas = $('c');
const SIM_SPEED = 5;          // simulated seconds per real second
const MODES = ['normal', 'greenwave', 'allred', 'chaos'];
const MODE_LABEL = { normal: 'Normal', greenwave: 'Green Wave', allred: 'All Red', chaos: 'Chaos' };
const DIRS = { E: 0, S: 1, W: 2, N: 3, e: 0, s: 1, w: 2, n: 3 };

function fail(msg) {
  const e = $('err');
  e.style.display = 'grid';
  e.textContent = msg;
  throw new Error(msg);
}

// ---------- WASM ----------
async function loadWasm(url) {
  const resp = await fetch(url);
  if (!resp.ok) fail(`failed to fetch ${url}: ${resp.status}`);
  const clone = resp.clone();
  try {
    const [{ instance }, buf] = await Promise.all([WebAssembly.instantiateStreaming(resp, {}), clone.arrayBuffer()]);
    return { instance, bytes: buf.byteLength };
  } catch (_) {
    // e.g. served without application/wasm MIME: fall back to non-streaming
    const buf = await (await fetch(url)).arrayBuffer();
    const { instance } = await WebAssembly.instantiate(buf, {});
    return { instance, bytes: buf.byteLength };
  }
}

const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'high-performance' });
if (!gl) fail('WebGL2 is not available in this browser.');

const { instance, bytes: wasmBytes } = await loadWasm('city.wasm');
const W = instance.exports;
const MAX_AGENTS = W.max_agents();
W.init((Math.random() * 1e9) >>> 0, 100000);

const geo = {
  nx: W.grid_nx(), ny: W.grid_ny(), dx: W.grid_dx(), dy: W.grid_dy(), margin: W.grid_margin(),
  worldW: W.world_w(), worldH: W.world_h(), lanes: W.lanes_per_dir(), laneW: W.lane_w(),
  median: W.median_half(), roadHalf: W.road_half(), boxHalf: W.box_half(),
  numRoads: W.num_roads(), numH: W.num_hroads(),
};
let renderer;
try { renderer = new Renderer(gl, geo, MAX_AGENTS); } catch (e) { fail(String(e.message || e)); }

// zero-copy views into linear memory (re-created if memory grows / detaches)
let memBuf = null, agentView, sigView, blockView;
function views() {
  if (memBuf !== W.memory.buffer) {
    memBuf = W.memory.buffer;
    agentView = new Float32Array(memBuf, W.render_ptr(), MAX_AGENTS * 4);
    sigView = new Uint8Array(memBuf, W.signal_ptr(), geo.nx * geo.ny * 2);
    blockView = new Uint8Array(memBuf, W.road_blocked_ptr(), geo.numRoads);
  }
}

// ---------- camera ----------
let cssW = 1, cssH = 1, dpr = 1;
const DEFAULT_CAM = { targetX: geo.worldW * 0.5, targetY: geo.worldH * 0.52, distance: 6200, pitch: 0.56, yaw: 0.42 };
const cam = { ...DEFAULT_CAM };
const LIM = { minDist: 12, maxDist: 30000, minPitch: 0.03, maxPitch: Math.PI / 2 - 1e-4 };
function clampCam() {
  cam.distance = Math.max(LIM.minDist, Math.min(LIM.maxDist, cam.distance));
  cam.pitch = Math.max(LIM.minPitch, Math.min(LIM.maxPitch, cam.pitch));
  const m = 3000;
  cam.targetX = Math.max(-m, Math.min(geo.worldW + m, cam.targetX));
  cam.targetY = Math.max(-m, Math.min(geo.worldH + m, cam.targetY));
}
let autoOrbit = false;
let tween = null;      // {from, to, t0, ms, resolve}
function resize() {
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  cssW = window.innerWidth; cssH = window.innerHeight;
  canvas.width = Math.max(1, Math.round(cssW * dpr));
  canvas.height = Math.max(1, Math.round(cssH * dpr));
}
window.addEventListener('resize', resize);
resize();

/** Ray from CSS pixel through the current camera onto the ground plane (sim x, y) or null. */
function groundAt(sx, sy, c = cam) {
  const M = cameraMatrices(c, cssW / cssH, renderer.fovY);
  const nx = (sx / cssW) * 2 - 1, ny = 1 - (sy / cssH) * 2;
  const un = (x, y, z) => {
    const m = M.invVp;
    const w = m[3] * x + m[7] * y + m[11] * z + m[15];
    return [(m[0] * x + m[4] * y + m[8] * z + m[12]) / w, (m[1] * x + m[5] * y + m[9] * z + m[13]) / w, (m[2] * x + m[6] * y + m[10] * z + m[14]) / w];
  };
  const a = un(nx, ny, -1), b = un(nx, ny, 1);
  const dy = b[1] - a[1];
  if (dy > -1e-6) return null;              // ray does not go down
  const t = -a[1] / dy;
  if (t < 0) return null;
  return { x: a[0] + (b[0] - a[0]) * t, y: a[2] + (b[2] - a[2]) * t };
}
const metresPerPx = (p) => {
  const M = cameraMatrices(cam, cssW / cssH, renderer.fovY);
  const d = Math.hypot(p.x - M.eye[0], M.eye[1], p.y - M.eye[2]);
  return (d * 2 * Math.tan(renderer.fovY / 2)) / cssH;
};
function zoomAt(sx, sy, factor) {
  const before = groundAt(sx, sy);
  cam.distance *= factor;
  clampCam();
  if (before) {
    const after = groundAt(sx, sy);
    if (after) { cam.targetX += before.x - after.x; cam.targetY += before.y - after.y; }
  }
  clampCam();
}
function panBy(x0, y0, x1, y1) {
  const a = groundAt(x0, y0), b = groundAt(x1, y1);
  if (a && b) {
    let dx = a.x - b.x, dy = a.y - b.y;
    const lim = cam.distance * 0.5;          // guard against near-horizon blow-ups
    const l = Math.hypot(dx, dy);
    if (l > lim) { dx *= lim / l; dy *= lim / l; }
    cam.targetX += dx; cam.targetY += dy;
  } else {
    const k = cam.distance / cssH;
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
    const mx = -(x1 - x0) * k, my = -(y1 - y0) * k;
    cam.targetX += mx * cy - my * sy; cam.targetY += -mx * sy - my * cy;
  }
  clampCam();
}
function orbitBy(dx, dy) {
  cam.yaw -= dx * 0.0055;
  cam.pitch += dy * 0.0045;
  clampCam();
}
function resetView() { tween = null; Object.assign(cam, DEFAULT_CAM); }
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
function stepTween(now) {
  if (!tween) return;
  const t = Math.min(1, (now - tween.t0) / tween.ms);
  const e = ease(t);
  const { from, to } = tween;
  cam.targetX = from.targetX + (to.targetX - from.targetX) * e;
  cam.targetY = from.targetY + (to.targetY - from.targetY) * e;
  // zoom in log space so altitude changes feel uniform
  cam.distance = Math.exp(Math.log(from.distance) + (Math.log(to.distance) - Math.log(from.distance)) * e);
  cam.pitch = from.pitch + (to.pitch - from.pitch) * e;
  cam.yaw = from.yaw + (to.yaw - from.yaw) * e;
  if (t >= 1) { const r = tween.resolve; tween = null; r({ ...cam }); }
}

// ---------- roads ----------
function roadGeom(r) {
  // centre + half extents of the drivable part of road r
  const { nx, numH, margin, dx, dy, boxHalf, roadHalf } = geo;
  if (r < numH) {
    const j = Math.floor(r / (nx - 1)), i = r % (nx - 1);
    return { cx: margin + (i + 0.5) * dx, cy: margin + j * dy, hx: dx / 2 - boxHalf, hy: roadHalf, horiz: true };
  }
  const rv = r - numH, j = Math.floor(rv / nx), i = rv % nx;
  return { cx: margin + i * dx, cy: margin + (j + 0.5) * dy, hx: roadHalf, hy: dy / 2 - boxHalf, horiz: false };
}
const roadAtWorld = (wx, wy, tol = geo.roadHalf + 3) => W.road_at(wx, wy, tol);
function roadAtScreen(sx, sy) {
  const p = groundAt(sx, sy);
  if (!p) return -1;
  return W.road_at(p.x, p.y, Math.max(geo.roadHalf + 2, geo.roadHalf + 5 * metresPerPx(p)));
}

// ---------- input ----------
let drag = null;       // {mode:'pan'|'orbit'|'paint'|'touch', ...}
let hoverRoad = -1;
const touches = new Map();
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId);
  tween = null;
  if (e.pointerType === 'touch') {
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: performance.now() });
    drag = { mode: 'touch' };
    return;
  }
  if (e.button === 1 || e.button === 2 || (e.button === 0 && e.shiftKey)) {
    drag = { mode: 'pan', lx: e.clientX, ly: e.clientY };
    canvas.classList.add('panning');
    e.preventDefault();
    return;
  }
  if (e.button !== 0) return;
  const r = roadAtScreen(e.clientX, e.clientY);
  if (r < 0) {
    drag = { mode: 'orbit', lx: e.clientX, ly: e.clientY };
    canvas.classList.add('panning');
    return;
  }
  const on = W.is_road_blocked(r) === 0;      // first road decides add vs remove
  W.set_road_blocked(r, on ? 1 : 0);
  drag = { mode: 'paint', on, seen: new Set([r]) };
});
canvas.addEventListener('pointermove', (e) => {
  if (e.pointerType === 'touch') {
    const t = touches.get(e.pointerId);
    if (!t) return;
    const pts = [...touches.values()];
    if (touches.size === 1) {
      panBy(t.x, t.y, e.clientX, e.clientY);
    } else if (touches.size >= 2) {
      const other = pts.find((p) => p !== t);
      const d0 = Math.hypot(t.x - other.x, t.y - other.y), d1 = Math.hypot(e.clientX - other.x, e.clientY - other.y);
      const a0 = Math.atan2(t.y - other.y, t.x - other.x), a1 = Math.atan2(e.clientY - other.y, e.clientX - other.x);
      const mx = (e.clientX + other.x) / 2, my = (e.clientY + other.y) / 2;
      if (d1 > 1 && d0 > 1) zoomAt(mx, my, d0 / d1);
      let da = a1 - a0; if (da > Math.PI) da -= 2 * Math.PI; if (da < -Math.PI) da += 2 * Math.PI;
      cam.yaw += da;
      cam.pitch += (e.clientY - t.y) * 0.5 * 0.006;   // two-finger vertical drag tilts
      clampCam();
    }
    t.x = e.clientX; t.y = e.clientY;
    return;
  }
  if (!drag) { hoverRoad = roadAtScreen(e.clientX, e.clientY); return; }
  if (drag.mode === 'pan') {
    panBy(drag.lx, drag.ly, e.clientX, e.clientY);
    drag.lx = e.clientX; drag.ly = e.clientY;
  } else if (drag.mode === 'orbit') {
    orbitBy(e.clientX - drag.lx, e.clientY - drag.ly);
    drag.lx = e.clientX; drag.ly = e.clientY;
  } else if (drag.mode === 'paint') {
    const r = roadAtScreen(e.clientX, e.clientY);
    hoverRoad = r;
    if (r >= 0 && !drag.seen.has(r)) { drag.seen.add(r); W.set_road_blocked(r, drag.on ? 1 : 0); }
  }
});
const endPointer = (e) => {
  if (e.pointerType === 'touch') {
    const t = touches.get(e.pointerId);
    if (t && touches.size === 1 && e.type === 'pointerup') {
      const moved = Math.hypot(t.x - t.x0, t.y - t.y0);
      if (moved < 10 && performance.now() - t.t0 < 400) {      // tap -> toggle roadblock
        const r = roadAtScreen(t.x, t.y);
        if (r >= 0) W.toggle_road(r);
      }
    }
    touches.delete(e.pointerId);
    if (!touches.size) drag = null;
    return;
  }
  drag = null; canvas.classList.remove('panning');
};
canvas.addEventListener('pointerup', endPointer);
canvas.addEventListener('pointercancel', endPointer);
canvas.addEventListener('pointerleave', () => { hoverRoad = -1; });
canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  tween = null;
  const px = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaMode === 2 ? e.deltaY * cssH : e.deltaY;
  zoomAt(e.clientX, e.clientY, Math.exp(px * 0.0014));
}, { passive: false });
window.addEventListener('keydown', (e) => {
  if (e.key === 'f' || e.key === 'F' || e.key === '0') resetView();
  else if (e.key === 'o' || e.key === 'O') api.setOrbit(!autoOrbit);
  else if (e.key === '+' || e.key === '=') zoomAt(cssW / 2, cssH / 2, 0.8);
  else if (e.key === '-') zoomAt(cssW / 2, cssH / 2, 1.25);
});

// ---------- toolbar ----------
let signalMode = 'normal';
let benchRunning = false;
function syncButtons() {
  const n = W.agent_count();
  for (const b of $('g-count').children) b.classList.toggle('on', Math.abs(+b.dataset.n - n) < 1);
  for (const b of $('g-mode').children) b.classList.toggle('on', b.dataset.m === signalMode);
  $('b-orbit').classList.toggle('on', autoOrbit);
  for (const b of document.querySelectorAll('#bar button')) b.disabled = benchRunning;
  overlayDirty = true;
}
$('g-count').addEventListener('click', (e) => { const n = e.target.dataset?.n; if (n) api.setAgentCount(+n); });
$('g-mode').addEventListener('click', (e) => { const m = e.target.dataset?.m; if (m) api.setSignalMode(m); });
$('b-clear').addEventListener('click', () => api.clearRoadblocks());
$('b-orbit').addEventListener('click', () => api.setOrbit(!autoOrbit));
$('b-reset').addEventListener('click', () => { api.flyTo(DEFAULT_CAM, 1400); });

// ---------- metrics ----------
const stepHist = [], frameHist = [], renderHist = [];
const pushHist = (arr, v, max = 60) => { arr.push(v); if (arr.length > max) arr.shift(); };
const mean = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
const p95 = (a) => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(s.length * 0.95))]; };
let fps = 0;

function metrics() {
  return {
    agents: W.agent_count(),
    fps: +fps.toFixed(1),
    wasmStepMs: +mean(stepHist).toFixed(3),
    renderMs: +mean(renderHist).toFixed(3),
    avgSpeed: +(W.stat_avg_speed() * 3.6).toFixed(2),       // km/h
    avgSpeedMps: +W.stat_avg_speed().toFixed(3),
    gridlockPct: +(W.stat_stopped_frac() * 100).toFixed(2),  // % of agents below 1 m/s
    roadblocks: W.roadblock_count(),
    wasmBytes,
    signalMode,
    simTime: +W.sim_time().toFixed(1),
    drawCalls: renderer.stats.drawCalls,
    buildings: renderer.nBld,
  };
}

const el = {
  agents: $('m-agents'), fps: $('m-fps'), step: $('m-step'),
  grid: $('m-grid'), blocks: $('m-blocks'), size: $('m-size'), gbar: $('gbar'),
};
el.size.textContent = (wasmBytes / 1024).toFixed(1) + ' KB';
function updateHud() {
  const m = metrics();
  el.agents.textContent = m.agents.toLocaleString('en-US');
  el.fps.textContent = m.fps.toFixed(0);
  el.fps.className = 'v ' + (m.fps >= 50 ? 'good' : m.fps >= 30 ? 'warn' : 'bad');
  el.step.textContent = m.wasmStepMs.toFixed(2) + ' ms';
  el.step.className = 'v ' + (m.wasmStepMs < 8 ? 'good' : m.wasmStepMs < 16 ? 'warn' : 'bad');
  el.grid.textContent = m.gridlockPct.toFixed(1) + ' %';
  el.grid.className = 'v ' + (m.gridlockPct < 25 ? 'good' : m.gridlockPct < 55 ? 'warn' : 'bad');
  el.gbar.style.width = Math.min(100, m.gridlockPct).toFixed(1) + '%';
  el.blocks.textContent = m.roadblocks;
  el.blocks.className = 'v ' + (m.roadblocks ? 'bad' : '');
  overlayDirty = true;
}

// ---------- sprites: signals, beacons, roadblocks, hover ----------
const SIG_COL = [[1.0, 0.05, 0.07], [1.0, 0.50, 0.04], [0.10, 1.0, 0.42]];
function buildSprites(time) {
  const d = renderer.sprData, bar = renderer.barData;
  let k = 0, nb = 0;
  const MAX = renderer.MAX_SPR;
  const put = (x, y, z, size, c, inten, kind, minPx, e1 = 0, e2 = 0) => {
    if (k >= MAX) return;
    const o = k * 12;
    d[o] = x; d[o + 1] = y; d[o + 2] = z; d[o + 3] = size;
    d[o + 4] = c[0]; d[o + 5] = c[1]; d[o + 6] = c[2]; d[o + 7] = inten;
    d[o + 8] = kind; d[o + 9] = minPx; d[o + 10] = e1; d[o + 11] = e2;
    k++;
  };
  const { nx, ny, margin, dx, dy, boxHalf: B, roadHalf: RH, median: M } = geo;
  const mid = (M + RH) / 2, halfLanes = (RH - M) / 2;
  // roadblocks: two barriers across the road, ground ring, light pillar, halo
  const pulse = 0.5 + 0.5 * Math.sin(time * 5.5);
  const marks = [];
  for (let r = 0; r < geo.numRoads; r++) {
    if (!blockView[r]) continue;
    const g = roadGeom(r);
    const hd = g.horiz ? Math.PI / 2 : 0;
    for (const off of [-2.4, 2.4]) {
      if (nb >= 2048) break;
      bar[nb * 4] = g.cx + (g.horiz ? off : 0); bar[nb * 4 + 1] = g.cy + (g.horiz ? 0 : off);
      bar[nb * 4 + 2] = 0; bar[nb * 4 + 3] = hd; nb++;
    }
    put(g.cx, 0.3, g.cy, 22 + 14 * pulse, [1.0, 0.22, 0.0], 0.9 + 0.8 * pulse, 1, 20 + 12 * pulse);
    put(g.cx, 0.0, g.cy, 2.2, [1.0, 0.10, 0.0], 0.7, 2, 3.0, 160 + 60 * pulse);
    put(g.cx, 3.0, g.cy, 5.0, [1.0, 0.18, 0.0], 0.6 + 0.6 * pulse, 0, 6);
    marks.push(g);
  }
  // signal heads: glowing halo on the pole + coloured light pool on the stop line
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const node = j * nx + i, x = margin + i * dx, y = margin + j * dy;
    const ew = SIG_COL[sigView[node * 2]], ns = SIG_COL[sigView[node * 2 + 1]];
    if (i > 0) {      // eastbound approach (from the west), lanes on the south half
      put(x - B, 5.5, y + RH + 1.5, 0.9, ew, 6, 0, 2.2);
      put(x - B - 1.5, 0.05, y + mid, 0, ew, 0.35, 4, 0, 2.5, halfLanes + 0.5);
    }
    if (i + 1 < nx) { // westbound approach (from the east), north half
      put(x + B, 5.5, y - RH - 1.5, 0.9, ew, 6, 0, 2.2);
      put(x + B + 1.5, 0.05, y - mid, 0, ew, 0.35, 4, 0, 2.5, halfLanes + 0.5);
    }
    if (j > 0) {      // southbound approach (from the north), west half
      put(x - RH - 1.5, 5.5, y - B, 0.9, ns, 6, 0, 2.2);
      put(x - mid, 0.05, y - B - 1.5, 0, ns, 0.35, 4, 0, halfLanes + 0.5, 2.5);
    }
    if (j + 1 < ny) { // northbound approach (from the south), east half
      put(x + RH + 1.5, 5.5, y + B, 0.9, ns, 6, 0, 2.2);
      put(x + mid, 0.05, y + B + 1.5, 0, ns, 0.35, 4, 0, halfLanes + 0.5, 2.5);
    }
  }
  // blinking red aviation beacons on tall roofs
  for (const [bx, by, bz, ph, rate] of renderer.beacons) {
    const p = (time * rate + ph) % 1.6;
    const on = Math.max(0, 1 - Math.abs(p - 0.25) / 0.25);
    if (on <= 0.02) continue;
    put(bx, by, bz, 1.4, [1.0, 0.04, 0.05], 9 * on, 0, 2.6);
  }
  if (hoverRoad >= 0 && (!drag || drag.mode === 'paint')) {
    const g = roadGeom(hoverRoad);
    put(g.cx, 0.1, g.cy, 0, blockView[hoverRoad] ? [1, 0.35, 0.3] : [0.25, 0.94, 1], 0.9, 3, 0, g.hx + 1, g.hy + 1);
  }
  // x-ray altitude markers (must be last): pulsing ring + hot core visible through the skyline
  const k0 = k;
  for (const g of marks) {
    put(g.cx, 0.5, g.cy, 30, [1.0, 0.25, 0.0], 1.1 + 0.9 * pulse, 1, 15 + 9 * pulse);
    put(g.cx, 1.0, g.cy, 6, [1.0, 0.12, 0.0], 1.0 + 0.6 * pulse, 0, 6);
  }
  return [k, nb, k - k0];
}

// ---------- capture (WebGL frame + Canvas2D HUD -> MediaRecorder) ----------
let cap = null;       // {canvas, ctx, rec, chunks, frames, t0, stopped}
let overlayDirty = true, overlayList = [], overlayAt = 0;
function parseShadow(s) {
  if (!s || s === 'none') return null;
  const m = s.match(/(rgba?\([^)]*\))\s+(-?[\d.]+)px\s+(-?[\d.]+)px\s+([\d.]+)px/);
  return m ? { color: m[1], blur: +m[4] } : null;
}
function radius(cs) { return parseFloat(cs.borderTopLeftRadius) || 0; }
/** Snapshot the DOM HUD + control bar into a display list (rebuilt when the HUD changes). */
function buildOverlay() {
  const list = [];
  for (const panel of document.querySelectorAll('.glass')) {
    if (panel.offsetParent === null && getComputedStyle(panel).position !== 'fixed') continue;
    const pcs = getComputedStyle(panel);
    if (pcs.display === 'none' || pcs.visibility === 'hidden') continue;
    const r = panel.getBoundingClientRect();
    list.push({ t: 'panel', r, rad: radius(pcs), bg: pcs.backgroundColor, border: pcs.borderTopColor });
    // boxes with their own background (button groups, active buttons, badges, bars)
    for (const elx of panel.querySelectorAll('*')) {
      const cs = getComputedStyle(elx);
      const bg = cs.backgroundColor;
      const hasBg = bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent';
      const grad = cs.backgroundImage && cs.backgroundImage !== 'none';
      if (hasBg || grad) {
        const er = elx.getBoundingClientRect();
        if (er.width > 0 && er.height > 0) {
          list.push({ t: 'box', r: er, rad: radius(cs), bg: hasBg ? bg : null, grad: grad ? cs.backgroundImage : null,
            border: cs.borderTopWidth !== '0px' ? cs.borderTopColor : null, shadow: cs.boxShadow, opacity: +cs.opacity });
        }
      }
    }
    // every text node, positioned exactly where the browser laid it out
    const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const text = n.textContent.replace(/\s+/g, ' ');
      if (!text.trim()) continue;
      const lead = /^\s/.test(text) && n.previousSibling ? ' ' : '';
      range.selectNodeContents(n);
      const tr = range.getBoundingClientRect();
      if (!tr.width) continue;
      const cs = getComputedStyle(n.parentElement);
      list.push({ t: 'text', r: tr, text: lead + text.trim(), font: `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`,
        color: cs.color, ls: cs.letterSpacing === 'normal' ? '0px' : cs.letterSpacing, shadow: parseShadow(cs.textShadow),
        opacity: +getComputedStyle(n.parentElement.closest('button') || n.parentElement).opacity, upper: cs.textTransform === 'uppercase' });
    }
  }
  return list;
}
function rrect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h);
}
/** Per-frame glass backdrop: the scene behind each panel through a GPU blur filter
 *  (stands in for CSS backdrop-filter). */
function drawBackdrops(ctx, src, s) {
  for (const it of overlayList) {
    if (it.t !== 'panel') continue;
    const { r } = it;
    const x = r.left * s, y = r.top * s, w = r.width * s, h = r.height * s;
    ctx.save();
    rrect(ctx, x, y, w, h, it.rad * s); ctx.clip();
    ctx.filter = `blur(${(10 * s).toFixed(1)}px) saturate(130%)`;
    ctx.drawImage(src, x, y, w, h, x, y, w, h);
    ctx.restore();
  }
}
/** Static HUD layer (tint, borders, buttons, text) - re-rendered only when the HUD changes. */
function drawOverlay(ctx, s) {
  for (const it of overlayList) {
    const { r } = it;
    const x = r.left * s, y = r.top * s, w = r.width * s, h = r.height * s;
    if (it.t === 'panel') {
      ctx.save();
      ctx.shadowColor = 'rgba(0,0,0,0.45)'; ctx.shadowBlur = 30 * s; ctx.shadowOffsetY = 8 * s;
      rrect(ctx, x, y, w, h, it.rad * s); ctx.fillStyle = it.bg; ctx.fill();
      ctx.restore();
      rrect(ctx, x + 0.5, y + 0.5, w - 1, h - 1, it.rad * s);
      ctx.strokeStyle = it.border; ctx.lineWidth = 1 * s; ctx.stroke();
    } else if (it.t === 'box') {
      ctx.save();
      ctx.globalAlpha = it.opacity;
      rrect(ctx, x, y, w, h, it.rad * s);
      if (it.grad) {
        const stops = [...it.grad.matchAll(/(rgba?\([^)]*\)|#[0-9a-f]{3,8})\s*([\d.]+%)?/gi)];
        const g = ctx.createLinearGradient(x, 0, x + w, 0);
        stops.forEach((m, i) => g.addColorStop(m[2] ? parseFloat(m[2]) / 100 : i / Math.max(1, stops.length - 1), m[1]));
        ctx.fillStyle = g;
      } else ctx.fillStyle = it.bg;
      const sh = it.shadow && it.shadow.match(/(rgba?\([^)]*\))\s+0px\s+0px\s+([\d.]+)px(?!\s+[\d.]+px\s+(rgba|inset))/);
      if (sh && !/inset/.test(it.shadow.split(',').slice(-4).join(','))) { ctx.shadowColor = sh[1]; ctx.shadowBlur = +sh[2] * s; }
      ctx.fill();
      ctx.shadowBlur = 0;
      const inset = it.shadow && it.shadow.match(/inset\s+0px\s+0px\s+0px\s+1px\s+(rgba?\([^)]*\))|(rgba?\([^)]*\))\s+0px\s+0px\s+0px\s+1px\s+inset/);
      if (inset) { rrect(ctx, x + 0.5 * s, y + 0.5 * s, w - s, h - s, it.rad * s); ctx.strokeStyle = inset[1] || inset[2]; ctx.lineWidth = s; ctx.stroke(); }
      if (it.border) { rrect(ctx, x + 0.5, y + 0.5, w - 1, h - 1, it.rad * s); ctx.strokeStyle = it.border; ctx.lineWidth = s; ctx.stroke(); }
      ctx.restore();
    } else {
      ctx.save();
      ctx.globalAlpha = it.opacity;
      ctx.font = it.font.replace(/([\d.]+)px/, (_, v) => `${(+v * s).toFixed(2)}px`);
      if ('letterSpacing' in ctx) ctx.letterSpacing = `${parseFloat(it.ls) * s}px`;
      ctx.fillStyle = it.color;
      ctx.textBaseline = 'middle';
      if (it.shadow) { ctx.shadowColor = it.shadow.color; ctx.shadowBlur = it.shadow.blur * s; }
      ctx.fillText(it.upper ? it.text.toUpperCase() : it.text, x, y + h / 2 + 0.5 * s);
      ctx.restore();
    }
  }
}
function captureFrame(now) {
  if (!cap || cap.stopped) return;
  const { ctx } = cap;
  if (cap.canvas.width !== canvas.width || cap.canvas.height !== canvas.height) {
    cap.canvas.width = canvas.width; cap.canvas.height = canvas.height; overlayDirty = true;
  }
  if (overlayDirty || now - overlayAt > 500) { overlayList = buildOverlay(); overlayDirty = false; overlayAt = now; }
  const sc = canvas.width / cssW;
  if (!cap.layer) { cap.layer = document.createElement('canvas'); cap.layerCtx = cap.layer.getContext('2d'); cap.layerAt = -1; }
  if (cap.layerAt !== overlayAt || cap.layer.width !== canvas.width || cap.layer.height !== canvas.height) {
    cap.layer.width = canvas.width; cap.layer.height = canvas.height;
    cap.layerCtx.clearRect(0, 0, cap.layer.width, cap.layer.height);
    drawOverlay(cap.layerCtx, sc);
    cap.layerAt = overlayAt;
  }
  ctx.drawImage(canvas, 0, 0);
  drawBackdrops(ctx, cap.canvas, sc);
  ctx.drawImage(cap.layer, 0, 0);
  cap.frames++;
}

// ---------- frame loop ----------
let lastTs = 0, frameNo = 0, lastHud = 0, fpsFrames = 0, fpsT0 = 0;
const frameHooks = [];
function frame(ts) {
  const dtReal = lastTs ? Math.min(ts - lastTs, 100) : 16.7;
  lastTs = ts;
  views();
  const t0 = performance.now();
  W.step(Math.min(dtReal / 1000, 0.05) * SIM_SPEED);
  const t1 = performance.now();
  views(); // memory could only grow inside wasm; re-check before reading
  stepTween(ts);
  if (autoOrbit && !drag && !tween) cam.yaw += dtReal * 0.000045;
  const n = W.agent_count();
  const [nS, nB, nX] = buildSprites(ts / 1000);
  renderer.draw(cam, canvas.width, canvas.height, agentView, n, nS, nB, ts / 1000, nX);
  captureFrame(ts);
  const t2 = performance.now();
  const stepMs = t1 - t0, renderMs = t2 - t1;
  pushHist(stepHist, stepMs); pushHist(renderHist, renderMs); pushHist(frameHist, dtReal);
  fpsFrames++;
  if (ts - fpsT0 >= 500) { fps = (fpsFrames * 1000) / (ts - fpsT0); fpsFrames = 0; fpsT0 = ts; }
  if (ts - lastHud > 250) { updateHud(); lastHud = ts; }
  for (const h of frameHooks.splice(0)) h({ ts, stepMs, renderMs, n });
  frameNo++;
  if (frameNo === 1) { window.__SIM_READY__ = true; syncButtons(); }
  requestAnimationFrame(frame);
}
const nextFrame = () => new Promise((res) => frameHooks.push(res));

function toBase64(buf) {
  const bytes = new Uint8Array(buf);
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

// ---------- automation API ----------
const api = {
  getMetrics: metrics,
  setAgentCount(n) {
    n = Math.max(0, Math.min(MAX_AGENTS, Math.round(+n)));
    const got = W.set_agent_count(n);
    syncButtons();
    return got;
  },
  setSignalMode(mode) {
    const m = String(mode).toLowerCase().replace(/[\s_-]/g, '');
    const idx = MODES.indexOf(m);
    if (idx < 0) throw new Error(`unknown signal mode "${mode}" (use ${MODES.join('|')})`);
    W.set_signal_mode(idx);
    signalMode = m;
    syncButtons();
    return m;
  },
  /** Road between grid node (gridX, gridY) and its neighbour in direction dir
   *  ("E"|"S"|"W"|"N" or 0..3). Blocks both travel directions. Returns road id or -1. */
  addRoadblock(gridX, gridY, dir = 'E') {
    const d = typeof dir === 'number' ? dir : DIRS[dir];
    if (d === undefined) throw new Error('dir must be E|S|W|N');
    const r = W.road_id_at(gridX | 0, gridY | 0, d);
    if (r >= 0) W.set_road_blocked(r, 1);
    return r;
  },
  removeRoadblock(gridX, gridY, dir = 'E') {
    const d = typeof dir === 'number' ? dir : DIRS[dir];
    const r = W.road_id_at(gridX | 0, gridY | 0, d);
    if (r >= 0) W.set_road_blocked(r, 0);
    return r;
  },
  /** Block the road nearest to world point (metres). Returns road id or -1 (not on a road). */
  addRoadblockAtWorld(wx, wy) {
    const r = roadAtWorld(+wx, +wy);
    if (r >= 0) W.set_road_blocked(r, 1);
    return r;
  },
  toggleRoadblockAtWorld(wx, wy) {
    const r = roadAtWorld(+wx, +wy);
    if (r >= 0) W.toggle_road(r);
    return r;
  },
  clearRoadblocks() { W.clear_roadblocks(); return 0; },
  /** 3D orbit camera. targetX/targetY: ground point (world metres), distance (m), pitch (0 = horizontal,
   *  PI/2 = straight down), yaw (radians). Omitted fields keep their value. */
  setCamera3D(c = {}) {
    tween = null;
    for (const k of ['targetX', 'targetY', 'distance', 'pitch', 'yaw']) if (Number.isFinite(+c[k]) && c[k] !== null && c[k] !== undefined) cam[k] = +c[k];
    clampCam();
    return api.getCamera3D();
  },
  getCamera3D() { return { ...cam }; },
  /** Smoothly tween the camera (eased, inside the render loop). Resolves with the final camera. */
  flyTo(c = {}, ms = 2000) {
    const to = { ...cam };
    for (const k of ['targetX', 'targetY', 'distance', 'pitch', 'yaw']) if (Number.isFinite(+c[k]) && c[k] !== null && c[k] !== undefined) to[k] = +c[k];
    to.distance = Math.max(LIM.minDist, Math.min(LIM.maxDist, to.distance));
    to.pitch = Math.max(LIM.minPitch, Math.min(LIM.maxPitch, to.pitch));
    if (tween) tween.resolve({ ...cam, interrupted: true });
    return new Promise((resolve) => { tween = { from: { ...cam }, to, t0: performance.now(), ms: Math.max(1, +ms || 1), resolve }; });
  },
  setOrbit(on = true) { autoOrbit = !!on; syncButtons(); return autoOrbit; },
  // legacy 2D-style camera: centre point + zoom (CSS px per metre at the target), mapped to the orbit camera
  setCamera(x, y, zoom) {
    if (Number.isFinite(+x)) cam.targetX = +x;
    if (Number.isFinite(+y)) cam.targetY = +y;
    if (Number.isFinite(+zoom) && +zoom > 0) cam.distance = cssH / (2 * Math.tan(renderer.fovY / 2) * +zoom);
    clampCam();
    return api.getCamera();
  },
  getCamera() {
    return { x: cam.targetX, y: cam.targetY, zoom: cssH / (2 * Math.tan(renderer.fovY / 2) * cam.distance), ...cam };
  },
  resetView() { resetView(); return api.getCamera3D(); },
  getWorldSize() {
    return { width: geo.worldW, height: geo.worldH, gridW: geo.nx, gridH: geo.ny, blockW: geo.dx, blockH: geo.dy,
      margin: geo.margin, lanesPerDirection: geo.lanes, units: 'metres' };
  },
  /** World coordinates of grid intersection (gridX, gridY). */
  gridToWorld(gx, gy) { return { x: geo.margin + gx * geo.dx, y: geo.margin + gy * geo.dy }; },
  /** World point under a CSS pixel (ground-plane raycast) or null. */
  screenToWorld(sx, sy) { return groundAt(sx, sy); },
  setBloom(on = true) { renderer.bloomOn = !!on; return renderer.bloomOn; },
  async runBenchmark({ sizes = [10000, 50000, 100000, 200000], frames = 120, warmup = 20 } = {}) {
    if (benchRunning) throw new Error('benchmark already running');
    benchRunning = true; syncButtons();
    const prev = W.agent_count();
    const results = [];
    try {
      for (const n of sizes) {
        api.setAgentCount(n);
        for (let i = 0; i < warmup; i++) await nextFrame();
        const steps = [], renders = [], stamps = [];
        for (let i = 0; i < frames; i++) {
          const f = await nextFrame();
          steps.push(f.stepMs); renders.push(f.renderMs); stamps.push(f.ts);
        }
        const intervals = stamps.slice(1).map((t, i) => t - stamps[i]);
        const r3 = (v) => +v.toFixed(3);
        results.push({
          agents: W.agent_count(), frames,
          stepAvgMs: r3(mean(steps)), stepP95Ms: r3(p95(steps)),
          renderAvgMs: r3(mean(renders)),
          fps: +(1000 / mean(intervals)).toFixed(1), frameP95Ms: r3(p95(intervals)),
          avgSpeedKmh: +(W.stat_avg_speed() * 3.6).toFixed(1), gridlockPct: +(W.stat_stopped_frac() * 100).toFixed(1),
        });
      }
    } finally {
      api.setAgentCount(prev);
      benchRunning = false; syncButtons();
    }
    return { wasmBytes, userAgent: navigator.userAgent, devicePixelRatio: dpr, renderer: '3d+bloom', bloom: renderer.bloomOn,
      msaa: renderer.samples, hdr: renderer.hdr, drawCalls: renderer.stats.drawCalls, buildings: renderer.nBld,
      canvas: [canvas.width, canvas.height], restoredAgents: W.agent_count(), results };
  },
  /** Record the live app (WebGL frame + HUD drawn with Canvas2D) as webm via MediaRecorder. */
  startCapture({ fps: cfps = 60, bitsPerSecond = 24e6, mimeType: forceType = null } = {}) {
    if (cap && !cap.stopped) throw new Error('capture already running');
    const c2 = document.createElement('canvas');
    c2.width = canvas.width; c2.height = canvas.height;
    const ctx = c2.getContext('2d', { alpha: false });
    const stream = c2.captureStream(cfps);
    const types = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'];
    const mimeType = forceType || types.find((t) => window.MediaRecorder && MediaRecorder.isTypeSupported(t));
    if (!mimeType) throw new Error('MediaRecorder webm not supported');
    const rec = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: bitsPerSecond });
    const chunks = [];
    rec.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
    overlayDirty = true;
    cap = { canvas: c2, ctx, rec, chunks, frames: 0, t0: performance.now(), t1: 0, stopped: false, mimeType, stream };
    rec.start(500);
    return { width: c2.width, height: c2.height, fps: cfps, mimeType, bitsPerSecond };
  },
  stopCapture() {
    if (!cap || cap.stopped) return Promise.reject(new Error('no capture running'));
    const c = cap;
    return new Promise((resolve, reject) => {
      c.rec.onstop = async () => {
        try {
          const blob = new Blob(c.chunks, { type: c.mimeType });
          c.stream.getTracks().forEach((t) => t.stop());
          resolve(toBase64(await blob.arrayBuffer()));
        } catch (e) { reject(e); }
      };
      c.rec.onerror = (e) => reject(e.error || e);
      c.stopped = true;
      c.t1 = performance.now();
      c.rec.stop();
    });
  },
  getCaptureStats() {
    if (!cap) return { frames: 0, seconds: 0, avgFps: 0 };
    const seconds = ((cap.stopped ? cap.t1 : performance.now()) - cap.t0) / 1000;
    return { frames: cap.frames, seconds: +seconds.toFixed(3), avgFps: +(cap.frames / Math.max(seconds, 1e-6)).toFixed(2),
      recording: !cap.stopped, mimeType: cap.mimeType, width: cap.canvas.width, height: cap.canvas.height };
  },
};
Object.defineProperty(api, '_renderer', { value: renderer, enumerable: false });
window.__SIM__ = api;
requestAnimationFrame(frame);
