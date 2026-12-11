# godot-mcp-orbital-mech: one Claude Code prompt + the Godot MCP → a playable 3D mech game, zero assets

![Orbital Mech Extraction demo](media/demo.gif)

**Full 1080p60 video (25 s, audio):** [media/demo_gh.mp4](media/demo_gh.mp4) · **Play the Web build live:** https://mikestangdevs.github.io/lab/experiments/2026-12-11-godot-mcp-orbital-mech/src/web/ (single-threaded Godot 4.8 Web export, Compatibility renderer, 32 MB `.wasm`, WASD + mouse, touch controls on phones, untested on a real phone)

| | |
|---|---|
| ![hero](media/hero.png) | ![orbital strike](media/shot_orbital.png) |
| ![railgun](media/shot_railgun.png) | ![mech close-up](media/shot_mech.png) |

## Question

Can Claude Code (Opus 5.5), driving the **Godot MCP server**, build a game that looks like a real indie trailer frame, from an empty folder, with **zero imported assets** (every mesh, shader, particle, sound and scene procedural), in one prompt plus one polish prompt and no human code edits?

## Setup

- **Game:** *Orbital Mech Extraction*: twilight red-canyon 3D mech shooter. Over-the-shoulder heavy mech with IK legs, railgun, jump jets and an orbital strike, drone swarms, 3:00 extraction timer, procedural audio, touch controls on web. About 2,700 lines of GDScript plus 8 shaders and 2 scenes.
- **Agent:** Claude Code 2.1.345, `claude-opus-5-5`, `claude -p --dangerously-skip-permissions`, session resumed once (`--resume`) for pass 2. Prompts verbatim: [prompts/PROMPT.md](prompts/PROMPT.md), [prompts/PROMPT2.md](prompts/PROMPT2.md).
- **Pass 1:** the full game spec, with a 25-minute soft budget written into the prompt. **Pass 2:** the budget lifted, "deep polish", plus specific notes from my review of one pass-1 frame (hide the Movie Maker FPS readout, "mech still reads as stacked boxes").
- **Godot MCP:** [Coding-Solo/godot-mcp](https://github.com/Coding-Solo/godot-mcp) @ `1209744fad78f3998f98c7394fd0f6ef50da5281` (package 0.1.1, 14 tools). Config: [scripts/mcp.json](scripts/mcp.json).
- **Engine:** Godot `4.8.stable.official.6b1d9928d` (arm64 Linux, 128,190,128 B binary). Forward+ on Vulkan 1.4.312 for the video; the web export uses Godot's Compatibility renderer (WebGL 2.0).
- **Hardware:** NVIDIA DGX Spark (GB10), aarch64, 9 cores, 121 GB RAM; a shared host (load average 28 during the final bench). Display via Xvfb `:77` at 1920×1080 (no root; Xvfb extracted from the Ubuntu arm64 .deb).
- **Video:** Godot Movie Maker, 1920×1080 @ 60 fps, `--quit-after 1500 -- --demo` (a scripted but real in-engine run of the game, not a pre-render), 1500 frames recorded with a locked 60 fps timeline (a fixed timestep, so output is 60 fps whatever the host load).
- **Seed:** fixed in-game RNG; two independent movie runs by the agent produced byte-identical frames for 16 sampled frames (per its [NOTES](src/NOTES.md)).
- **Scripts:** [scripts/](scripts/) (`go.sh` pass 1, `chain.sh` pass 2 + capture, `capture.sh` movie/bench/web export/Chromium test, `stats.py` exact stats).

## Headline numbers

| | Pass 1 | Pass 2 | Total |
|---|---:|---:|---:|
| Wall time | 23 m 38 s | 69 m 00 s | **92 m 39 s** |
| Turns | 56 | 95 | **151** |
| Output tokens (thinking inside) | 88,229 (22,250) | 138,768 (42,464) | **226,997 (64,714)** |
| Cache-read tokens | 4,902,958 | 23,454,848 | 28,357,806 |
| List cost | $4.01 | $12.05 (total − pass 1) | **$16.06** |

- **`mcp__godot__*` calls: 17 of 149 tool calls (11.4%)**: 9 of 55 in pass 1, 8 of 94 in pass 2. The other 132 were `Bash` (92), `Read` (36), `Write`, `ToolSearch`, `TaskStop`. The agent used the MCP for scene scaffolding (`create_scene` ×2, `add_node` ×9) and run/debug-output/stop checks (×3 each). All GDScript and shaders were written with plain file tools, and frames were rendered by calling the Godot binary directly. See [results.md](results.md).
- **Demo:** 1500/1500 frames, 1920×1080, 60 fps, 25.000 s, H.264 + AAC audio.
- **Bench (final run after pass 2, real time, vsync off, 1080p, shared host):** `avg_fps=89.6 min_fps=10.1`. Not a locked 60 under load. See caveats.
- **Web export:** `export rc=0`, `index.wasm` 32,012,415 B; loads and runs in headless Chromium (WebGL 2.0), HUD shows `FPS 60`.

Everything else (per-pass table, visual findings, caveats, log links): **[results.md](results.md)**.
