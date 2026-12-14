# lab

Reproducible experiments on AI coding agents, models, harnesses and dev tools. Each experiment lives in `experiments/<YYYY-MM-DD>-<slug>/`. Its `README.md` is the pre-registered plan (committed before counted runs) naming the question, contenders, tasks, scoring rule and budgets. Alongside it are `results.md`, `scripts/`, `data/` (per-run outputs and compressed logs), and `shots/` or `images/`. Tool and model versions, commit SHAs and hardware are pinned so every run can be repeated. No secrets are ever committed here.

## Latest: claude-streamer-mode: `streamer claude` blacks out your keys on stream, while Claude Code keeps using them

A small open-source streamer mode for Claude Code (Python stdlib), riding this week's xQc near-leak. It has three parts: a pty wrapper that redacts keys, `.env` values, emails, IPs and your home path on screen as same-width `████`; PreToolUse hooks that block `printenv`/`env`/`~/.ssh`/`~/.aws` reads while live; and a `/streamer on|off` toggle with a `🔴 LIVE` statusline badge. The demo is one real Claude Code 2.1.345 (Opus 5.5) take, screen-recorded at 1080p60. Claude runs `cat .env` and all 4 FAKE keys render as blocks, yet the local mock API returns **200** with the real key. Then `printenv` gets blocked by the hook, then the toggle flips. Leak check: the full keys appeared 8× in Claude's raw output and **0×** on screen (0 key fragments across about 220 rendered screen states). 25/25 unit tests.

Code, install, limits: [experiments/2026-12-14-claude-streamer-mode](experiments/2026-12-14-claude-streamer-mode/) ([results](experiments/2026-12-14-claude-streamer-mode/results.md)) · MP4: [demo.mp4](experiments/2026-12-14-claude-streamer-mode/media/demo.mp4)

![streamer mode demo](experiments/2026-12-14-claude-streamer-mode/media/demo.gif)

## Recent: godot-mcp-orbital-mech: one Claude Code prompt + the Godot MCP → a playable 3D mech game with zero imported assets

**Play it live (Web build):** https://mikestangdevs.github.io/lab/experiments/2026-12-11-godot-mcp-orbital-mech/src/web/

Claude Code (Opus 5.5) drove the Godot MCP server to build *Orbital Mech Extraction* from an empty folder: a twilight-canyon 3D mech shooter with IK-walking mech, railgun, jump jets, orbital strike, drone swarms, procedural audio and touch controls. About 2,700 lines of GDScript, 8 shaders, **no assets, no human code edits**. Two passes: 92 m 39 s, 151 turns, 226,997 output tokens, $16.06 list. Only **17 of 149 tool calls (11.4%) went through `mcp__godot__*`**. The rest were Bash/Read file work and direct Godot binary calls. Recorded in-engine at 1920×1080, 1500/1500 frames at 60 fps. Web export: 32 MB `.wasm`. Final bench on the shared GB10: `avg_fps=89.6 min_fps=10.1`.

Numbers, visual verdict, caveats: [experiments/2026-12-11-godot-mcp-orbital-mech](experiments/2026-12-11-godot-mcp-orbital-mech/) ([results](experiments/2026-12-11-godot-mcp-orbital-mech/results.md)) · Gameplay MP4 (real third-person play, scripted inputs, 1080p60): [gameplay_gh.mp4](experiments/2026-12-11-godot-mcp-orbital-mech/media/gameplay_gh.mp4) · Trailer cut: [demo_gh.mp4](experiments/2026-12-11-godot-mcp-orbital-mech/media/demo_gh.mp4)

![Orbital Mech Extraction gameplay](experiments/2026-12-11-godot-mcp-orbital-mech/media/gameplay.gif)

## Recent: wasm-100k-city-sim: two Claude Code prompts → a 100,000-car 3D night city in ~60 KB of zero-crate Rust→WASM

**Play it live:** https://mikestangdevs.github.io/lab/experiments/2026-12-11-wasm-100k-city-sim/src/web/

