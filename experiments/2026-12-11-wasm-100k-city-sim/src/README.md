# GRIDLOCK: a city traffic simulator in Rust→WASM with no crates

This simulates 100,000 cars (switchable live to 10k, 50k or 200k) on a 24 × 16 Manhattan grid. Each car follows the car ahead using IDM physics. The city has signalized intersections, roadblocks and live rerouting. The simulation is pure Rust compiled to `wasm32-unknown-unknown` with an **empty `[dependencies]`**. Rendering uses plain WebGL2 with one instanced draw call for all agents. No npm, no frameworks, no bindgen.

```
[dependencies]
```

## Build & run

```bash
source ~/.cargo/env
cargo build --target wasm32-unknown-unknown --release
cp target/wasm32-unknown-unknown/release/city.wasm web/city.wasm
cd web && python3 -m http.server 8000      # open http://localhost:8000
```

Tests and benchmarks:

```bash
cargo test                       # 8 integration tests (tests/sim_tests.rs)
node bench_node.mjs              # pure WASM step timing at 10k/50k/100k/200k (200 ticks each)
cargo run --release --example stats     # native macroscopic stats per count/mode
cargo run --release --example longrun   # 10 sim-minutes at 100k/200k (gridlock stability)

# headless Chromium smoke test + in-page benchmark over raw CDP (Node built-ins only)
(cd web && python3 -m http.server 8765 --bind 127.0.0.1 &)
node tools/browser_check.mjs --flags "--use-angle=gl-egl --enable-gpu" --bench --shots /tmp/shots
```

## Controls

| Input | Action |
|---|---|
| **Left click / left drag on a road** | Toggles roadblocks. The first road you touch decides whether the drag adds or removes blocks; every road you drag across gets the same change. |
| **Right drag, middle drag, or Shift + left drag** | Pan |
| **Left drag starting on a city block (not a road)** | Pan |
| **Mouse wheel** | Zoom toward the cursor, from about 0.35× the whole-city fit up to 60 px/m (a single intersection fills the screen) |
| **F** or **0** | Reset view; **+ / -** zoom around the centre |
| Toolbar | `10k 50k 100k 200k` agent count, `Normal / Green Wave / All Red / Chaos` signal modes, `Clear Roadblocks`, `Reset View` |

The HUD in the top-left shows Agents, FPS, WASM step time, average speed, Gridlock % (share of agents under 1 m/s), roadblock count, `.wasm` size, the signal mode and a speed sparkline.

## JS automation API: `window.__SIM__`

The page sets `window.__SIM_READY__ = true` after the first frame has rendered.

| Call | Notes |
|---|---|
| `getMetrics()` | `{agents, fps, wasmStepMs, renderMs, avgSpeed, gridlockPct, roadblocks, wasmBytes, …}`. `avgSpeed` is in **km/h** (`avgSpeedMps` is also given). `wasmStepMs`/`renderMs` are averages over the last 60 frames. `renderMs` is the CPU time to build sprites, upload and submit draw calls. |
| `setAgentCount(n)` | Adds cars into free lane gaps (never overlapping) or removes random cars. Returns the actual count. |
| `setSignalMode(mode)` | `"normal"`, `"greenwave"`, `"allred"` or `"chaos"` |
| `addRoadblock(gridX, gridY, dir)` | Blocks the road from intersection `(gridX, gridY)` to its neighbour in direction `dir`: `"E"` (+x), `"S"` (+y, screen-down), `"W"` or `"N"`, or 0–3. `gridX` runs 0–23 across avenues and `gridY` runs 0–15 down streets. Both travel directions are blocked. Returns the road id, or −1 if off-grid. `removeRoadblock(...)` takes the same arguments. |
| `addRoadblockAtWorld(wx, wy)` | Blocks the road nearest the world point (metres). Returns the road id, or −1 if the point is not on a road. `toggleRoadblockAtWorld` is also available. |
| `clearRoadblocks()` | |
| `setCamera(x, y, zoom)` / `getCamera()` | `x, y` are world metres of the view centre; `zoom` is CSS pixels per metre. `getCamera()` also returns `fitZoom/minZoom/maxZoom`. `resetView()` |
| `getWorldSize()` | `{width, height, gridW, gridH, blockW, blockH, margin, lanesPerDirection, units}`. `gridToWorld(gx, gy)` converts grid coordinates to world metres. |
| `runBenchmark()` | Promise. For 10k, 50k, 100k and 200k it runs 20 warm-up frames, then 120 measured frames. It reports `stepAvgMs`, `stepP95Ms`, rendered `fps`, `frameP95Ms` and `renderAvgMs`, then restores the previous count. |

## How it works

**World.** Intersections sit at `(200 + 480·i, 200 + 320·j)` metres, giving a world of 11.4 × 5.2 km with y pointing down. Each road has 4 lanes per direction, with right-hand traffic. Each road is a pair of directed segments. An agent stores its lane id, the distance `s` of its front bumper along the segment, speed, desired speed, its next and previous segment and lane, and a destination intersection.

