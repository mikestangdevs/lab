# results: wasm-100k-city-sim (2026-12-11)

All numbers are copied from the logs in [`logs/`](logs/). Nothing is rounded beyond what the tools printed.

## 1. The build (one shot, no follow-up)

| | |
|---|---|
| Harness / model | Claude Code 2.1.345 / `claude-opus-5-5` |
| Outcome | shot 1 succeeded (`subtype: success`, `is_error: false`), no human edits |
| Wall clock | 1820.52 s (10:12:30 → 10:42:50 CST), `duration_ms` 1,819,461 |
| Turns | 52 |
| Output tokens | 121,641 (of which 51,584 thinking) |
| Input tokens | 94 uncached + 170,044 cache-write + 6,090,642 cache-read |
| Cost | $5.0116764 `total_cost_usd` (list-price basis; the session ran on a Claude subscription login) |

Harness hiccup, not counted as a shot: my first launch (10:12:13) failed with exit 127 before any model call because `claude` was not on the tmux PATH.

## 2. The artifact

| | |
|---|---|
| External crates | **0** (`[dependencies]` empty, see `src/Cargo.toml`); 0 npm packages |
| `web/city.wasm` | **60,860 bytes (59.4 KB)**, zero imports, `lto`, `opt-level=3`, `panic=abort`, `codegen-units=1` |
| Tests | 8/8 pass (`cargo test`) |
| Rust | 1,327 lines (`sim.rs` 1,108 + `lib.rs` 219) + 246 test lines + 41 example lines |
| JS | 776 lines (`main.js` 402 + `render.js` 374) + `bench_node.mjs` 39 + `tools/browser_check.mjs` 165 |
| HTML/CSS | 98 lines (`index.html`, CSS inline) |
| Total | 2,692 lines |
| City | 24×16 grid, 4 lanes each way, 11.44 × 5.2 km, IDM car-following |

## 3. Benchmarks (Spark, GB10, load average ~41–51 from other jobs)

| agents | Node pure WASM step, mean / p95 ms (200 ticks) | Chrome WASM step, avg / p95 ms (120 frames) | Chrome rendered FPS | Chrome render avg ms | frame p95 ms |
|---|---|---|---|---|---|
| 10,000 | 0.79 / 0.96 | 0.677 / 1.5 | 54.5 | 0.262 | 16.8 |
| 50,000 | 2.90 / 3.78 | 2.554 / 4.8 | 56.2 | 0.407 | 33.3 |
| 100,000 | 5.45 / 7.27 | 3.433 / 5.8 | 55.8 | 0.663 | 16.8 |
| 200,000 | 10.51 / 14.08 | 7.441 / 13.1 | 60 | 0.357 | 16.8 |

- **Node:** v22.23.3, `src/bench_node.mjs`, seed 12345, dt 0.1 s. Output: [`logs/bench_node_spark.txt`](logs/bench_node_spark.txt).
- **Chrome:** headless Chromium 156 (Playwright build 1248, playwright-core 1.64.1), `--use-angle=vulkan --enable-gpu --ignore-gpu-blocklist`, 1920×1000 viewport, DPR 1, `window.__SIM__.runBenchmark()` (20 warm-up frames + 120 measured frames per size). Renderer `ANGLE (NVIDIA, Vulkan 1.4.312 (NVIDIA NVIDIA GB10 (0x00002E12)), NVIDIA)`. Output: [`logs/bench_chrome_spark_gpu.json`](logs/bench_chrome_spark_gpu.json).
- Chrome FPS sits near the 60 Hz frame cap at every size, so it measures "keeps up" rather than peak speed. At 200k the step (7.4 ms avg) still fits in a 16.7 ms frame.
- Claude Code's own Node run during the build reported 2.9 ms (100k) and 5.3 ms (200k) mean, about half of my 5.45 / 10.51 ms. Same machine, different moment of a noisy shared host. Both are real; the table shows mine.
- **Software rendering (box, no GPU):** a headless Google Chrome smoke test on my 8-core x86 box (SwiftShader) showed **0.8 FPS at 100k** (3.69 ms step). That was a pre-final build (60,386-byte wasm) and a single reading, not a full benchmark, but it is why the demo was captured on the Spark GPU.