Two autonomous Claude Code sessions (Opus 5.5, no human code edits). Pass 1 built the physics sim: 24×16 grid, IDM car-following, signals, roadblocks with rerouting. Pass 2 swapped in a 3D night-city WebGL2 renderer with HDR bloom: about 11,200 lit buildings and 100k–200k cars as headlights and brake lights. Totals: 67 m 48 s, 141 turns, $13.61 list price. **61,070-byte `.wasm`, 0 imports, 0 crates, 9/9 tests.** Claude's Chrome benchmark on a DGX Spark GB10 at 1920×1000 with bloom: 57.6 FPS at 100k agents and 56.2 FPS at 200k. The demo is a real live in-browser capture, which only managed 37.8 FPS (encoder-limited) on the shared host (details in results).

Code, numbers, caveats: [experiments/2026-12-11-wasm-100k-city-sim](experiments/2026-12-11-wasm-100k-city-sim/) · MP4: [demo.mp4](experiments/2026-12-11-wasm-100k-city-sim/media/demo.mp4)

![wasm-100k-city-sim 3D night city](experiments/2026-12-11-wasm-100k-city-sim/media/demo.gif)

## Recent: civic-spend-audit — Claude Code skill that audits public spending CSVs for statistical anomalies

`/civic-spend-audit <csv-path-or-url>` runs a zero-dependency Python script over any city or government spending CSV and flags three classic audit patterns: threshold cliffs and split purchases, captive single-cardholder or single-department vendors, and weekend / holiday / round-dollar / burst patterns. Individuals are redacted by default. **anomaly ≠ fraud**: every flag is a statistical pattern in public data worth a closer look, never an accusation.

