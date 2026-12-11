# ORBITAL MECH EXTRACTION — Godot 4.8 (GDScript, Forward+)

Everything is procedural: meshes (chamfered armor via SurfaceTool, terraced mesas, sculpted rocks), shaders, particles, sky, HUD and audio. There are no imported assets and nothing was downloaded.

## Run
| Command | What |
|---|---|
| `godot --path .` | play |
| `DISPLAY=:77 $G --path . --write-movie _shots/f.png --fixed-fps 60 --quit-after 1500 -- --demo` | deterministic 25 s cinematic: exactly 1500 frames, then quits by itself |
| `$G --path . -- --bench` | same demo in real time, vsync off, prints `BENCH avg_fps=.. min_fps=.. frames=..` |
| `$G --path . -- --playtest` | automated normal-play test: injects real input events (WASD, Shift, Space, mouse-look, LMB, Q, Esc) and logs mech/weapon state every second |
| `$G --path . res://scenes/mech_viewer.tscn` | dev turntable: orbiting camera around the mech + a drone |
| `-- --bench --bench-debug` | bench plus per-second section timings, slow-frame list, p1/p5 |

## Controls (normal play)
| Input | Action |
|---|---|
| WASD | stride, relative to aim |
| Mouse | aim torso and railgun (over-the-shoulder camera) |
| Left Click | Railgun: 0.45 s charge, then a piercing beam with shockwave rings, recoil and shake. 34 heat per shot, locks above 70 |
| Space | Jump-jets (boost plus fiery plumes, dust slam and shockwave on landing) |
| Q / Right Click | Orbital Strike at the crosshair's ground point: 1.6 s red targeting laser, then a plasma beam from orbit (28 m kill radius, 14 s cooldown) |
| Shift | sprint |
| Esc | release the mouse (click to recapture) |
| Touch (web + touchscreen) | left 40% of the screen = virtual stick, right side drag = look, FIRE / JETS / ORBIT buttons |

Loop: survive escalating drone waves (one every 24 s) until the 3:00 extraction timer runs out, then be standing on the glowing LZ pad to extract. The pad also slowly repairs hull. The HUD shows a compass with a beacon bearing, an EXTRACT waypoint and the distance to the LZ. Hull 0 = destroyed, and the scene restarts.

## Architecture
- `main.tscn`: root `Main` (main.gd) + WorldEnvironment, Sun, Camera, UI (CanvasLayer), Audio (audio.gd). Built with the Godot MCP tools.
- `scripts/main.gd`: environment (sky shader, ACES, glow, height fog with purple aerial perspective, volumetric fog, SSAO, warm low sun plus cool fill, cool ambient) and world build:
  - canyon terrain and an outer ridge ring
  - 40 terraced mesas and 22 hoodoo spires
  - 3 MultiMesh rock variants (660 rocks)
  - drifting volumetric dust-bank FogVolumes
  - crashed supply pods, hex LZ pad with floodlights and the pulsing sky-beacon
  - dust-storm and wind-streak particles

  It also handles drones and bolts, the orbital strike state machine, gameplay, the over-shoulder camera, the **demo director** (scripted inputs + 6-shot cinematic camera), bench and playtest.
- `scripts/terrain.gd`: analytic canyon heightfield (FBM + cellular noise, terraced strata, a ridge across the canyon, flattened LZ). Shared by the mesh (260×260), foot planting, collision, camera anti-clip and ray-marching.
- `scripts/meshgen.gd`: `chamfer_box` (beveled, tapered, skewed armor plates with flat-shaded facets), `rock`, `mesa`, and `merge_static`, which collapses rigid part groups into one multi-surface mesh, so there are far fewer render instances (about 45 MeshInstances per drone become 1 body + 1 per leg).
- `scripts/mech.gd`: mech chassis:
  - armor: wedge torso with layered glacis plates, jutting cockpit pod with a wraparound amber visor, pauldrons with hazard stripes and nav lights
  - weapons: shoulder railgun (twin rails, 6 cyan charge coils, capacitor bank, muzzle brake) and a 3×3 missile pod
  - back: reactor backpack with vents and two flared jet nozzles with layered flame cones, particles and light
  - legs: reverse-joint legs with 2-bone IK, a hydraulic piston, a three-toed foot and a heel spur

  Walk cycle: alternating stepping with arc lift, toe roll, terrain-aligned feet, hip sway/roll, torso counter-roll, and a body spring bob on each footstep (dust plus thump plus camera kick).
- `scripts/drone.gd`: spider/skimmer drones: armored wedge carapace with dorsal spines, mandibles, a crimson eye cluster, glowing abdomen seam, red thruster flames, 4–6 twitching legs. They swoop off the rim on bezier arcs, orbit an anchor, bank, and fire plasma bolts. Merged prototype meshes are cached per variant, so a 14-drone spawn costs about one drone.
- `scripts/fx.gd`: pooled GPUParticles3D with fixed seeds (sparks, cyan sparks, fireballs, dust, debris, dark smoke, embers), layered additive beams with attack/grow, expanding shockwave rings, blast domes, scorch decals, pooled flash lights, camera shake.
- `scripts/audio.gd`: procedural audio. Wind and jet roar are synthesized live into an `AudioStreamGenerator`. One-shots (footstep, railgun charge and crack, orbital hum and bass drop, drone plasma, explosion, landing) are synthesized procedurally once at startup into in-memory `AudioStreamWAV`s and played through an 18-voice pool.
- `scripts/hud.gd`: custom `_draw()` HUD:
  - slanted scanline panels and segmented bars
  - letter-spaced FontVariation text
  - compass tape with beacon bearing, extraction timer and LZ distance
  - wave/hostiles/kills, railgun state and heat, orbital uplink
  - crosshair with charge arc, hit markers, lock brackets, rotating orbital reticle
  - damage vignette, letterbox, title cards

  **The FPS readout is hidden in `--demo`.** It shows in normal play and `--bench`.
