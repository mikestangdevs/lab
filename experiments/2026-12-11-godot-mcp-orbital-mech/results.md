# Results: godot-mcp-orbital-mech (2026-12-11)

Source for the quote post: https://x.com/rewind02/status/2110309991919853638

## What was run

One Claude Code session (`claude-opus-5-5`, Claude Code 2.1.345) with the Godot MCP server attached, in an empty Godot 4.8 project folder on a DGX Spark. Pass 1: the full game spec ([prompts/PROMPT.md](prompts/PROMPT.md)). Pass 2: the same session resumed with a deep-polish prompt ([prompts/PROMPT2.md](prompts/PROMPT2.md)). Afterwards a fixed script ([scripts/capture.sh](scripts/capture.sh)) recorded the video, ran the bench, exported to Web and tested it in headless Chromium. No human code edits, no downloaded assets.

## Exact numbers

Computed by [scripts/stats.py](scripts/stats.py) from [logs/stream.jsonl.gz](logs/stream.jsonl.gz) and [logs/stream2.jsonl.gz](logs/stream2.jsonl.gz) (output: [logs/stats.txt](logs/stats.txt)).

| Metric | Pass 1 | Pass 2 | Total |
|---|---:|---:|---:|
| Wall time (timing files) | 1,418.6 s (23 m 38 s) | 4,140.8 s (69 m 00 s) | 5,559.4 s (92 m 39 s) |
| Turns | 56 | 95 | 151 |
| Output tokens | 88,229 | 138,768 | 226,997 |
| of which thinking | 22,250 | 42,464 | 64,714 |
| Cache-read input tokens | 4,902,958 | 23,454,848 | 28,357,806 |
| Cache-creation tokens (1 h) | 157,883 | 573,449 | 731,332 |
| Uncached input tokens | 84 | 162 | 246 |
| List cost (USD) | 4.0086 | 12.0545 | 16.0631 |
| Tool calls | 55 | 94 | 149 |
| `mcp__godot__*` calls | 9 | 8 | 17 |

**Cost note.** Pass 2's `result` line reports `total_cost_usd` 16.0631 and a `modelUsage` whose token counts equal pass 1 + pass 2 exactly (e.g. 226,997 output), so it is cumulative across the resumed session. Pass 1's own result is 4.0086, so pass 2 alone is derived as 16.0631 − 4.0086 = 12.0545. "List cost" is Claude Code's own list-price estimate (`costBasis: list`), not a bill, and the work ran on a subscription.

**Tool-call breakdown**

| Tool | Pass 1 | Pass 2 | Total |
|---|---:|---:|---:|
| `Bash` | 29 | 63 | 92 |
| `Read` | 14 | 22 | 36 |
| `mcp__godot__add_node` | 5 | 4 | 9 |
| `mcp__godot__create_scene` | 1 | 1 | 2 |
| `mcp__godot__run_project` | 1 | 1 | 2 |
| `mcp__godot__get_debug_output` | 1 | 1 | 2 |
| `mcp__godot__stop_project` | 1 | 1 | 2 |
| `ToolSearch` | 2 | 0 | 2 |
| `TaskStop` | 1 | 0 | 1 |
| `Write` | 0 | 1 | 1 |
| **Total** | **55** | **94** | **149** |

