// App shell: loads city.wasm (no bindings, plain exports), drives the frame loop,
// input, HUD and the window.__SIM__ automation API.
import { Renderer } from './render.js';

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

const gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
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
const renderer = new Renderer(gl, geo, MAX_AGENTS);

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
const cam = { x: geo.worldW / 2, y: geo.worldH / 2, zoom: 0.1 };
const fitZoom = () => Math.min(cssW / geo.worldW, (cssH - 40) / geo.worldH) * 0.97;
const minZoom = () => fitZoom() * 0.35;
const MAX_ZOOM = 60;
function resetView() { cam.x = geo.worldW / 2; cam.y = geo.worldH / 2 - 10 / fitZoom(); cam.zoom = fitZoom(); }
function resize() {
  dpr = Math.min(window.devicePixelRatio || 1, 3);
  cssW = window.innerWidth; cssH = window.innerHeight;
  canvas.width = Math.max(1, Math.round(cssW * dpr));
  canvas.height = Math.max(1, Math.round(cssH * dpr));
  cam.zoom = Math.max(minZoom(), Math.min(MAX_ZOOM, cam.zoom));
}
window.addEventListener('resize', resize);
resize();
resetView();
const screenToWorld = (sx, sy) => [cam.x + (sx - cssW / 2) / cam.zoom, cam.y + (sy - cssH / 2) / cam.zoom];
function zoomAt(sx, sy, factor) {
  const [wx, wy] = screenToWorld(sx, sy);
  cam.zoom = Math.max(minZoom(), Math.min(MAX_ZOOM, cam.zoom * factor));
  cam.x = wx - (sx - cssW / 2) / cam.zoom;
  cam.y = wy - (sy - cssH / 2) / cam.zoom;
}

// ---------- roads ----------
function roadGeom(r) {
  // returns centre + half extents of the drivable part of road r
  const { nx, numH, margin, dx, dy, boxHalf, roadHalf } = geo;
  if (r < numH) {
    const j = Math.floor(r / (nx - 1)), i = r % (nx - 1);
    return { cx: margin + (i + 0.5) * dx, cy: margin + j * dy, hx: dx / 2 - boxHalf, hy: roadHalf, horiz: true };
  }
  const rv = r - numH, j = Math.floor(rv / nx), i = rv % nx;
  return { cx: margin + i * dx, cy: margin + (j + 0.5) * dy, hx: roadHalf, hy: dy / 2 - boxHalf, horiz: false };
}
const pickTol = () => Math.max(geo.roadHalf + 3, 9 / cam.zoom);
const roadAtWorld = (wx, wy, tol = geo.roadHalf + 3) => W.road_at(wx, wy, tol);

// ---------- input ----------
let drag = null;       // {mode:'pan'|'paint', ...}
let hoverRoad = -1;
canvas.addEventListener('contextmenu', (e) => e.preventDefault());
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId);
  if (e.button === 1 || e.button === 2 || (e.button === 0 && e.shiftKey)) {
    drag = { mode: 'pan', lx: e.clientX, ly: e.clientY };
    canvas.classList.add('panning');
    e.preventDefault();
    return;
  }
  if (e.button !== 0) return;
  const [wx, wy] = screenToWorld(e.clientX, e.clientY);
  const r = W.road_at(wx, wy, pickTol());
  if (r < 0) {
    // started on a city block: plain left-drag pans
    drag = { mode: 'pan', lx: e.clientX, ly: e.clientY };
    canvas.classList.add('panning');
    return;
  }
  const on = W.is_road_blocked(r) === 0;      // first road decides add vs remove
  W.set_road_blocked(r, on ? 1 : 0);
  drag = { mode: 'paint', on, seen: new Set([r]) };
});
canvas.addEventListener('pointermove', (e) => {
  const [wx, wy] = screenToWorld(e.clientX, e.clientY);
  if (!drag) { hoverRoad = W.road_at(wx, wy, pickTol()); return; }
  if (drag.mode === 'pan') {
    cam.x -= (e.clientX - drag.lx) / cam.zoom;
    cam.y -= (e.clientY - drag.ly) / cam.zoom;
    drag.lx = e.clientX; drag.ly = e.clientY;
  } else {
    const r = W.road_at(wx, wy, pickTol());
    hoverRoad = r;
    if (r >= 0 && !drag.seen.has(r)) { drag.seen.add(r); W.set_road_blocked(r, drag.on ? 1 : 0); }
  }
});
const endDrag = () => { drag = null; canvas.classList.remove('panning'); };
canvas.addEventListener('pointerup', endDrag);
canvas.addEventListener('pointercancel', endDrag);
canvas.addEventListener('pointerleave', () => { hoverRoad = -1; });
canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  const px = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaMode === 2 ? e.deltaY * cssH : e.deltaY;
  zoomAt(e.clientX, e.clientY, Math.exp(-px * 0.0016));
}, { passive: false });
window.addEventListener('keydown', (e) => {
  if (e.key === 'f' || e.key === 'F' || e.key === '0') resetView();
  else if (e.key === '+' || e.key === '=') zoomAt(cssW / 2, cssH / 2, 1.25);
  else if (e.key === '-') zoomAt(cssW / 2, cssH / 2, 0.8);
});

