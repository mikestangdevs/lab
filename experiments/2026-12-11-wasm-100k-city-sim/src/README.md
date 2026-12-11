# GRIDLOCK: a night-city traffic simulator in Rust→WASM with no crates

This simulates 100,000 cars (switchable live to 10k, 50k or 200k) on a 24 × 16 Manhattan grid, rendered as a 3D night city: a procedural skyline with lit windows and blinking aviation beacons, wet asphalt, glowing traffic signals, and every car drawn as a vehicle or light bar with HDR bloom. Each car follows the car ahead using IDM physics. The city has signalized intersections, roadblocks and live rerouting.

- The simulation is pure Rust compiled to `wasm32-unknown-unknown` with an **empty `[dependencies]`**. The `.wasm` is about 60 KB with **0 imports**.
- Rendering is plain WebGL2 with hand-written GLSL. No npm, no JS libraries, no CDN, no bindgen.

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

`web/` is fully static and uses only relative URLs (`main.js`, `render.js`, `city.wasm`). It works from any sub-path, e.g. GitHub Pages at `https://<user>.github.io/<repo>/…/web/`. If the server sends `.wasm` without `application/wasm`, the loader falls back to non-streaming instantiation.

Tests and measurements:

```bash
cargo test                                 # 9 integration tests (tests/sim_tests.rs)
node bench_node.mjs                        # pure WASM step timing at 10k/50k/100k/200k (200 ticks each)
cargo run --release --example settle       # gridlock % over 300 s at 100k/200k, 3 seeds, new vs old signal plan
cargo run --release --example tune -- 100000 9 9 2.5 0.5 rand 150   # sweep a signal plan: N g_ew g_ns yellow allred offsets secs
cargo run --release --example stats        # speed / gridlock per count and mode
cargo run --release --example longrun      # 10 sim-minutes at 100k/200k

# headless Chromium on the real GPU over raw CDP (Node built-ins only), window 1920×1000
(cd web && python3 -m http.server 8765 --bind 127.0.0.1 &)
node tools/browser_check.mjs --gpu --bench --capture --shots /tmp/shots
#   --gpu adds --use-angle=vulkan --enable-gpu (plus --ignore-gpu-blocklist --no-sandbox, always on).
#   Writes screenshots (default orbit, roadblock shockwave, high orbit, downtown drone, street level,
#   intersection, roadblocks from 14 km, chaos @200k), browser_bench.json and capture.webm.
```

## Controls

| Input | Action |
|---|---|
| **Left click / left drag on a road** | Toggles roadblocks. The mouse ray is cast onto the ground plane. The first road you touch decides whether the drag adds or removes blocks; every road you drag across gets the same change. |
| **Left drag on empty space** (blocks, buildings, sky) | Orbit: yaw and pitch around the target point |
| **Right drag, middle drag, or Shift + left drag** | Pan. The ground point under the cursor stays under the cursor. |
| **Mouse wheel** | Zoom toward the cursor, from 12 m to 30 km |
| **Touch: one-finger drag** | Pan |
| **Touch: one-finger tap on a road** | Toggle a roadblock |
| **Touch: two fingers** | Pinch to zoom, twist to rotate (yaw), drag both fingers up/down to tilt |
| **O** | Toggle the slow cinematic auto-orbit |
| **F** / **0** | Reset view; **+ / -** zoom around the screen centre |
| Bottom bar | `10k 50k 100k 200k` agent count · `Normal / Green Wave / All Red / Chaos` signal modes · `Clear Roadblocks` · `Orbit` (auto-orbit) · `Reset` (eased flight back to the default view) |

The glass HUD in the top-left shows `AGENTS`, `FPS`, `WASM STEP`, `GRIDLOCK %` (share of agents under 1 m/s, with a meter), `ROADBLOCKS`, `WASM SIZE` and a `0 CRATES` badge.

**Colour code:**
- **Cars:** cool-white/cyan when moving fast, amber when slowing, hot crimson when stopped or queued. Close up, each car has white headlights, red tail lights that brighten when stopped, and a status strip on the roof.
- **Signals:** green/amber/red halos on the signal poles, plus a coloured pool of light on each stop line.
- **Roadblocks:** two pulsing red/orange chevron barriers across the road, a ground ring, a light pillar, and a halo. From high altitude a pulsing orange ring is drawn through the skyline.

## JS automation API: `window.__SIM__`

The page sets `window.__SIM_READY__ = true` after the first 3D frame has rendered.

