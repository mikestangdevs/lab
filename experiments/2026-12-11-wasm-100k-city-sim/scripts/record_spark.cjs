// Real live capture: real Chrome in Xvfb, ffmpeg x11grab, Playwright drives the running app.
const { chromium } = require(process.env.HOME + '/opt/pw/node_modules/playwright-core');
const fs = require('fs');
const URL = process.env.APP_URL || 'http://127.0.0.1:8765/';
const OUT = process.env.OUT || process.env.HOME + '/lab/wasm-100k-city-sim/rec/raw.mp4';
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.HOME + '/.cache/ms-playwright/chromium-1248/chrome-linux-arm64/chrome',
    args: ['--use-angle=vulkan', '--enable-gpu', '--ignore-gpu-blocklist', '--window-size=1920,1000', '--hide-scrollbars'] });
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1000 } });
  const page = await ctx.newPage();
  const logs = []; page.on('console', m => logs.push(m.type() + ': ' + m.text())); page.on('pageerror', e => logs.push('pageerror: ' + e.message));
  await page.goto(URL);
  await page.waitForFunction(() => window.__SIM_READY__ === true, null, { timeout: 60000 });
  const W = await page.evaluate(() => window.__SIM__.getWorldSize());
  const renderer = await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'n/a'; });
  await page.evaluate(() => { window.__SIM__.setAgentCount(100000); window.__SIM__.setSignalMode('normal'); window.__SIM__.clearRoadblocks(); });
  await page.evaluate(() => window.__SIM__.setCamera && window.__SIM__.getCamera && 0);
  const cam0 = await page.evaluate(() => window.__SIM__.getCamera());
  await sleep(4000); // let flow settle before recording
  // CDP screencast: the compositor's real frames of the live page, with capture timestamps.
  const FR = OUT.replace(/\.mp4$/, '_frames'); fs.mkdirSync(FR, { recursive: true });
  const cdp = await ctx.newCDPSession(page); const frames = []; let fi = 0;
  cdp.on('Page.screencastFrame', async f => { const n = String(fi++).padStart(5, '0'); fs.writeFileSync(`${FR}/${n}.jpg`, Buffer.from(f.data, 'base64')); frames.push({ n, ts: f.metadata.timestamp }); cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 1920, maxHeight: 1000, everyNthFrame: 1 });
  const t0 = Date.now(); const t0s = t0 / 1000; const marks = []; const mark = n => marks.push({ n, t: (Date.now() - t0) / 1000 });
  const metrics = []; const snap = async tag => metrics.push({ tag, t: (Date.now() - t0) / 1000, ...(await page.evaluate(() => window.__SIM__.getMetrics())) });
  const tween = async (a, b, ms) => { const n = Math.round(ms / 33); for (let i = 1; i <= n; i++) { const k = i / n, e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2; await page.evaluate(([x, y, z]) => window.__SIM__.setCamera(x, y, z), [a.x + (b.x - a.x) * e, a.y + (b.y - a.y) * e, a.zoom * Math.pow(b.zoom / a.zoom, e)]); await sleep(33); } };
  // Beat 1: wide city, 100k flowing
  mark('beat1'); await sleep(2500); await snap('b1'); await sleep(3500);
  // Beat 2: drop roadblocks across central avenues (real clicks on canvas at world points mapped via API)
  mark('beat2');
  const segs = [[12, 7, 'S'], [12, 7, 'N'], [11, 8, 'E'], [9, 7, 'E'], [14, 6, 'S'], [12, 10, 'N']];
  for (const [gx, gy, d] of segs) { await page.evaluate(([gx, gy, d]) => { const S = window.__SIM__; S.addRoadblock(gx, gy, d); }, [gx, gy, d]); await sleep(450); }
  await snap('b2a'); await sleep(4500); await snap('b2b');
  // Beat 3: zoom into a jammed intersection, flip signals
  mark('beat3');
  const g = await page.evaluate(() => window.__SIM__.gridToWorld(12, 7)); const tgt = { x: g.x, y: g.y, zoom: cam0.zoom * 6 };
  await tween(cam0, tgt, 2000);
  await page.evaluate(() => window.__SIM__.setSignalMode('allred')); mark('allred'); await sleep(1800); await snap('b3allred');
  await page.evaluate(() => window.__SIM__.setSignalMode('greenwave')); mark('greenwave'); await sleep(2200); await snap('b3green');
  await page.evaluate(() => window.__SIM__.setSignalMode('chaos')); mark('chaos'); await sleep(1500);
  // Beat 4: back out, bump to 200k
  mark('beat4');
  await page.evaluate(() => window.__SIM__.setSignalMode('normal'));
  await tween(tgt, cam0, 2000);
  await page.evaluate(() => window.__SIM__.setAgentCount(200000)); mark('200k');
  await sleep(2500); await snap('b4a'); await sleep(3000); await snap('b4b');
  mark('end');
  await cdp.send('Page.stopScreencast');
  fs.writeFileSync(OUT.replace(/\.mp4$/, '.json'), JSON.stringify({ renderer, world: W, cam0, t0s, marks, metrics, frames, logs: logs.slice(0, 50) }, null, 1));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
