# wasm-100k-city-sim: one Claude Code prompt → a 100,000-car city traffic sim in 59.4 KB of zero-crate Rust→WASM

![live demo: 100k cars, roadblocks, signal modes, 200k](media/demo.gif)

Full 1920×1080 MP4 (34 s, real live capture): [media/demo.mp4](media/demo.mp4) · Still: [media/hero.png](media/hero.png) · Numbers: [results.md](results.md)

## The question

Can one autonomous Claude Code session, given one prompt and no human help, build a real-time 100,000-agent city traffic simulator in pure Rust compiled to WebAssembly, with **zero external crates** and zero npm packages, that actually runs smoothly in Chrome?

## Setup

- **Contender:** Claude Code 2.1.345, model `claude-opus-5-5`, one session, `claude -p "$(cat PROMPT.md)" --dangerously-skip-permissions --output-format stream-json --verbose`, run in an empty folder. `CLAUDE_CODE_MAX_OUTPUT_TOKENS=128000` (model max) so the per-response cap could not cut it off.
- **Prompt:** [src/PROMPT.md](src/PROMPT.md). In short: a 24×16 Manhattan grid, 100k agents (live 10k/50k/100k/200k), IDM-style car-following so queues and shockwaves form, signal modes (Normal / Green Wave / All Red / Chaos), click-to-place roadblocks with rerouting, a zero-copy `Float32Array` view of WASM memory fed to one WebGL2 instanced draw, a dark neon HUD, and a `window.__SIM__` automation API with `runBenchmark()`. `[dependencies]` must be empty. It had to build, test, benchmark in Node and smoke-test in headless Chromium itself.
- **Hardware:** DGX Spark `spark-61ed`: NVIDIA GB10, 20-core ARM (10× Cortex-X925 + 10× Cortex-A725), Linux 7.0.0-1019-nvidia aarch64, rustc 1.97.1, Node v22.23.3. The machine was shared and busy (load average 41–51) the whole time.
- **Shot count:** 1. It finished on the first shot (`is_error: false`) and nothing was hand-fixed afterwards. Everything in `src/` is exactly what it produced.

## Result in one line

30 m 20 s, 52 turns, $5.01 (list price), 2,692 lines, **60,860-byte `.wasm`, 0 crates, 8/8 tests**. In Chrome on the GB10 GPU: 55.8 FPS at 100k agents and 60 FPS at 200k, with a 3.4 ms / 7.4 ms average WASM step. Full table and caveats in [results.md](results.md).

## Run it locally

```bash
cd src
source ~/.cargo/env                       # needs the wasm32-unknown-unknown target
cargo build --target wasm32-unknown-unknown --release
cp target/wasm32-unknown-unknown/release/city.wasm web/city.wasm   # or use the committed one
cd web && python3 -m http.server 8000     # open http://localhost:8000
```

`cargo test` runs the 8 tests. `node bench_node.mjs` times the pure WASM step at 10k/50k/100k/200k. Controls: left click/drag on a road toggles roadblocks, right/middle/Shift-drag pans, the wheel zooms, F resets the view. See [src/README.md](src/README.md) (written by Claude Code) for the full API.

## Layout

- `src/`: the exact project Claude Code wrote (Rust, tests, web app, compiled `web/city.wasm`, `bench_node.mjs`, its own `tools/browser_check.mjs`, its `README.md`, and the `PROMPT.md` it was given)
- `logs/`: Claude run result JSON + timing, full stream log (`claude_stream.jsonl.gz`, with the init event that lists local config removed), Chrome GPU benchmark JSON, Node benchmark output, recording-take metrics
- `scripts/`: the Playwright recording driver, Chrome benchmark runner, compositing script and caption text
- `media/`: `demo.mp4`, `demo.gif`, `hero.png`