| Call | Notes |
|---|---|
| `setCamera3D({targetX, targetY, distance, pitch, yaw})` | Orbit camera. `targetX`/`targetY` are the ground point it looks at, in world metres (same axes as `gridToWorld`). `distance` is in metres. `pitch` is in radians: 0 = horizontal, π/2 = straight down. `yaw` is in radians: 0 means the camera sits south of the target looking north. Omitted fields keep their value. Returns the camera. |
| `getCamera3D()` | `{targetX, targetY, distance, pitch, yaw}` |
| `flyTo(cam, ms = 2000)` | Eased tween (cubic in-out; distance interpolated in log space) driven by the render loop. Returns a Promise that resolves with the final camera. Starting a new `flyTo` resolves the previous one with `interrupted: true`. |
| `setOrbit(on)` | Slow cinematic auto-orbit (same as the `Orbit` button / **O**) |
| `getMetrics()` | `{agents, fps, wasmStepMs, renderMs, avgSpeed, gridlockPct, roadblocks, wasmBytes, signalMode, simTime, drawCalls, buildings, …}`. `avgSpeed` is in **km/h** (`avgSpeedMps` is also given). Timings are averages over the last 60 frames. |
| `setAgentCount(n)` | Adds cars into free lane gaps (never overlapping) or removes random cars. Returns the actual count. |
| `setSignalMode(mode)` | `"normal"`, `"greenwave"`, `"allred"` or `"chaos"` |
| `addRoadblock(gridX, gridY, dir)` | Blocks the road from intersection `(gridX, gridY)` to its neighbour in direction `dir`: `"E"` (+x), `"S"` (+y), `"W"` or `"N"`, or 0–3. `gridX` is 0–23, `gridY` is 0–15. Both travel directions are blocked. Returns the road id, or −1 if off-grid. `removeRoadblock(...)` takes the same arguments. |
| `addRoadblockAtWorld(wx, wy)` / `toggleRoadblockAtWorld(wx, wy)` | Nearest road to a world point (metres), or −1 |
| `clearRoadblocks()` | |
| `getWorldSize()` / `gridToWorld(gx, gy)` | World size `{width, height, gridW, gridH, blockW, blockH, margin, lanesPerDirection, units}`; the intersection position in metres |
| `screenToWorld(sx, sy)` | Ground-plane raycast from a CSS pixel; `{x, y}` or `null` |
| `runBenchmark()` | Promise. Measures the full 3D + bloom path. For 10k, 50k, 100k and 200k it runs 20 warm-up frames, then 120 measured frames. It reports `stepAvgMs`, `stepP95Ms`, rendered `fps`, `frameP95Ms` and `renderAvgMs` (CPU time to build sprites, upload and submit), plus `msaa`, `hdr`, `drawCalls`, `buildings` and canvas size. Afterwards it restores the previous count. |
| `startCapture({fps = 60, bitsPerSecond = 24e6})` | Records the live app. It creates a 2D capture canvas at the WebGL canvas size (1920×1000 in a 1920×1000 window). Every frame, right after the WebGL frame is drawn, it copies the WebGL canvas, then redraws the HUD card, control bar and help card with Canvas2D. The overlay is laid out from the live DOM, so it matches the DOM HUD: same fonts, colours and glows, with a blurred glass backdrop. The canvas is recorded with `captureStream(fps)` + `MediaRecorder` as `video/webm;codecs=vp9`, falling back to vp8. |
| `stopCapture()` | Promise resolving to the webm as a **base64 string** |
| `getCaptureStats()` | `{frames, seconds, avgFps, recording, mimeType, width, height}`. `frames` counts rendered frames composited during the capture. |
| `setCamera(x, y, zoom)` / `getCamera()` / `resetView()` | Legacy 2D-style camera from pass 1. `zoom` is CSS px per metre at the target and maps to the orbit distance. |
| `setBloom(on)` | Toggle bloom (for comparisons) |

## Renderer (`web/render.js`)

Each frame:

