// Runs window.__SIM__.runBenchmark() in real Chrome and records renderer string.
const { chromium } = require(process.env.PW || './node_modules/playwright-core');
(async () => {
  const headless = process.env.HEADED ? false : true;
  const args = (process.env.ARGS || '').split(' ').filter(Boolean);
  const b = await chromium.launch({ headless, executablePath: process.env.CHROME, args: [...args, '--window-size=1920,1000'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1000 } });
  const logs = []; p.on('console', m => { if (m.type() === 'error') logs.push(m.text()); }); p.on('pageerror', e => logs.push('pageerror ' + e.message));
  await p.goto(process.env.APP_URL || 'http://127.0.0.1:8765/');
  await p.waitForFunction(() => window.__SIM_READY__ === true, null, { timeout: 60000 });
  const renderer = await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'n/a'; });
  const ua = await p.evaluate(() => navigator.userAgent);
  const t = Date.now();
  const bench = await p.evaluate(() => window.__SIM__.runBenchmark());
  console.log(JSON.stringify({ renderer, ua, headless, args, bench_wall_s: (Date.now() - t) / 1000, bench, errors: logs }, null, 1));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
