# Pass 2: night-city 3D renderer + free-flowing default city

You are working alone, fully autonomously, in this directory, which holds a working zero-crate Rust→WASM city traffic sim you built earlier (`src/`, `tests/`, `web/`, `README.md`, `bench_node.mjs`). Nobody will answer questions. Do the whole job, verify it, and stop.

## Hard constraints (unchanged)
- `[dependencies]` stays EMPTY. `.wasm` keeps 0 imports and stays around 60 KB. Zero npm packages, zero JS libraries, no CDN. Plain WebGL2 + hand-written GLSL only.
- Keep the physics core (IDM car-following, lanes, intersections, rerouting) as is. In Rust you may ONLY change initial spawn density/spacing and signal cycle timing/offsets (plus any tiny export you need for the renderer, e.g. building/intersection/signal data). Do not weaken car-following.
- `cargo test` must still pass 100%. Rebuild with `cargo build --target wasm32-unknown-unknown --release` and copy to `web/city.wasm`.
- The app must work from a static host under a sub-path (GitHub Pages: `https://<user>.github.io/<repo>/.../web/`), so use only relative URLs.

## 1. Default city must start free-flowing
Today the default 100k city sits at ~49% gridlock (agents < 1 m/s) before any roadblock. Tune spawn spacing/initial speeds and signal timing so the default 100k city in `Normal` mode settles at roughly 8–18% gridlock in the first 10–20 s of sim time and stays there, with fast-moving streams, so that dropping roadblocks produces an obvious brake-light shockwave. Measure it (native example or Node) at 100k and 200k and report the numbers. 200k may be more congested; report honestly.

## 2. 3D night-city renderer (replace the 2D renderer)
- Tilted perspective 3D camera. Mouse: left-drag on empty space orbits, right/middle/shift-drag pans, wheel zooms; touch: one-finger pan/orbit, pinch zoom. Click/drag on a road still toggles roadblocks (raycast to the ground plane).
- Procedural skyline: extruded buildings inside every city block (several per block, varied footprints, taller downtown core near the center, shorter at the edges), procedural lit window grids on dark glass facades (warm gold plus some cool cyan/white windows, many dark), occasional red rooftop aviation beacons that blink, dark wet-asphalt ground with subtle road markings. Instance the buildings; keep it cheap.
- Cars: every live agent drawn as an oriented small 3D vehicle or light bar from the zero-copy WASM buffer, one instanced draw. Moving fast: bright cool-white/cyan headlights. Slowing: amber. Stopped/queued: hot crimson brake/tail lights. It must read clearly from high altitude as rivers of light.
- HDR bloom: render to an offscreen float/half-float framebuffer, bright-pass, separable Gaussian blur at half or quarter resolution (a few passes), additive composite plus mild tone-map and vignette. Headlights, brake lights, signals, roadblocks, and lit windows should glow.
- Roadblocks: glowing red/orange 3D barriers with a pulsing ground beacon, unmistakable from high altitude. Traffic signals: glowing green/amber/red halos at intersections.
- HUD: compact glass card top-left (`AGENTS`, `FPS`, `WASM STEP`, `GRIDLOCK %`, `ROADBLOCKS`, `WASM SIZE`, `0 CRATES`) and a sleek bottom control bar (`10k 50k 100k 200k`, `Normal / Green Wave / All Red / Chaos`, `Clear Roadblocks`, `Orbit`, `Reset`). `Orbit` toggles a slow cinematic auto-orbit.
- Performance target: 55–60 FPS at 100k and 200k agents at 1920×1000 with bloom on a desktop NVIDIA GPU. Keep draw calls low.

## 3. JS API (keep everything existing in `window.__SIM__`, add)
- `setCamera3D({targetX, targetY, distance, pitch, yaw})` (world metres, radians; pitch 0 = horizontal, π/2 = straight down; any omitted field keeps its value) and `getCamera3D()`. Add `flyTo(cam, ms)` that tweens smoothly inside the render loop (eased), returning a Promise.
- `addRoadblock(gx, gy, dir)`, `gridToWorld`, `getWorldSize`, `getMetrics`, `setAgentCount`, `setSignalMode`, `clearRoadblocks`, `runBenchmark()` must keep working (runBenchmark now measures the 3D + bloom path).
- Capture API for a real 60 fps recording of the live app: `startCapture({fps = 60, bitsPerSecond = 24e6})` creates a 1920×1000 (canvas size) 2D capture canvas, and in every frame, right after the WebGL frame is drawn, draws the WebGL canvas onto it and then draws the HUD card and control bar onto it with Canvas2D (crisp, same look as the DOM HUD), and records it with `captureStream(fps)` + `MediaRecorder` (`video/webm;codecs=vp9`, fall back to vp8). `stopCapture()` returns a Promise resolving to the webm as a base64 string. Also count rendered frames during capture and expose `getCaptureStats()` → `{frames, seconds, avgFps}`.
- `window.__SIM_READY__ = true` once the first 3D frame has rendered.

## Verify before you stop
1. `cargo test` passes; `[dependencies]` empty (show it); `.wasm` size in bytes and 0 imports (check the import section, e.g. with a tiny Node script using `WebAssembly.Module.imports`).
2. Run `node bench_node.mjs` and your gridlock-settling measurement.
3. Serve `web/` and load it in headless Chromium on the real GPU: `~/.cache/ms-playwright/chromium-1248/chrome-linux-arm64/chrome` with `--use-angle=vulkan --enable-gpu --ignore-gpu-blocklist --no-sandbox`, window 1920×1000 (your `tools/browser_check.mjs` uses raw CDP; extend it). Check no console errors, `__SIM_READY__`, run `runBenchmark()`, take screenshots at a high orbit view and a low street-level view, LOOK at them, and iterate on the visuals until it genuinely looks like a glowing drone shot of a night city. Test a 5 s `startCapture`/`stopCapture` and report the webm size and `getCaptureStats()`.
4. Update `README.md` (controls incl. touch, new API, how to run).

Finish with a one-paragraph summary including the measured gridlock %, FPS at 100k/200k, step ms, and wasm size.