1. **HDR scene pass.** Rendered into a 4× MSAA `RGBA16F` framebuffer (`EXT_color_buffer_float`; it falls back to RGBA8 / no MSAA when unavailable), then resolved with `blitFramebuffer`. The scene is drawn in this order:
   - **Sky:** fullscreen pass with a light-polluted horizon, a sodium haze band and sparse stars.
   - **Ground:** one 80 km quad shaded procedurally from world coordinates.
     - Dark wet asphalt with Fresnel sheen and value-noise puddles.
     - Dashed lane lines, a double yellow median, edge lines, stop bars and zebra crossings. Markings are drawn as anti-aliased lines that widen to at least 1 px with coverage-preserving attenuation, so they don't shimmer at altitude.
     - Warm and cool street-lamp pools every 34 m, which average into a soft street grid from far away.
   - **Buildings:** one instanced draw of ~11,200 boxes (a 5-face unit box with per-instance footprint, height, seed and style).
     - The layout is procedural. Each city block is split recursively into lots with alleys and setbacks. A tall downtown core sits at the centre, with a smaller uptown cluster. Towers get stacked setback tiers. Four rings of fading outskirts surround the grid.
     - The facade shader draws a window grid on dark glass. Window size and floor height vary per building. Lit windows are mostly warm gold, with some pale gold, cool white and cyan, and many windows are dark; some office towers light whole floors. Lobbies glow, and towers get crown light bands and vertical accent edges.
     - When windows shrink below a pixel the shader fades to their average emission, which prevents moiré.
   - **Cars:** one instanced draw of a 14-vertex cube strip for **all agents**. It reads the zero-copy WASM render buffer `[x, y, speed_norm, heading]`.
     - The vertex shader orients each car and tapers the top into a cabin. It enforces a minimum on-screen size (2 px), so cars never vanish.
     - Below ~4 px, a car becomes a flat emissive light bar in its status colour. That is what makes the "rivers of light" from altitude.
   - **Roadblock barriers:** the same cube program with a second small instance buffer.
   - **Additive sprites:** one instanced draw (depth-tested, no depth write) for signal halos, stop-line light pools, blinking red aviation beacons on ~1,900 tall roofs, roadblock rings, pillars and halos, and the hover outline. A second draw with depth testing off renders the roadblock altitude markers, which fade in beyond ~1 km. WebGL2 has no `baseInstance`, so the instance attributes are re-pointed instead.
2. **Bloom.** A soft-knee bright pass at ½ resolution, then a 4-level chain (½, ¼, ⅛, 1/16). Each level is downsampled, then blurred with a separable 9-tap Gaussian folded into 5 bilinear fetches (H + V). NaN/Inf are sanitized before blurring.
3. **Composite.** Scene + weighted bloom levels, ACES tone-map, a slight cool shadow grade, vignette, gamma and dither.

That is 18 draw calls per frame without roadblocks and 20 with them.

## Gridlock: how free-flowing is the default city? (honest numbers)

Pass 2's target was to make the default 100k city settle at 8–18% gridlock and stay there, changing only spawn density/spacing and signal timing/offsets. **I could not reach that at 100k under those rules. Here is what I measured and why.**

`cargo run --release --example settle`, Normal mode, 3 seeds, gridlock % (agents < 1 m/s) / average km/h:

| agents | plan | 5 s | 10 s | 15 s | 20 s | 30 s | 60 s | 300 s | mean 10–20 s | mean 60–300 s |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100k | **new: 24 s cycle** | 4.6% / 31 | **10.8% / 27** | **18.5% / 23** | 26.9% / 19 | 39.3% | 46.5% | 47.2% / 10 | **18.7%** | **46.9%** |
| 100k | old: 56 s cycle | 5.0% / 31 | 12.0% / 28 | 20.9% / 24 | 30.5% / 20 | 45.0% | 49.6% | 51.6% / 11 | 21.1% | 52.2% |
| 200k | **new** | 15.7% / 10 | 12.8% / 10 | 16.8% / 10 | 22.3% / 9 | 32.2% | 52.6% | 60.9% / 4 | 17.6% | **54.9%** |
| 200k | old | 15.8% / 10 | 13.6% / 10 | 17.7% / 10 | 23.9% / 9 | 35.6% | 60.0% | 66.8% / 4 | 18.7% | 62.8% |

**What changed.**
- Spawned cars now start at their IDM equilibrium speed, so the city opens in fast-moving streams.
- The Normal-mode plan is now a short, equal-split 24 s cycle. It was the best of ~25 plans swept with `examples/tune.rs`.
- Together these improve the start a little and the long-run state by 5–8 points. At 100k the city is at 8–18% gridlock in the first ~10–15 s of sim time, which is ~2–3 s of wall time at the app's 5× sim speed. That is when you see cyan/white rivers and the brake-light shockwave from fresh roadblocks.
- After that it climbs to a steady ~47% at 100k and ~55–61% at 200k.

**Why it can't stay at 8–18% with signals-and-spawn changes alone.**
- The plans swept covered cycles of 16–74 s with random, synchronized, diagonal green-wave and checkerboard offsets and skewed splits. All of them settle at 42–59% at 100k.
- As a diagnostic I also ran a build with every light permanently green, physically meaningless since crossing flows would overlap. Even that settles at **~26%** at 100k.
- 100k cars on 2,160 lane-km is ~46 veh/lane-km. That is above the critical density this grid supports once every exit lane is shared by three merging approaches, and a two-phase signal can only give each approach under half the time.
- So the steady state is set by the network and the car-following physics, which this pass was not allowed to change.
- For reference, the same metric settles at ~10% at 10k and ~38% at 50k with the new plan.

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
- **Normal:** 24 s cycle (9 s green, 2.5 s yellow, 0.5 s all-red per axis) with random per-intersection offsets. The plan lives in `Sim::timing` (`SignalTiming`); `examples/tune.rs` sweeps alternatives (see *Gridlock* below).
- **Green Wave:** avenue (N–S) greens are long and offset by `DY / 12 m/s` per street, so northbound platoons meet green after green.
- **All Red:** every light is red.
- **Chaos:** each intersection jumps between random phases every 1–12 s.