Where the "(Godot MCP)" label overstates: the MCP produced 2 scene files (`main.tscn` is 15 lines, `mech_viewer.tscn` 12 lines) and a handful of run/debug checks. The other ~2,700 lines of GDScript and the 8 shaders were written by `Bash`/`Write`/`Read` file work, and every rendered frame came from the agent invoking the Godot binary directly (Movie Maker). The MCP has no set-script operation, so scripts were attached by editing the `.tscn` text. (From the agent's own [NOTES.md](src/NOTES.md).) Run/debug via MCP did catch 4 GDScript warnings that were then fixed.

**Engine, video, bench, web**

| Item | Value | Log |
|---|---|---|
| Godot binary | `4.8.stable.official.6b1d9928d`, 128,190,128 B | [phase 1 smoke](#caveats) |
| Renderer (video) | Vulkan 1.4.312, Forward+, NVIDIA GB10 | [logs/movie.log](logs/movie.log) |
| Movie | 1500 frames, 1920×1080 @ 60 fps, recorded in 48 s (52% of real time); CPU 0.91 ms/frame, GPU 2.85 ms/frame | [logs/movie.log](logs/movie.log) |
| `demo_gh.mp4` | 1920×1080 H.264, 1500 frames read, 60 fps, 25.000 s, AAC audio stream present, 12,257,562 B (crf 27, capped 4 Mbit/s); no duplicate frames (ffmpeg mpdecimate kept 1500 of 1500) | ffprobe, this folder |
| Bench (final, post pass 2) | `BENCH avg_fps=89.6 min_fps=10.1 frames=1910`, load avg 28.12 | [logs/bench.log](logs/bench.log) |
| Bench (the agent's own runs, per NOTES) | avg 102.9 / 103.3 / 87.8; min 9.5 / 8.8 / 13.3 | [src/NOTES.md](src/NOTES.md) |
| Web export | `export rc=0`; `index.wasm` 32,012,415 B, `index.pck` 127,020 B, `index.js` 282,807 B (all well under GitHub's 100 MB limit) | [logs/export.log](logs/export.log) |
| Web test (live Pages URL, 25 s) | same URL as the link in the README, loaded in headless Chromium from the Spark after deploy: renders, HUD `FPS 59`, drones attacking (hull 58%), same warnings plus 16 AudioContext-needs-a-gesture warnings | [logs/webtest_live.log](logs/webtest_live.log), [media/web_live.png](media/web_live.png) |
| Web test (local, pre-deploy) | headless Chromium (ANGLE, WebGL 2.0, Compatibility renderer, single-threaded, Emscripten 6.0.12): scene renders, HUD reads `FPS 60`; 1 Godot warning ("play a sample from a stream that cannot be sampled"), 1 expected page error (Pointer Lock needs a user gesture) | [logs/webtest.log](logs/webtest.log), [media/web.png](media/web.png) |

## Visual findings (honest)

I looked at the hero, mech, railgun and orbital stills, the web capture, a 12-frame contact sheet across the video and frame 1480.

- **What works:** at a glance these read as a stylised low-poly indie-game trailer, not programmer art. Strong colour direction (twilight magenta-to-orange haze, banded strata, glowing fissures), a believable ringed planet and twin moons, volumetric god-ray beacon, layered depth, a legible HUD (compass tape, extraction timer, hull, railgun and orbital bars) and real bloom. The railgun shot (shockwave rings, lock-on brackets, sparks) and the orbital strike (white-out beam, ground shock ring) are the money frames. The video is smooth at 60 fps, with no duplicate or black frames in the 1500.
- **What doesn't:** the whole thing is one orange palette. The mech is still low-poly hard-surface: in the close-up (`shot_mech.png`) the railgun hides most of the torso and the framing is awkward, and in the web capture the mech reads as stacked boxes. Terrain is faceted low-poly, not high-detail. The web build loses volumetric fog and SSAO (Compatibility renderer) and looks noticeably flatter and darker than the Forward+ video. The orbital strike whites out much of the frame for roughly 0.3–0.5 s, which is intentional but harsh.
- **Against the bar** "real, super-polished 3D game, flawless visual and interactive polish, smooth mobile playability": the video clears "this looks like a real game trailer". The web build and the mech close-up do not clear "flawless", and mobile playability is untested (touch controls exist but I never ran them on a phone). Fine as a clip, not a "playable AAA-looking game in your browser" claim.

## Caveats

- **n = 1.** One Claude Code session, two passes. No comparison arm, so this is a build showcase, not a benchmark of models or harnesses.
- **Shared host:** GB10 box with other jobs (load avg 28 at final bench). The bench (89.6 avg, 10.1 min) is not a locked-60 gameplay claim; the video itself is locked 60 fps by the fixed timestep, and the in-game CPU load is the bottleneck (GPU ~3 ms/frame).
- **Web build only tested in headless Chromium** (software-friendly ANGLE path), one 15 s screenshot. No Safari/Firefox/mobile test. The "FPS 60" in the HUD is the browser's readout on that headless run, not a mobile number. Browsers need a click for Pointer Lock and audio.
- **Pass 2's prompt included my notes** from reviewing one pass-1 frame, so it is not a fully hands-off second pass. Pass 1's prompt had a 25-minute budget (it used 23 m 38 s); pass 2 had none (only a 90-minute hang ceiling; it used 69 m).
- **Session also had unrelated MCP servers loaded** (linear, claude.ai Drive/Docs; see the init line in the stream logs). None was called; the only `mcp__*` tool calls are `mcp__godot__*`.
- **Stale line in NOTES.md:** [src/NOTES.md](src/NOTES.md) was written by the agent before capture and says "the Web export was not run" and gives a 102.9 fps bench; the export was run afterwards by `capture.sh` (see [logs/export.log](logs/export.log)) and the final bench is 89.6. I left the agent's file untouched.
- Phase 1 smoke (Godot 4.8 arm64 runs, SHA-512 matched the official release, Movie Maker needs a real GPU display so `--headless` can't record) was done on the Spark before the run; Claude Code's earlier smoke of the MCP (9 turns, $0.228) is not included in the numbers above.
- Source is in [src/](src/) (no `_shots/` frame dumps, no `.godot/` cache). Logs: [logs/](logs/).

## Files

- Video: [media/demo_gh.mp4](media/demo_gh.mp4), [media/demo.gif](media/demo.gif) (10 s clip, 640 px)
- Stills: [hero](media/hero.png) (frame 150), [mech](media/shot_mech.png) (400), [railgun](media/shot_railgun.png) (700), [orbital](media/shot_orbital.png) (985), [web capture](media/web.png)
- Logs: [stream.jsonl.gz](logs/stream.jsonl.gz), [stream2.jsonl.gz](logs/stream2.jsonl.gz), [timing.txt](logs/timing.txt), [timing2.txt](logs/timing2.txt), [bench.log](logs/bench.log), [movie.log](logs/movie.log), [export.log](logs/export.log), [webtest.log](logs/webtest.log), [import.log](logs/import.log), [stats.txt](logs/stats.txt)
