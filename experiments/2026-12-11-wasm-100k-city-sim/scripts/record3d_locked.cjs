// Frame-locked 60fps capture of the REAL app: Playwright fake clock steps rAF/performance.now by 1/60 s per frame,
// the real WASM sim + real WebGL2 renderer draw each frame on the GB10 GPU, CDP grabs each composited frame,
// Playwright's bundled ffmpeg encodes on the fly. Not real-time: the DOM HUD (whose FPS/step numbers would read the fake clock) is hidden.
const { chromium } = require(process.env.HOME + '/opt/pw/node_modules/playwright-core');
const { spawn } = require('child_process'); const fs = require('fs');
const OUT = process.env.HOME + '/lab/wasm-100k-city-sim/rec3d_locked'; fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.HOME + '/.cache/ms-playwright/chromium-1248/chrome-linux-arm64/chrome',
    args: ['--use-angle=vulkan', '--enable-gpu', '--ignore-gpu-blocklist', '--no-sandbox', '--window-size=1920,1000', '--hide-scrollbars'] });
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1000 } });
  const page = await ctx.newPage(); const logs = []; page.on('pageerror', e => logs.push(e.message));
  await page.goto('http://127.0.0.1:18766/');
  await page.waitForFunction(() => window.__SIM_READY__ === true, null, { timeout: 60000 });
  await page.clock.install(); console.error('clock installed');
  await page.addStyleTag({ content: 'body > *:not(canvas){visibility:hidden !important}' });
  const S = (fn, a) => page.evaluate(fn, a);
  const W = await S(() => window.__SIM__.getWorldSize()); const cx = W.width / 2, cy = W.height / 2;
  const g = await S(() => window.__SIM__.gridToWorld(12, 7));
  const wide = { targetX: cx, targetY: cy, distance: 3600, pitch: 0.42, yaw: -0.5 };
  const wide2 = { ...wide, yaw: 0.0, distance: 3200 };
  const mid = { targetX: cx, targetY: cy, distance: 2600, pitch: 0.7, yaw: 0.15 };
  const street = { targetX: g.x, targetY: g.y, distance: 1200, pitch: 0.3, yaw: 0.55 };
  const street2 = { ...street, yaw: 0.85, distance: 1350 };
  const wideEnd = { targetX: cx, targetY: cy, yaw: 1.15, distance: 10500, pitch: 0.6 };
  await S(() => { window.__SIM__.setAgentCount(100000); window.__SIM__.setSignalMode('normal'); window.__SIM__.clearRoadblocks(); });
  await S(c => window.__SIM__.setCamera3D(c), wide);
  await page.clock.pauseAt(await S(() => Date.now()) + 1000); console.error('paused');
  const cdp = await ctx.newCDPSession(page);
  const ff = spawn(process.env.HOME + '/.cache/ms-playwright/ffmpeg-1013/ffmpeg-linux', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '60', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'vp8', '-b:v', '30M', '-qmin', '0', '-qmax', '12', '-deadline', 'good', '-cpu-used', '2', '-threads', '8', OUT + '/locked.webm']);
  ff.stderr.on('data', d => logs.push('ff: ' + d));
  const N = 25 * 60; const ev = {}; const at = (s, f) => { (ev[Math.round(s * 60)] ||= []).push(f); };
  const blocks = [[12, 7, 'S'], [12, 7, 'N'], [11, 8, 'E'], [9, 7, 'E'], [14, 6, 'S'], [12, 10, 'N']];
  at(0, () => S(c => { window.__SIM__.flyTo(c, 6000); }, wide2));
  at(6, () => S(c => { window.__SIM__.flyTo(c, 2500); }, mid));
  blocks.forEach((b, i) => at(7 + i * 0.35, () => S(b => window.__SIM__.addRoadblock(b[0], b[1], b[2]), b)));
  at(13, () => S(c => { window.__SIM__.flyTo(c, 2200); }, street));
  at(15.2, () => S(() => window.__SIM__.setSignalMode('allred')));
  at(15.2, () => S(c => { window.__SIM__.flyTo(c, 3800); }, street2));
  at(17, () => S(() => window.__SIM__.setSignalMode('greenwave')));
  at(19, () => S(() => window.__SIM__.setSignalMode('normal')));
  at(19, () => S(c => { window.__SIM__.flyTo(c, 3000); }, wideEnd));
  at(19.8, () => S(() => window.__SIM__.setAgentCount(200000)));
  const metrics = []; const t0 = Date.now();
  for (let i = 0; i < N; i++) {
    for (const f of ev[i] || []) await f();
    await page.clock.runFor(i % 3 === 2 ? 16 : 17);
    const shot = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 93 });
    if (!ff.stdin.write(Buffer.from(shot.data, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 300 === 0) console.error('frame', i, (Date.now() - t0) / 1000);
    if (i % 60 === 0) { const m = await S(() => window.__SIM__.getMetrics()); metrics.push({ s: i / 60, agents: m.agents, gridlockPct: m.gridlockPct, roadblocks: m.roadblocks }); }
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  fs.writeFileSync(OUT + '/locked.json', JSON.stringify({ frames: N, wall_s: (Date.now() - t0) / 1000, metrics, logs: logs.slice(0, 40) }, null, 1));
  console.log('done', N, (Date.now() - t0) / 1000, JSON.stringify(metrics.filter((_, k) => k % 3 === 0)));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