**Roadblocks.** A blocked road puts a wall at the middle of both directions. Cars stop before it, cars upstream reroute, and stuck cars eventually U-turn.

**Spawning.** New cars go into the largest free gaps of every lane (spread evenly by lane length). Each one starts at the IDM equilibrium speed for its gap to the car ahead, capped at 13 m/s and at what still lets it stop comfortably at the stop line, so a new city starts out moving instead of stopped.

**Render buffer.**
- `render_ptr()` and `render_len()` expose a packed `f32` array `[x, y, speed_norm, heading]` per agent in linear memory.
- JS wraps it in a zero-copy `Float32Array`, re-created if `memory.buffer` changes, and uploads it with `bufferSubData` every frame.
- While crossing an intersection, a car is drawn along a quadratic Bezier curve from its approach lane to its exit lane.
- One instanced draw (a 14-vertex cube strip) covers every agent; see *Renderer* below.

## File layout

```
Cargo.toml              empty [dependencies]; release: lto, opt-level 3, panic=abort, codegen-units 1
src/sim.rs              network, signals (SignalTiming), IDM agents, bucketing, rerouting, spawning, render-buffer fill
src/lib.rs              #[no_mangle] extern "C" exports (init, step, set_agent_count, render_ptr, signal_ptr, …)
tests/sim_tests.rs      no-overlap, roadblock stop + U-turn + reroute, count switching, red-light queues,
                        non-conflicting Normal-mode signals, 100k step
examples/settle.rs      gridlock settling measurement (100k/200k, new vs old plan)
examples/tune.rs        signal-plan / offset sweep
examples/stats.rs       per-count / per-mode diagnostics
examples/longrun.rs     long-run stability check
bench_node.mjs          Node benchmark of web/city.wasm (no packages)
tools/browser_check.mjs headless Chromium (raw CDP): smoke test, API checks, screenshots, runBenchmark, capture
web/index.html          page, glass HUD + control bar (CSS inline)
web/main.js             wasm loading, frame loop, orbit camera + flyTo, mouse/touch input, sprites, HUD,
                        Canvas2D+MediaRecorder capture, window.__SIM__ API
web/render.js           WebGL2 night-city renderer (GLSL, procedural skyline, instanced cars, bloom)
web/city.wasm           release build (~60 KB, zero imports)
```

## Measured (aarch64 GB10 host, heavily shared: load average 60–77 on 9 cores during these runs)

**Headless Chromium 156**, `--use-angle=vulkan --enable-gpu`, ANGLE → Vulkan → NVIDIA GB10, window 1920×1000 (DPR 1), HDR + 4× MSAA + bloom, `runBenchmark()`:

| agents | fps | WASM step avg (in-page) | render CPU avg |
|---:|---:|---:|---:|
| 10,000 | 52.9 | 0.98 ms | 0.68 ms |
| 50,000 | 59.5 | 2.31 ms | 0.49 ms |
| 100,000 | **57.6** | 5.03 ms | 0.83 ms |
| 200,000 | **56.2** | 7.24 ms | 0.65 ms |

(The 10k dip is host-contention noise. Frame p95 is 16.8 ms at every size.)

**Capture.** 5 s `startCapture()` → `stopCapture()`: **3.97 MB** VP9 webm, 1920×1000. `getCaptureStats()` = `{frames: 286, seconds: 5.03, avgFps: 56.9}`. Recording costs a few fps because Chrome's software VP9 encoder competes for the overloaded CPU.

**Node 22**, `bench_node.mjs` (200 ticks per size):

| agents | mean ms | median ms | min ms |
|---:|---:|---:|---:|
| 10,000 | 0.85 | 0.40 | 0.37 |
| 50,000 | 3.51 | 2.23 | 1.28 |
| 100,000 | 5.07 | 4.61 | 2.53 |
| 200,000 | 12.49 | 11.53 | 4.89 |

Means are inflated by the contention. The min values match pass 1, as they should, since the physics is unchanged.

**`.wasm`:** 61,070 bytes, 0 imports (`WebAssembly.Module.imports(...)` is `[]`, and the module has no import section). 39 exports.