- `scripts/touch.gd`: web touch controls. `scripts/mech_viewer.gd` + `scenes/mech_viewer.tscn`: turntable dev scene.
- `shaders/`:
  - `sky`: twilight gradient, sun, stars, lit cirrus streaks, banded ringed gas giant with terminator and ring shadow, twin cratered moons
  - `terrain`: tilted warped strata palette, ledge undercuts, desert-varnish streaks, dune ripples, gravel, sparse glowing fissures
  - `armor`: object-space panel lines, rivets, hazard stripes, roughness breakup
  - `dustfog`: fog-shader dust banks drifting with the wind
  - `fx_add`, `ring`, `particle`, `dust`
- Web / Compatibility: a `compat` flag (rendering method ≠ forward_plus, or the `web` feature) disables volumetric fog, SSAO and FogVolumes, raises the regular fog and switches glow to softlight. `export_presets.cfg` has the "Web" preset (single-threaded, no extensions, `../web/index.html`). The export was not run.

## Godot MCP tools used
- `create_scene`: `main.tscn` (pass 1) and `scenes/mech_viewer.tscn` (polish pass).
- `add_node`: main scene nodes (WorldEnvironment, Sun, Camera with fov/near/far, UI CanvasLayer, Audio). Viewer nodes: Camera (fov 40), KeyLight (shadows), Env, Turntable. Scripts were then attached by editing the .tscn, since the MCP server has no set-script operation.
- `run_project` / `get_debug_output` / `stop_project`: after the major changes, to run normal play and read runtime output. That surfaced 4 GDScript warnings (shadowed and unused variables), all fixed.
- Movie Maker, `--bench` and `--playtest` were run via the binary for frame capture and measurement.

## Best demo frames (final 1500-frame render)
- **Hero wide shot:** frames **~100–200**: mech dropping in on jets, then walking under the ringed planet, beacon and title card. Best: **150**.
- **Mech close-up:** frames **~380–420**: front three-quarter of the chassis, cyan railgun coils, visor, pistons, toes. Best: **400**.
- **Railgun shot:** frames **~687–705**: lock-on, beam into the swarm, muzzle shockwave rings, sparks. Best: **700**.
- **Orbital strike:** targeting laser **~855–945**, plasma beam lands **~948**, shockwaves and blast dome **~960–1010**, smoke column **~1040–1100**. Best: **985**.
- **Planet / canyon reveal:** frames **~1400–1499** (best **1480**).

## Performance (1920×1080, NVIDIA GB10, vsync off)
Latest: `BENCH avg_fps=102.9 min_fps=9.5 frames=2423`. Other final runs: `avg_fps=103.3 min_fps=8.8`, `avg_fps=87.8 min_fps=13.3`.
- GPU time is only ~3 ms/frame. The game is CPU-bound, and this machine was shared with heavy unrelated jobs during all measurements: load average 25–62 on 9 cores, and `/proc/pressure/cpu` showed tasks waiting for CPU ~49% of the time. One 28 s bench run logged ~70,000 involuntary context switches. Averages swing 78–104 fps with that load, and the isolated min-fps frames move from run to run (preemption stalls).
- Fixes from this pass:
  1. **Audio**: one-shots are now pre-rendered to WAV and mixed in C++. The per-sample GDScript mixer used up to 17 ms/frame during explosions.
  2. **Swarm-spawn hitch** (133 ms at t=6.1 s): fixed by caching the merged drone prototypes.
  3. **Instance count**: rigid part groups are merged into multi-surface meshes.
- Tried and reverted: the separate render thread. It gave no gain, and it is experimental and logs an error on exit.

## Determinism
Two independent Movie Maker runs produce byte-identical PNGs for all 16 sampled frames (0–1059, covering the railgun and orbital strike). Every run writes exactly 1500 frames (f00000000–f00001499), and no dark/black frames were found (darkest sampled frame mean luma 54, letterbox included).

## Known issues (honest)
- **Frame rate:** not a locked 60 under the current machine load. Avg ≈ 88–103 fps, but 1%-low frames dip below 60 because of CPU contention from other processes. On a quiet machine it measured avg 104 / min 50.
- **Compatibility / Web:** only smoke-tested via `--rendering-method gl_compatibility` on this box, where OpenGL is Mesa **llvmpipe (software)**, so it runs at only a few fps. It runs the demo and playtest without script errors and looks reasonable with regular fog, but it was not tested in a real browser and the Web export was not run (per instructions). Touch controls were not tested on a real touchscreen.
- **Orbital strike glare:** bloom whites out a large part of the frame for about 0.3–0.5 s. That's intentional ("blinding"), but strong.
- **Railgun muzzle:** the flash briefly hides the drones it targets for a few frames.
- **Mech look:** much improved (chamfered plates, panel shader, emissive trim), but still low-poly hard-surface. There are no normal maps or bevel-rounded curves, and the head sits partly behind the railgun from some angles.
- **Collision:** heightfield only. Mesas, spires and rocks have no collision, and drones don't avoid each other.
- **Camera anti-clip:** height-based only (no occlusion test against props). The demo shots were hand-checked for clipping.