## 4. The recording (real, live)

- Real Chromium on the Spark GB10 GPU (same flags as above), driven live by Playwright ([`scripts/record_spark.cjs`](scripts/record_spark.cjs)). Captured with Chrome DevTools `Page.startScreencast`: these are the browser's own composited frames of the running page with capture timestamps. No synthetic or mocked frames.
- Why not `x11grab`: the Spark has no Xvfb and no ffmpeg with screen capture, and I have no root there. The box has both but only software rendering (0.8 FPS at 100k).
- **Capture rate:** 794 frames over 34.0 s = **23.4 FPS captured**, with one 0.50 s gap between frames. The app itself rendered at 44–60 FPS during the take (HUD), so the video looks choppier than the real thing. The frames were re-timed onto a constant 30 fps timeline using their real timestamps.
- **Composite:** a 1920×1080 frame made of an 80 px `#090d16` caption bar stacked above the 1920×1000 capture, with no cropping ([`scripts/composite.sh`](scripts/composite.sh)). `demo.mp4` is 14,007,746 bytes, 34.07 s, H.264 two-pass at 3.3 Mb/s (bitrate capped to stay under 15 MB, so the dense dots show some compression). `demo.gif` is 720×405, 10 fps, 121 frames, 5,882,943 bytes (shrunk from 960×540 to fit under 6 MB).

HUD readings logged during the take ([`logs/recording_take.json`](logs/recording_take.json)):

| moment | agents | FPS | WASM step ms | gridlock % | roadblocks |
|---|---|---|---|---|---|
| beat 1, wide, normal | 100,000 | 60 | 4.605 | 48.73 | 0 |
| beat 2, just after 6 roadblocks | 100,000 | 58 | 5.562 | 50.34 | 6 |
| beat 2, +4.5 s | 100,000 | 60 | 4.858 | 54.89 | 6 |
| beat 3, zoomed, All Red | 100,000 | 58.1 | 3.672 | 63.26 | 6 |
| beat 3, zoomed, Green Wave | 100,000 | 60 | 4.557 | 65.21 | 6 |
| beat 4, wide, 200k | 200,000 | 54.2 | 7.383 | 38.13 | 6 |
| beat 4, +3 s | 200,000 | 44 | 12.135 | 53.57 | 6 |

## Caveats

- The default city is already congested: about 49% of cars are under 1 m/s before any roadblock. Wide shots look mostly magenta (stopped), not free-flowing green.
- Gridlock went from 49% to 55% with roadblocks alone; the 63–65% readings came after All Red was switched on, so they are not from roadblocks alone.
- Roadblock markers are small orange dots at the full-city zoom.
- The browser run seeds its PRNG from `Math.random()`, so the exact recorded traffic is not reproducible; Node benchmarks use seed 12345.
- The Spark was shared and heavily loaded (load average 41–51), so the step times are noisy and probably pessimistic.
- n = 1 build. This shows that one prompt can produce this; it does not show how often it would.

---

# Pass 2: 3D night-city renderer + free-flow tuning (2026-12-11, 11:14–11:52 CST)

A fresh Claude Code session in the same folder, given [`src/PROMPT_pass2.md`](src/PROMPT_pass2.md). Rust changes were limited to spawn and signal timing.

## Build

| | pass 2 | pass 1 + pass 2 total |
|---|---|---|
| Harness / model | Claude Code 2.1.345 / `claude-opus-5-5` | |
| Outcome | `success`, no human edits | |
| Wall clock | 2247.59 s (`duration_ms` 2,246,210) | 4068.11 s |
| Turns | 89 | 141 |
| Output tokens | 149,353 (56,199 thinking) | 270,994 |
| Input tokens | 154 + 295,300 cache-write + 16,220,864 cache-read | |
| Cost (list price) | $8.5942488 | $13.6059252 |

## Artifact

- **`.wasm`:** 61,070 bytes (59.6 KB). 0 imports (no import section at all), 0 crates (`[dependencies]` empty).
- **Tests:** 9/9 `cargo test` (one new test checks that the Normal signal plan never shows conflicting greens).
- **Size:** 3,962 lines total.
- **Scene:** about 11,200 instanced buildings with lit windows, about 1,900 blinking beacons, an HDR MSAA scene with a bloom chain, and 18–20 draw calls per frame.
- **Rust diff:** Claude reports the only changes are spawn speed, signal timing and offsets, plus a refresh helper; physics untouched.