Run on the City of Austin purchasing-card dataset ([`qtgj-aaqy`](https://data.austintexas.gov/d/qtgj-aaqy), 17,199 rows, $8.31M): 33 purchases just under $5,000 vs 15 just over (2.2x, the only one of four limits with a cliff), 221 same-buyer same-vendor split-pattern clusters ($832,716), 10 of 75 qualifying vendors paid by exactly one cardholder. Real screen recording: real Claude Code in a real terminal, then the real report in Chrome.

Install, numbers, caveats: [experiments/2026-12-10-civic-spend-audit](experiments/2026-12-10-civic-spend-audit/) · Full MP4: [demo.mp4](experiments/2026-12-10-civic-spend-audit/demo.mp4)

![civic-spend-audit live demo](experiments/2026-12-10-civic-spend-audit/demo.gif)

![Austin audit summary](experiments/2026-12-10-civic-spend-audit/summary-card.png)

## Recent: repo-to-artifact — any repo into a remixable "Make your own" page

A Claude Code skill. `/repo-to-artifact <path-or-github-url>` turns a repo into a single-file interactive page with a **Make your own** button; type a remix prompt and a real `claude -p` rewrites the page live. Engine repos drive the real engine. Demo: [`wrong-nebula/sculta`](https://github.com/wrong-nebula/sculta) (pure-Rust 3D modeling engine) became a live Sculta-Pipe studio running the real `sculta.wasm` in the tab, then one remix prompt turned it into a parametric 3D-printable enclosure generator whose 1-click STL comes straight from the engine. Real screen recording, waits sped up and labelled on screen.

Install, how it works, caveats: [experiments/2026-12-09-repo-to-artifact](experiments/2026-12-09-repo-to-artifact/) · Full MP4: [demo.mp4](experiments/2026-12-09-repo-to-artifact/demo.mp4)

## Recent: xqc-proof — Claude Code Burn-Alert Statusline & Hook

Single-file Python 3 statusline + hook that watches live Claude Code session `$` burn and fast-mode / extra-credit usage, firing a flashing red terminal takeover when tripped.

Setup, script, notes: [experiments/2026-12-09-xqc-proof](experiments/2026-12-09-xqc-proof/) · Demo: [demo.mp4](experiments/2026-12-09-xqc-proof/demo.mp4)

## Recent: Clone Race — Muse Ember 1.1 vs Claude Opus 5.5 (Round 2)

Given one screenshot of `github.com/torvalds/linux` (1440×900, logged out), build a working single-file clone from scratch.

- **Round 2 (OpenCode output cap raised from 32k default to 270k for Ember; Opus untouched):** Muse Ember 1.1 shipped **3/3** runs, averaging **5.45% pixels off** (0.8664 SSIM, **35/36** features, 8.1 min/run) vs Claude Opus 5.5 at **6.97% pixels off** (0.8083 SSIM, **31/36** features, 2.2 min/run). Every Ember run landed closer to the original than every Opus run on full-res pixel diff and SSIM.
- **Round 1 (out-of-the-box defaults):** 2 of 3 Ember runs died mid-write at OpenCode's default 32k per-response output cap; the 1 run that finished scored 3.55% pixels off (11/12 features). Opus shipped 3/3.

Full write-up, caveats, and raw logs: [experiments/2026-12-09-clone-race/results.md](experiments/2026-12-09-clone-race/results.md)

![Clone Race Round 2 side-by-side](experiments/2026-12-09-clone-race/shots/side-by-side-r2.png)

## Experiments

| Date | Experiment | Summary | Link |
|---|---|---|---|
| 2026-12-14 | claude-streamer-mode: pty redaction + guard hooks + /streamer toggle for Claude Code | Real 1080p60 take (Claude Code 2.1.345, Opus 5.5): `cat .env` → 4 FAKE keys rendered `████`, mock API still 200 with the real key, `printenv` blocked by a PreToolUse hook, `/streamer off/on` flips the statusline. Full keys 8× in Claude's raw output, 0× on screen. 25/25 tests. | [experiments/2026-12-14-claude-streamer-mode](experiments/2026-12-14-claude-streamer-mode/) ([demo](experiments/2026-12-14-claude-streamer-mode/media/demo.mp4)) |
| 2026-12-11 | godot-mcp-orbital-mech: Claude Code + Godot MCP build a 3D mech game with zero assets | Opus 5.5, 2 passes, 92 m 39 s / 151 turns / $16.06 list: ~2,700 lines GDScript, 1080p60 in-engine demo (1500/1500 frames), 32 MB Web export. 17 of 149 tool calls (11.4%) were Godot MCP. [Play live](https://mikestangdevs.github.io/lab/experiments/2026-12-11-godot-mcp-orbital-mech/src/web/) | [experiments/2026-12-11-godot-mcp-orbital-mech](experiments/2026-12-11-godot-mcp-orbital-mech/) ([results](experiments/2026-12-11-godot-mcp-orbital-mech/results.md)) |
| 2026-12-11 | wasm-100k-city-sim: two Claude Code prompts build a 100k-car zero-crate Rust→WASM 3D night city | Opus 5.5, 2 passes (2D sim, then 3D + bloom renderer), 67 m 48 s / 141 turns / $13.61 list: 61,070-byte wasm, 0 imports, 0 crates, 9/9 tests. GB10 Chrome 1920×1000 with bloom: 57.6 FPS at 100k, 56.2 FPS at 200k. [Play live](https://mikestangdevs.github.io/lab/experiments/2026-12-11-wasm-100k-city-sim/src/web/) | [experiments/2026-12-11-wasm-100k-city-sim](experiments/2026-12-11-wasm-100k-city-sim/) ([demo](experiments/2026-12-11-wasm-100k-city-sim/media/demo.mp4)) |
| 2026-12-10 | civic-spend-audit: Claude Code skill that audits public spending CSVs for anomalies | `/civic-spend-audit <csv>` flags threshold cliffs and split purchases, captive single-cardholder/department vendors, and weekend/holiday/round-dollar/burst patterns (anomaly ≠ fraud, individuals redacted). On City of Austin p-card data (17,199 rows, $8.31M): 33 purchases under $5,000 vs 15 over (2.2x), 221 split-pattern clusters ($832,716), 10 of 75 vendors paid by exactly one cardholder. | [experiments/2026-12-10-civic-spend-audit](experiments/2026-12-10-civic-spend-audit/) ([demo](experiments/2026-12-10-civic-spend-audit/demo.mp4)) |
| 2026-12-09 | repo-to-artifact: Claude Code skill that turns any repo into a remixable page | `/repo-to-artifact <path-or-url>` writes a single-file interactive page with a "Make your own" button; a real `claude -p` remix rewrites it live. Demo: `wrong-nebula/sculta` to a live studio on the real `sculta.wasm` (3m42s), remixed into a parametric enclosure generator with real STL export (~6m55s). | [experiments/2026-12-09-repo-to-artifact](experiments/2026-12-09-repo-to-artifact/) ([demo](experiments/2026-12-09-repo-to-artifact/demo.mp4)) |
| 2026-12-09 | xqc-proof: Claude Code burn-alert statusline & hook | Single-file Python 3 statusline + hook that tracks live session `$` burn and fast-mode/extra-credit usage, firing a flashing red terminal takeover when tripped. | [experiments/2026-12-09-xqc-proof](experiments/2026-12-09-xqc-proof/) ([demo](experiments/2026-12-09-xqc-proof/demo.mp4)) |
| 2026-12-09 | Clone race: Muse Ember 1.1 vs Claude Opus 5.5 | Screenshot-to-working-clone of `github.com/torvalds/linux` (3 runs each). Round 2 (Ember cap raised to 270k): Ember 3/3 shipped, 5.45% mean px diff (35/36 features, 8.1 min) vs Opus 6.97% (31/36 features, 2.2 min). | [experiments/2026-12-09-clone-race](experiments/2026-12-09-clone-race/) ([results](experiments/2026-12-09-clone-race/results.md)) |
| 2026-12-08 | Claude Code Wrapped | Spotify Wrapped for Claude Code logs: one command renders a shareable 1080×1350 card. Run on the Spark's 4,635 log files: 435 sessions, 620.8 active hours, 63.1B tokens (Aug 22 – Dec 8). | [experiments/2026-12-08-claude-code-wrapped](experiments/2026-12-08-claude-code-wrapped/) ([results](experiments/2026-12-08-claude-code-wrapped/results.md)) |
| 2026-12-07 | Hard shootout: DeepSeek V4.1 Flash across 4 harnesses vs Claude Opus 5.5 | 10 real bugs × 3 runs per arm (150 runs). Opus 14/30. DeepSeek 12/30 (OpenCode, Claude Code), 11/30 (Hermes), 10/30 (FreeHand). On the 7 cleanest tasks, OpenCode and Claude Code tie Opus at 11/21. Opus's whole lead comes from one bug (`tinydb-658`). | [experiments/2026-12-07-hard-shootout](experiments/2026-12-07-hard-shootout/) ([results](experiments/2026-12-07-hard-shootout/results.md)) |
| 2026-12-07 | SubQ Savant 1.4 (OpenCode) vs Sonnet 5.5 (Claude Code) | 10 fresh bugs in big Python codebases × 3 runs per arm, maintainers' hidden tests. SubQ 13/30 vs Sonnet 12/30 (tied), with SubQ using 11x more median output tokens per run (22,354 vs 1,973). | [experiments/2026-12-07-subq-vs-sonnet](experiments/2026-12-07-subq-vs-sonnet/) ([results](experiments/2026-12-07-subq-vs-sonnet/results.md)) |
| 2026-12-07 | Text to STL: do coding agents make accessories that actually fit? | 30 runs (Sonnet 5.5 · Claude Code vs DeepSeek V4.1 Flash · OpenCode) graded against Apple's dimensional drawings: 23 printable STLs, 1 fits (Sonnet 1/15, DeepSeek 0/15). The SubQ arm was blocked. | [experiments/2026-12-07-text-to-stl](experiments/2026-12-07-text-to-stl/) ([results](experiments/2026-12-07-text-to-stl/results.md)) |
| 2026-12-07 | buzzcheck: is it a software factory, or software? | CLI that counts buzzwords in a repo's docs vs real checks (lint, types, tests, CI gates, pre-commit). 9 runs on 8 repos; this repo scored 69 buzzwords to 1 check. | [experiments/2026-12-07-buzzcheck](experiments/2026-12-07-buzzcheck/) ([results](experiments/2026-12-07-buzzcheck/results.md)) |

## Layout

Every experiment goes through [PUBLISH_CHECKLIST.md](PUBLISH_CHECKLIST.md) before it is published.

```
experiments/<date>-<slug>/
  README.md      plan, pre-registered before any counted run
  results.md     results, caveats, leak review
  scripts/       runner, grader, analysis
  tasks/         task packets (prompt, Dockerfile, hidden tests, gold patch)
  data/          per-run results and diffs, compressed logs
  shots/ images/ rendered screenshots, charts and the code that produces them
```
