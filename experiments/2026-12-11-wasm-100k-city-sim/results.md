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