## Free-flow goal: missed (Claude's own measurement, `examples/settle.rs`, 3 seeds)

- **100k:** 10.8% gridlock at 10 s of sim time and 18.5% at 15 s, then it settles at about **47%** (the old plan settled at 52%).
- **200k:** 12.8% at 10 s, then about **55%** (61% by 300 s).
- **Signal plans:** about 25 swept; every one settled at 42–59% at 100k.
- **All lights permanently green:** even this diagnostic build settles at about 26%. The limit is the road network and the car-following physics, which pass 2 was not allowed to change.
- **In real time:** at the app's 5× sim speed, the free-flowing start lasts about 2–3 s.
- **In the recorded take:** gridlock was already 31% at 1.5 s and 38.46% at 2.5 s into the capture.

## 3D benchmark

Claude's in-build `runBenchmark()` in headless Chromium on the GB10 (ANGLE Vulkan), 1920×1000, 4× MSAA HDR + bloom, host load average 60–77:
- 57.6–60 FPS across 10k–200k: **57.6 FPS at 100k, 56.2 FPS at 200k**
- in-page WASM step: 5.0 ms average at 100k, 7.2 ms at 200k

I didn't re-run the 3D benchmark myself; these numbers come from Claude's final summary in `logs/claude_pass2_result.json`.

## Recording: real live capture, NOT 60 fps

- **Method:** the app's own `startCapture()` (WebGL canvas plus a Canvas2D HUD → `captureStream(60)` → `MediaRecorder` VP9 at 24 Mb/s) in headless Chromium on the GB10, choreographed live by Playwright ([`scripts/record3d.cjs`](scripts/record3d.cjs)).
- **The app rendered** 1,152 frames in 25.07 s, an average of **45.95 FPS** (`getCaptureStats`). The HUD showed 25–60 FPS during the take.
- **The encoder kept** only **553 frames over 24.89 s = 22.2 FPS**: median frame gap 37 ms, max 267 ms, 155 gaps over 50 ms. Software VP9 on a host at load average about 67 dropped the rest.
- **Encoder test:** I tried every MediaRecorder codec on a trivial 1920×1000 2D canvas on the same host. The best was 129 frames in 4 s (about 32 FPS, `webm;codecs=h264`); VP9 was 29 frames. So true 60 FPS live capture is not reachable on this machine at this load.
- **Frame-locked alternative:** a frame-stepped 60 FPS capture using Playwright's fake clock ([`scripts/record3d_locked.cjs`](scripts/record3d_locked.cjs)) hung on its first screenshot and was abandoned; no output.
- **Output files:**
  - `media/demo.mp4`: the 22.2 FPS capture placed on a 30 fps timeline (frames duplicated, not interpolated), 1920×1080, 24.93 s, 4.26 Mb/s, 13,263,296 bytes
  - `media/demo.gif`: 640×333, 8 fps, 4,827,985 bytes
- **Street-level beat:** the camera ends up among the towers, so cars are not visible in that beat; the All Red → Green Wave change shows only in the HUD.

Take metrics ([`logs/recording3d_take.json`](logs/recording3d_take.json)):

| moment | agents | HUD FPS | WASM step ms | gridlock % | roadblocks |
|---|---|---|---|---|---|
| beat 1 drone shot | 100,000 | 44.5 | 12.568 | 38.46 | 0 |
| beat 2 after 6 roadblocks | 100,000 | 43.1 | 10.675 | 46.79 | 6 |
| beat 2 +2.7 s | 100,000 | 34 | 13.56 | 47.63 | 6 |
| beat 3 All Red | 100,000 | 54 | 5.967 | 58.62 | 6 |
| beat 3 Green Wave | 100,000 | 60 | 5.14 | 61.05 | 6 |
| beat 4 200k | 200,000 | 56.1 | 8.535 | 38.19 | 6 |
| beat 4 +2.2 s | 200,000 | 25.2 | 12.217 | 48.32 | 6 |
