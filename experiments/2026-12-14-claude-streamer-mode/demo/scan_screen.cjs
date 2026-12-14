// Render a recorded terminal stream (screen.bin) through @xterm/headless and scan
// every intermediate screen state for fragments of the FAKE keys.
const fs = require('fs');
const { Terminal } = require(process.env.VENDOR + '/@xterm/headless');
const [,, screenPath, envPath, cols, rows, minLen] = process.argv;
const keys = fs.readFileSync(envPath, 'utf8').split('\n').filter(l => /=/.test(l) && !l.startsWith('#') && !/URL/.test(l)).map(l => l.split('=')[1].trim());
const N = +(minLen || 4);
const grams = new Map();
for (const k of keys) for (let i = 0; i + N <= k.length; i++) grams.set(k.slice(i, i + N), k.slice(0, 10));
// ignore grams that are ordinary words/visible text in the demo (e.g. "FAKE", "demo")
const allow = new Set(['FAKE', 'DEMO', 'demo', 'ONLY', 'test', 'api0', 'pi03', 'sk-a', 'k-an', '-ant', 'ant-', 't-ap', '-api', 'api-', 'xai-', 'ghp_', 'sk_t', 'k_te', '_tes', 'est_', 'st_F', 't_FA']);
const term = new Terminal({ cols: +cols, rows: +rows, allowProposedApi: true, scrollback: 0 });
const data = fs.readFileSync(screenPath);
const CH = 256; let found = new Map(); let snaps = 0, blocksMax = 0;
function scanScreen() {
  const b = term.buffer.active; let blocks = 0;
  for (let y = 0; y < b.length; y++) {
    const line = b.getLine(y)?.translateToString(true) || '';
    blocks += (line.match(/\u2588/g) || []).length;
    for (let i = 0; i + N <= line.length; i++) {
      const g = line.slice(i, i + N);
      if (grams.has(g) && !allow.has(g)) { const key = g + ' <' + grams.get(g) + '> in: ' + line.trim().slice(0, 90); found.set(key, (found.get(key) || 0) + 1); }
    }
  }
  blocksMax = Math.max(blocksMax, blocks); snaps++;
}
(async () => {
  for (let off = 0; off < data.length; off += CH) {
    await new Promise(r => term.write(data.subarray(off, off + CH), r));
    scanScreen();
  }
  console.log(JSON.stringify({ snapshots: snaps, gramLen: N, keyFragmentHits: [...found.entries()].slice(0, 20), distinctHits: found.size, maxBlocksOnScreen: blocksMax }, null, 1));
})();
