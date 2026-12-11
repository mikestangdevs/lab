# godot-mcp-orbital-mech: one Claude Code prompt + the Godot MCP → a playable 3D mech game, zero assets

![Orbital Mech Extraction gameplay](media/gameplay.gif)

**Gameplay video, 1080p60, 25 s, audio:** [media/gameplay_gh.mp4](media/gameplay_gh.mp4). This is real third-person play: the normal over-the-shoulder game camera and HUD the whole time, no letterbox, no title card, no cuts. Inputs are scripted (`--gameplay-rec`: WASD, Shift, Space, mouse-look, left-click, Q, all sent as real input events through the normal game loop), not a human at the keyboard. See [Gameplay capture](#gameplay-capture). Cinematic trailer cut (secondary): [media/demo_gh.mp4](media/demo_gh.mp4) · **Play the Web build live:** https://mikestangdevs.github.io/lab/experiments/2026-12-11-godot-mcp-orbital-mech/src/web/ (single-threaded Godot 4.8 Web export, Compatibility renderer, 32 MB `.wasm`, WASD + mouse, touch controls on phones, untested on a real phone)

| | |
|---|---|
| ![hero](media/hero.png) | ![orbital strike](media/shot_orbital.png) |
| ![railgun](media/shot_railgun.png) | ![mech close-up](media/shot_mech.png) |

## Gameplay capture

Made after the trailer cut, because the first video read like an ad. This pass is gameplay only.

- **Run:** `scripts/rec_gameplay.sh 1500 gameplay 1920x1080` → Godot 4.8 Movie Maker, `--rendering-driver vulkan --write-movie rec/gameplay.avi --fixed-fps 60 --quit-after 1500 -- --gameplay-rec`. Output: 1500/1500 frames at 1920×1080, 60 fps, 25.000 s, 48 kHz PCM audio. `mpdecimate` keeps all 1500 frames (no duplicates).
- **What `--gameplay-rec` changes:** [scripts/gameplay-rec.patch](scripts/gameplay-rec.patch), written by lab (a human-side capture harness, not the agent). It adds `_gp_inputs()`, which presses WASD toward a waypoint down the canyon relative to the camera and holds Shift in three bursts. It taps Space twice for jump-jets, and it moves the mouse with smoothed motion events toward the live drone nearest the crosshair. It holds left-click only while the game's own lock-on is active, and it taps Q once while looking at the ground under the wave-2 cluster. Two gameplay tweaks apply in this mode only: wave 1 spawns at 0.2 s instead of 6 s, and waves come every 8 s instead of 24 s, so a 25-second clip has action. The patch also hides the HUD FPS readout whenever Movie Maker is recording, because it shows encode speed, not game speed. Normal play and `--demo` are unchanged. The web build in `src/web/` and the agent's code in `src/` are the untouched agent output. The patch was applied only on the capture machine.
- **Per-second state log:** [logs/gameplay.log.gz](logs/gameplay.log.gz). It ends at 16 kills and 1 orbital strike (4 drones killed in one hit at 13.8 s). Hull goes 100% → 58%, and waves 1–3 spawn plus wave 4 inbound. Damage is real: the drones shoot back.
- **Known game-side HUD quirks visible in the clip (agent bugs, left as-is):** the timer reads `02:60.0` on the first frame. The wave counter is one ahead of the "WAVE NN INBOUND" banner.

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