// ---------- toolbar ----------
let signalMode = 'normal';
let benchRunning = false;
function syncButtons() {
  const n = W.agent_count();
  for (const b of $('g-count').children) b.classList.toggle('on', Math.abs(+b.dataset.n - n) < 1);
  for (const b of $('g-mode').children) b.classList.toggle('on', b.dataset.m === signalMode);
  for (const b of document.querySelectorAll('#bar button')) b.disabled = benchRunning;
}
$('g-count').addEventListener('click', (e) => { const n = e.target.dataset?.n; if (n) api.setAgentCount(+n); });
$('g-mode').addEventListener('click', (e) => { const m = e.target.dataset?.m; if (m) api.setSignalMode(m); });
$('b-clear').addEventListener('click', () => api.clearRoadblocks());
$('b-view').addEventListener('click', () => resetView());

// ---------- metrics ----------
const stepHist = [], frameHist = [], renderHist = [];
const pushHist = (arr, v, max = 60) => { arr.push(v); if (arr.length > max) arr.shift(); };
const mean = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
const p95 = (a) => { if (!a.length) return 0; const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(s.length * 0.95))]; };
let fps = 0;
const speedSpark = [];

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
  };
}

const el = {
  agents: $('m-agents'), fps: $('m-fps'), step: $('m-step'), speed: $('m-speed'),
  grid: $('m-grid'), blocks: $('m-blocks'), size: $('m-size'), mode: $('m-mode'),
};
el.size.textContent = (wasmBytes / 1024).toFixed(1) + ' KB';
const spark = $('spark'), sctx = spark.getContext('2d');
function updateHud() {
  const m = metrics();
  el.agents.textContent = m.agents.toLocaleString('en-US');
  el.fps.textContent = m.fps.toFixed(0);
  el.fps.className = 'v ' + (m.fps >= 50 ? 'good' : m.fps >= 30 ? 'warn' : 'bad');
  el.step.textContent = m.wasmStepMs.toFixed(2) + ' ms';
  el.step.className = 'v ' + (m.wasmStepMs < 8 ? 'good' : m.wasmStepMs < 16 ? 'warn' : 'bad');
  el.speed.textContent = m.avgSpeed.toFixed(1) + ' km/h';
  el.grid.textContent = m.gridlockPct.toFixed(1) + ' %';
  el.grid.className = 'v ' + (m.gridlockPct < 30 ? 'good' : m.gridlockPct < 60 ? 'warn' : 'bad');
  el.blocks.textContent = m.roadblocks;
  el.blocks.className = 'v ' + (m.roadblocks ? 'bad' : '');
  el.mode.textContent = MODE_LABEL[signalMode];
  pushHist(speedSpark, m.avgSpeed, 98);
  // sparkline: avg speed (cyan) over the last ~25 s
  const w = spark.width, h = spark.height;
  sctx.clearRect(0, 0, w, h);
  sctx.strokeStyle = 'rgba(110,170,255,0.12)'; sctx.lineWidth = 1;
  sctx.beginPath(); sctx.moveTo(0, h - 0.5); sctx.lineTo(w, h - 0.5); sctx.stroke();
  const maxV = 50;
  sctx.beginPath();
  speedSpark.forEach((v, i) => {
    const x = (i / 97) * w, y = h - 3 - Math.min(1, v / maxV) * (h - 6);
    i ? sctx.lineTo(x, y) : sctx.moveTo(x, y);
  });
  sctx.strokeStyle = '#3ef0ff'; sctx.lineWidth = 2; sctx.shadowColor = '#3ef0ff'; sctx.shadowBlur = 6;
  sctx.stroke(); sctx.shadowBlur = 0;
}

