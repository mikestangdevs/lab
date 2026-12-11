// Real live 60fps capture: app's own startCapture() (canvas.captureStream + MediaRecorder) on Spark GB10 GPU, Playwright drives live.
const { chromium } = require(process.env.HOME + '/opt/pw/node_modules/playwright-core');
const fs = require('fs');
const URL = process.env.APP_URL || 'http://127.0.0.1:18766/';
const OUTDIR = process.env.OUTDIR || (process.env.HOME + '/lab/wasm-100k-city-sim/rec3d');
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  fs.mkdirSync(OUTDIR, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: process.env.HOME + '/.cache/ms-playwright/chromium-1248/chrome-linux-arm64/chrome',
    args: ['--use-angle=vulkan', '--enable-gpu', '--ignore-gpu-blocklist', '--no-sandbox', '--window-size=1920,1000', '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1000 } });
  const page = await ctx.newPage();
  const logs = []; page.on('console', m => logs.push(m.type() + ': ' + m.text())); page.on('pageerror', e => logs.push('pageerror: ' + e.message));
  await page.goto(URL);
  await page.waitForFunction(() => window.__SIM_READY__ === true, null, { timeout: 60000 });
  const S = (fn, ...a) => page.evaluate(fn, ...a);
  const renderer = await S(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'n/a'; });
  const W = await S(() => window.__SIM__.getWorldSize());
  const cx = W.width / 2, cy = W.height / 2;
  const P = JSON.parse(process.env.SHOTS || '{}');
  const wide = P.wide || { targetX: cx, targetY: cy, distance: 3600, pitch: 0.42, yaw: -0.5 };
  const wide2 = P.wide2 || { ...wide, yaw: wide.yaw + 0.5, distance: 3200 };
  const mid = P.mid || { targetX: cx, targetY: cy, distance: 2600, pitch: 0.7, yaw: wide2.yaw + 0.15 };
  const g = await S(() => { const a = window.__SIM__.gridToWorld(10, 7), b = window.__SIM__.gridToWorld(10, 8); return { x: a.x, y: (a.y + b.y) / 2 }; });
  const street = P.street || { targetX: g.x, targetY: g.y, distance: 2200, pitch: 0.78, yaw: 0.0 };  // above roofline, looking straight down N-S avenue 10 (yaw 0 = view along -y)
  const street2 = P.street2 || { ...street, yaw: 0.06, distance: 2000, pitch: 0.82 };
  const wideEnd = P.wideEnd || { targetX: cx, targetY: cy, yaw: street2.yaw + 0.3, distance: 10500, pitch: 0.6 };
  await S(() => { window.__SIM__.setAgentCount(100000); window.__SIM__.setSignalMode('normal'); window.__SIM__.clearRoadblocks(); });
  await S(c => window.__SIM__.setCamera3D(c), wide); await page.evaluate(() => window.__SIM__.setAgentCount(100000));
  await sleep(+(process.env.SETTLE_MS || 12000));
  const t0 = Date.now(); const marks = []; const mark = n => marks.push({ n, t: (Date.now() - t0) / 1000 });
  const metrics = []; const snap = async tag => metrics.push({ tag, t: (Date.now() - t0) / 1000, ...(await S(() => window.__SIM__.getMetrics())) });
  await S(() => window.__SIM__.startCapture({ fps: 60, bitsPerSecond: 24e6 })); mark('capture_start');
  // Beat 1 (0-6s): drone orbit over skyline
  mark('beat1'); const f1 = S(c => window.__SIM__.flyTo(c, 6000), wide2); await sleep(2500); await snap('b1'); await f1;
  // Beat 2 (6-13s): tilt to midtown, 6 roadblocks
  mark('beat2'); const f2 = S(c => window.__SIM__.flyTo(c, 2500), mid); await sleep(2600);
  for (const [gx, gy, d] of [[12, 7, 'S'], [12, 7, 'N'], [11, 8, 'E'], [9, 7, 'E'], [14, 6, 'S'], [12, 10, 'N']]) { await S(([gx, gy, d]) => window.__SIM__.addRoadblock(gx, gy, d), [gx, gy, d]); await sleep(250); }
  await f2; await snap('b2a'); await sleep(2700); await snap('b2b');
  // Beat 3 (13-19s): street level, all red -> green wave
  mark('beat3'); await S(c => window.__SIM__.flyTo(c, 2200), street);
  await S(() => window.__SIM__.setSignalMode('allred')); mark('allred');
  const f3 = S(c => window.__SIM__.flyTo(c, 3800), street2); await sleep(1500); await snap('b3allred');
  await S(() => window.__SIM__.setSignalMode('greenwave')); mark('greenwave'); await sleep(2000); await snap('b3green'); await f3;
  // Beat 4 (19-25s): pull back wide, 200k
  mark('beat4'); await S(() => window.__SIM__.setSignalMode('normal'));
  const f4 = S(c => window.__SIM__.flyTo(c, 3000), wideEnd); await sleep(800);
  await S(() => window.__SIM__.setAgentCount(200000)); mark('200k'); await f4; await snap('b4a'); await sleep(2200); await snap('b4b');
  mark('end');
  const stats = await S(() => window.__SIM__.getCaptureStats());
  const b64 = await S(() => window.__SIM__.stopCapture());
  fs.writeFileSync(OUTDIR + '/capture.webm', Buffer.from(b64, 'base64'));
  fs.writeFileSync(OUTDIR + '/take.json', JSON.stringify({ renderer, world: W, shots: { wide, wide2, mid, street, street2, wideEnd }, marks, metrics, captureStats: stats, logs: logs.slice(0, 60) }, null, 1));
  console.log(JSON.stringify({ renderer, stats, marks: marks.map(m => m.n + '@' + m.t.toFixed(2)).join(' '), metrics: metrics.map(m => [m.tag, m.agents, m.fps, m.wasmStepMs, m.gridlockPct, m.roadblocks]) }));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
