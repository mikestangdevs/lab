# Build: zero-crate Rust→WASM 100,000-agent city traffic simulator

You are working alone, fully autonomously, in the current directory (empty except this file). Nobody will answer questions. Build the whole thing, verify it, and stop when it is done.

## Hard constraints
- Pure Rust compiled to `wasm32-unknown-unknown` (target is already installed; run `source ~/.cargo/env` if cargo is not on PATH).
- `Cargo.toml` `[dependencies]` must be EMPTY. No wasm-bindgen, js-sys, web-sys, rand, serde, nothing. Write your own PRNG. Export plain `extern "C"` / `#[no_mangle]` functions and share linear memory with JS directly.
- `[profile.release]`: `lto = true`, `opt-level = 3`, `panic = "abort"`, `codegen-units = 1`. `crate-type = ["cdylib", "rlib"]` so `cargo test` works natively.
- Zero npm packages, zero JS frameworks, no CDN. Just `index.html` + one or more plain `.js` files + the `.wasm`, loaded with `WebAssembly.instantiateStreaming`/`instantiate`.
- Final runnable app goes in `web/`: `web/index.html`, `web/*.js`, `web/city.wasm` (copy the release build there). It must work when served by `python3 -m http.server` from `web/`.

## Simulation (all in Rust)
- Manhattan-style grid: 24 avenues × 16 streets (or similar), bidirectional roads with at least one lane per direction, signalized intersections, city blocks between roads.
- Default 100,000 agents; switchable live to 10k / 50k / 100k / 200k.
- Real traffic physics per agent: acceleration, braking, car-following with a safe gap (e.g. IDM-like) against the car ahead in the same lane/segment, so queues physically pile up behind red lights and roadblocks and stop-and-go shockwaves propagate backward. Use per-segment spatial bucketing/sorting so a step at 200k stays fast (no O(n²)).
- Agents pick turns at intersections, have destinations or random walks, and dynamically reroute when the segment ahead is blocked.
- Traffic lights with phases. Signal modes: `Normal`, `Green Wave` (offset timing so avenues get progressive greens), `All Red`, `Chaos` (random phases).
- Roadblocks: a blocked segment acts as a wall; cars stop before it and others reroute around it.
- Render buffer: one tightly packed `f32` array in WASM linear memory, e.g. `[x, y, speed_norm, heading]` per agent, exposed via exported pointer/length functions and read in JS as a zero-copy `Float32Array` view (re-create the view if memory grows) and uploaded to the GPU each frame.

## Rendering (WebGL2, plain JS)
- Instanced quads or point sprites, one draw call for all agents. Must stay smooth at 100k.
- Aesthetic: dark urban telemetry. Background deep asphalt `#070a11`, subtle city blocks, thin crisp road lines, neon speed-colored agents (emerald/cyan free-flow → amber slowing → hot crimson/magenta stopped/gridlock), glowing traffic-light dots at intersections showing current phase, pulsing red hazard bars on blocked segments.
- Dark glass HUD in the top-left corner (never covering the center), live values: `Agents`, `FPS`, `WASM step (ms)`, `Avg Speed`, `Gridlock %` (share of agents near-stopped), `Roadblocks`, `WASM size (KB)` (from the fetched .wasm byte length).
- Toolbar (top or bottom edge, compact, dark glass): agent count buttons `10k 50k 100k 200k`, signal modes `Normal / Green Wave / All Red / Chaos`, `Clear Roadblocks`, `Reset View`.
- Click or drag on any road segment to toggle roadblocks. Mouse-wheel zoom toward cursor + drag pan (use a modifier or right/middle drag, or a small drag threshold, so it doesn't conflict with roadblock clicks — document which). Must be able to zoom into a single intersection and back out to the whole city.
- Canvas fills the full window and handles resize/devicePixelRatio.

## JS automation API (required, used for benchmarks and a scripted demo)
`window.__SIM__` with:
- `getMetrics()` → `{agents, fps, wasmStepMs, renderMs, avgSpeed, gridlockPct, roadblocks, wasmBytes}`
- `setAgentCount(n)`, `setSignalMode(mode)` (`"normal"|"greenwave"|"allred"|"chaos"`)
- `addRoadblock(gridX, gridY, dir)` (pick a sensible signature for identifying a segment and document it) and `addRoadblockAtWorld(wx, wy)`, `clearRoadblocks()`
- `setCamera(x, y, zoom)` (world coords of view center) and `getCamera()`, plus `getWorldSize()`
- `runBenchmark()` → Promise resolving to JSON: for each of 10k, 50k, 100k, 200k, run 120 frames and report avg and p95 WASM step ms and rendered FPS. Restore the previous count after.
- `window.__SIM_READY__ = true` once the first frame has rendered.

## Verify before you stop
1. `cargo build --target wasm32-unknown-unknown --release` succeeds; copy the `.wasm` to `web/city.wasm`.
2. `cargo test` passes (write real tests: e.g. cars never overlap in a lane, cars stop before a roadblock, agent count switching works, step at 100k completes).
3. `[dependencies]` is empty (show it).
4. Write `bench_node.mjs` that loads `web/city.wasm` in Node (no packages) and times the pure step at 10k/50k/100k/200k (200 ticks each, mean + p95 ms), and run it.
5. Confirm the page loads cleanly: serve `web/` and, if a headless Chromium is available (e.g. Playwright's under `~/.cache/ms-playwright`), load it and check there are no console errors and `__SIM_READY__` becomes true. If no browser is usable, at least validate the JS syntax with `node --check`.
6. Write a short `README.md`: how to build/run, controls, API, file layout.

Finish with a one-paragraph summary of what you built and the numbers you measured.