// ---------- sprites: signals, hazards, hover ----------
const SIG_COL = [[1.0, 0.16, 0.33], [1.0, 0.74, 0.16], [0.22, 1.0, 0.55]];
function buildSprites(time) {
  const d = renderer.spriteData;
  let k = 0;
  const put = (cx, cy, hx, hy, c, a, kind, minPx) => {
    const o = k * 10;
    d[o] = cx; d[o + 1] = cy; d[o + 2] = hx; d[o + 3] = hy;
    d[o + 4] = c[0]; d[o + 5] = c[1]; d[o + 6] = c[2]; d[o + 7] = a;
    d[o + 8] = kind; d[o + 9] = minPx;
    k++;
  };
  const { nx, ny, margin, dx, dy, boxHalf: B, roadHalf: RH, median: M } = geo;
  const mid = (M + RH) / 2, halfLanes = (RH - M) / 2;
  const red = [1.0, 0.12, 0.25];
  // blocked roads: pulsing tint along the road + striped hazard bar at the wall
  const far = cam.zoom < 0.6;               // zoomed out: make hazards pop
  for (let r = 0; r < geo.numRoads; r++) {
    if (!blockView[r]) continue;
    const g = roadGeom(r);
    put(g.cx, g.cy, g.hx, g.hy, red, far ? 0.55 : 0.13, 3, far ? 1.5 : 0);
    if (g.horiz) put(g.cx, g.cy, 3.2, RH + 2.5, red, 1, 1, far ? 4 : 2.2);
    else put(g.cx, g.cy, RH + 2.5, 3.2, red, 1, 1, far ? 4 : 2.2);
    // pulsing beacon so blocks stay readable against magenta jams when zoomed out
    if (far) put(g.cx, g.cy, 1, 1, [1.0, 0.55, 0.12], 0.8 + 0.2 * Math.sin(time * 7), 2, 7);
  }
  // signal heads: a coloured stop bar across the incoming lanes + glowing dot
  const dotPx = cam.zoom < 0.3 ? 1.1 : 1.6;
  const showBars = cam.zoom > 0.6;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const node = j * nx + i, x = margin + i * dx, y = margin + j * dy;
    const ew = SIG_COL[sigView[node * 2]], ns = SIG_COL[sigView[node * 2 + 1]];
    if (i > 0) {      // eastbound approach (from the west), lanes on the south half
      if (showBars) put(x - B, y + mid, 0.35, halfLanes, ew, 0.85, 0, 0);
      put(x - B, y + RH + 1.5, 1.4, 1.4, ew, 1, 2, dotPx);
    }
    if (i + 1 < nx) { // westbound approach (from the east), north half
      if (showBars) put(x + B, y - mid, 0.35, halfLanes, ew, 0.85, 0, 0);
      put(x + B, y - RH - 1.5, 1.4, 1.4, ew, 1, 2, dotPx);
    }
    if (j > 0) {      // southbound approach (from the north), west half
      if (showBars) put(x - mid, y - B, halfLanes, 0.35, ns, 0.85, 0, 0);
      put(x - RH - 1.5, y - B, 1.4, 1.4, ns, 1, 2, dotPx);
    }
    if (j + 1 < ny) { // northbound approach (from the south), east half
      if (showBars) put(x + mid, y + B, halfLanes, 0.35, ns, 0.85, 0, 0);
      put(x + RH + 1.5, y + B, 1.4, 1.4, ns, 1, 2, dotPx);
    }
  }
  if (hoverRoad >= 0 && (!drag || drag.mode === 'paint')) {
    const g = roadGeom(hoverRoad);
    put(g.cx, g.cy, g.hx + 1, g.hy + 1, blockView[hoverRoad] ? [1, 0.4, 0.5] : [0.25, 0.94, 1], 0.9, 4, 0);
  }
  return k;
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
  const n = W.agent_count();
  const nS = buildSprites(ts / 1000);
  renderer.draw(cam, cssW, cssH, agentView, n, renderer.spriteData, nS, ts / 1000);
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
  setCamera(x, y, zoom) {
    if (Number.isFinite(+x)) cam.x = +x;
    if (Number.isFinite(+y)) cam.y = +y;
    if (Number.isFinite(+zoom)) cam.zoom = Math.max(minZoom(), Math.min(MAX_ZOOM, +zoom));
    return api.getCamera();
  },
  getCamera() { return { x: cam.x, y: cam.y, zoom: cam.zoom, fitZoom: fitZoom(), minZoom: minZoom(), maxZoom: MAX_ZOOM }; },
  resetView() { resetView(); return api.getCamera(); },
  getWorldSize() {
    return { width: geo.worldW, height: geo.worldH, gridW: geo.nx, gridH: geo.ny, blockW: geo.dx, blockH: geo.dy,
      margin: geo.margin, lanesPerDirection: geo.lanes, units: 'metres' };
  },
  /** World coordinates of grid intersection (gridX, gridY). */
  gridToWorld(gx, gy) { return { x: geo.margin + gx * geo.dx, y: geo.margin + gy * geo.dy }; },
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
    return { wasmBytes, userAgent: navigator.userAgent, devicePixelRatio: dpr,
      canvas: [canvas.width, canvas.height], restoredAgents: W.agent_count(), results };
  },
};
window.__SIM__ = api;
requestAnimationFrame(frame);