**Physics (IDM).**
- Parameters: `a = 1.6 m/s²`, `b = 2.2 m/s²`, `T = 1.2 s`, `s0 = 2 m`, car length 4.4 m, desired speed 12–16.5 m/s per agent, ballistic update with braking clamped at 9 m/s².
- The leader is the car ahead in the same lane. For the front car of a lane, the leader is the last car of the lane it will merge into on the next segment.
- Red lights, a yellow light the driver can still stop for, a blocked or dead-end exit, and the roadblock wall all act as stationary virtual leaders. Queues physically form behind them and discharge as stop-and-go waves.
- Hard constraints ensure that cars in a lane never overlap and never pass a wall. The test suite checks this.

**O(n) bucketing.**
- Every tick, agents are counting-sorted by lane id, keeping last tick's order, then insertion-sorted by `s` within each lane. The data is nearly sorted, so this is about linear.
- Every 16 ticks the agent arrays (SoA) are physically permuted into lane order, so the sweep walks memory sequentially.

**Routing.**
- At each intersection a car picks an exit. 85% of the time it takes one that reduces Manhattan distance to its destination; otherwise it picks a random exit. It never takes a U-turn unless that is the only option, and never enters a blocked road.
- Cars reroute whenever the next segment becomes blocked.
- If a car at the head of a queue is stuck because its target lane is full, it switches lanes or sometimes takes another exit. This dissolves grid deadlock cycles.
- Cars trapped behind a roadblock wall eventually U-turn when there is a safe gap.

**Signals.**
- **Normal:** 56 s cycle (24 s green, 3 s yellow, 1 s all-red per axis) with random per-intersection offsets.
- **Green Wave:** avenue (N–S) greens are long and offset by `DY / 12 m/s` per street, so northbound platoons meet green after green.
- **All Red:** every light is red.
- **Chaos:** each intersection jumps between random phases every 1–12 s.

**Roadblocks.** A blocked road puts a wall at the middle of both directions. Cars stop before it, cars upstream reroute, and stuck cars eventually U-turn.

**Render buffer.**
- `render_ptr()` and `render_len()` expose a packed `f32` array `[x, y, speed_norm, heading]` per agent in linear memory.
- JS wraps it in a zero-copy `Float32Array`, re-created if `memory.buffer` changes, and uploads it with `bufferSubData` every frame.
- While crossing an intersection, a car is drawn along a quadratic Bezier curve from its approach lane to its exit lane.
- One instanced draw covers all agents. A second instanced draw covers the signal heads, hazard bars and hover outline. City blocks and lane markings are static buffers.

## File layout

```
Cargo.toml              empty [dependencies]; release: lto, opt-level 3, panic=abort, codegen-units 1
src/sim.rs              network, signals, IDM agents, bucketing, rerouting, render-buffer fill
src/lib.rs              #[no_mangle] extern "C" exports (init, step, set_agent_count, render_ptr, …)
tests/sim_tests.rs      no-overlap, roadblock stop + U-turn + reroute, count switching, red-light queues, 100k step
examples/stats.rs       native diagnostics (speed / gridlock over time per count and mode)
examples/longrun.rs     long-run stability check
bench_node.mjs          Node benchmark of web/city.wasm (no packages)
tools/browser_check.mjs headless Chromium smoke test + runBenchmark() over raw CDP (no packages)
web/index.html          page, HUD and toolbar (CSS inline)
web/main.js             wasm loading, frame loop, input, HUD, window.__SIM__ API
web/render.js           WebGL2 renderer (shaders, static city geometry, instanced draws)
web/city.wasm           release build (~59 KB, zero imports)
```

## Measured (aarch64 GB10 host, heavily shared during the runs: load average ≈ 50 on 9 cores)

Node 22, `bench_node.mjs`, 200 ticks per size after warm-up:

| agents | mean ms | p95 ms | median ms | min ms |
|---:|---:|---:|---:|---:|
| 10,000 | 0.39 | 0.44 | 0.38 | 0.35 |
| 50,000 | 1.47 | 1.92 | 1.36 | 1.23 |
| 100,000 | 2.91 | 4.53 | 2.60 | 2.44 |
| 200,000 | 5.30 | 7.00 | 4.96 | 4.68 |

Headless Chrome 156 with hardware WebGL2 (ANGLE → NVIDIA GB10, GLES 3.2), 1600×900, `runBenchmark()`:
- **10k:** about 59 fps
- **50k:** about 56 fps
- **100k:** about 53 fps; average step 7.1 ms
- **200k:** about 55 fps; average step 9.9 ms

The step times here are inflated by host contention. Native release runs take about 2.0 ms per step at 100k and about 3.8 ms at 200k.
