// Pure-step benchmark of web/city.wasm in Node (no packages).
// Usage: node bench_node.mjs [ticks=200]
import { readFile } from 'node:fs/promises';
import { performance } from 'node:perf_hooks';

const bytes = await readFile(new URL('./web/city.wasm', import.meta.url));
const { instance } = await WebAssembly.instantiate(bytes, {});
const w = instance.exports;
const TICKS = Number(process.argv[2] || 200);
const WARMUP = 30;

console.log(`city.wasm ${(bytes.length / 1024).toFixed(1)} KB, node ${process.version}, ${TICKS} ticks/size, dt=0.1s\n`);
console.log('agents   mean ms   p95 ms   median   min ms   avg km/h  stopped%');
w.init(12345, 50000);
// global warm-up so V8 tiers the module up from Liftoff to TurboFan before timing
for (let i = 0; i < 300; i++) w.step(0.1);
const rows = [];
for (const n of [10000, 50000, 100000, 200000]) {
  const got = w.set_agent_count(n);
  for (let i = 0; i < WARMUP; i++) w.step(0.1);
  const t = [];
  for (let i = 0; i < TICKS; i++) {
    const t0 = performance.now();
    w.step(0.1);
    t.push(performance.now() - t0);
  }
  const sorted = [...t].sort((a, b) => a - b);
  const mean = t.reduce((a, b) => a + b, 0) / t.length;
  const p95 = sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))];
  const med = sorted[Math.floor(sorted.length / 2)];
  // touch the render buffer through a zero-copy view to prove it is valid
  const view = new Float32Array(w.memory.buffer, w.render_ptr(), w.render_len());
  if (view.length !== got * 4 || !Number.isFinite(view[view.length - 1])) throw new Error('bad render buffer');
  const row = { agents: got, meanMs: +mean.toFixed(3), p95Ms: +p95.toFixed(3), medianMs: +med.toFixed(3), minMs: +sorted[0].toFixed(3),
    avgKmh: +(w.stat_avg_speed() * 3.6).toFixed(1), stoppedPct: +(w.stat_stopped_frac() * 100).toFixed(1) };
  rows.push(row);
  console.log(`${String(got).padStart(6)}   ${mean.toFixed(2).padStart(7)}  ${p95.toFixed(2).padStart(7)}  ${med.toFixed(2).padStart(7)}  ${sorted[0].toFixed(2).padStart(7)}   ${row.avgKmh.toFixed(1).padStart(7)}  ${row.stoppedPct.toFixed(1).padStart(7)}`);
}
console.log('\n' + JSON.stringify(rows));
