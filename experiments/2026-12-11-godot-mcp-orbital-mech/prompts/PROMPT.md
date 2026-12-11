# Build: ORBITAL MECH EXTRACTION (Godot 4.8, from scratch, in this folder)

You are in an empty Godot project folder: /home/hypermike/lab/godot-mcp-orbital-mech/project
Build an atmospheric, cinematic, genuinely playable 3D mech action game in Godot 4.8 (GDScript only, Forward+ renderer). Zero external assets: every mesh, material, shader, particle, sound and scene is procedural / authored by you. No downloads of any kind (no asset packs, no addons, no models).

The bar: a stranger scrolling X stops because a frame of this looks like a real, polished indie game trailer. Not programmer art, not gray boxes. Silhouettes, lighting, glow and motion sell it.

## Tools you have (use them)
- Godot MCP server (`mcp__godot__*`): create_scene, add_node, save_scene, load_sprite, run_project, get_debug_output, stop_project, get_project_info, get_godot_version, get_uid, update_project_uids. Use it for real work: create the .tscn scenes with create_scene/add_node, and after each major milestone run the game with run_project and read get_debug_output to catch script errors, then stop_project. Write GDScript/shader files with your normal file tools.
- Godot binary: /home/hypermike/lab/godot-mcp-orbital-mech/bin/Godot_v4.8-stable_linux.arm64 (alias it as $G). An X server with the real NVIDIA GB10 GPU (Vulkan) is on DISPLAY=:77 (1920x1080). Always `export DISPLAY=:77`.
- Screenshots / video of the REAL running game on the GPU: Godot Movie Maker. Example:
  `DISPLAY=:77 $G --path . --write-movie _shots/f.png --fixed-fps 60 --quit-after 900 -- --demo`
  writes _shots/f00000000.png ... (one PNG per frame, 1920x1080). Look at selected frames with your Read tool (e.g. every 60th frame). Delete frame dumps you no longer need (they are big). Keep `_shots/` excluded from export (add a `.gdignore` in it).
- Import after adding files: `$G --headless --import --path .`
- Parse/script check: `$G --headless --path . --quit-after 5 2>&1 | grep -iE "error|warn"`

## Game spec
1. Twilight alien red-dust canyon. Sculpted 3D canyon terrain (procedural heightmap mesh with noise, normals, vertex color/shader strata) with towering red-rock mesas and ridges, crashed supply pods, a glowing amber/cyan extraction landing pad with a tall pulsing vertical sky-beacon, drifting red dust-storm particles, twilight haze (fog + volumetric fog), and a huge ringed alien planet plus twin moons hanging low on the horizon (sky shader or big emissive meshes). Lighting: warm low sun rim light with shadows, pulsing beacon light, glowing lava/mineral fissures or outpost floodlights, ACES tonemapping, glow/bloom on in WorldEnvironment.
2. Playable heavy bipedal mech, 3rd-person over-the-shoulder. Sculpted articulated chassis built from many primitives/CSG-free meshes (cockpit visor with warm glow, armored torso, shoulder railgun and missile pod, reverse-joint legs with a real procedural walk cycle (IK-ish foot plants), footstep dust puffs, camera stomp bob, twin glowing jump-jet thrusters on the back). Controls: WASD stride, mouse aims torso/turret, Left Click = Railgun (charge glow, blinding cyan-white beam trail, shockwave ring, heavy recoil, camera shake, spark explosion), Space = Jump-jets (boost with fiery plumes, dust blast on landing), Q or Right Click = Orbital Strike (red targeting laser from the sky, ~1.5 s charge hum, then a massive blinding plasma beam from orbit with expanding shockwave ring, screen shake, obliterates drones in radius), Shift = dash/sprint. Esc releases the mouse.
3. Enemy spider-drones / skimmer-drones: dark metallic sculpted bodies with glowing crimson eyes/thrusters, swarm down from the canyon rim toward the beacon and the player in escalating waves, fire red plasma bolts, explode into sparks/debris. HUD: extraction timer, wave counter, hull armor, railgun heat, orbital strike cooldown, FPS. Sleek, minimal, tactical, readable (custom-styled Control nodes, no default theme look).
4. Procedural audio via AudioStreamGenerator: heavy mech footsteps, railgun charge + crack, jump-jet roar, orbital laser bass drop, drone plasma fire, wind/dust ambience. (Movie Maker records the audio too.)
5. Deterministic 25-second showcase: `-- --demo` (read via OS.get_cmdline_user_args()). Real gameplay driven by a script, seeded RNG, no input needed: drop in / stride across the twilight canyon toward the beacon, jump-jet over a ridge, lock onto a drone swarm and fire the railgun, call down the orbital strike that wipes a cluster in sparks and shockwaves, then sweep the camera out to reveal the ringed planet and canyon. Smooth cinematic camera (no jitter, no clipping into rocks, nothing blocking the action). Exactly 1500 frames at --fixed-fps 60, then quit by itself. Must look identical across runs.
6. `-- --bench`: run the same demo in real time with vsync off and print one final line `BENCH avg_fps=<x> min_fps=<y> frames=<n>` then quit. Do not run it with Movie Maker.
7. It must also survive a Web export (Godot falls back to the Compatibility renderer there, so volumetric fog/SDFGI are unavailable): detect `OS.has_feature("web")` or the rendering method and degrade gracefully (keep it good-looking with regular fog/emissive tricks), never crash. Add simple on-screen touch controls when on web with a touchscreen (left virtual stick, buttons for fire/jets/strike). Desktop Forward+ is the priority.
8. Performance: keep the demo at a solid 60 fps on this GPU at 1920x1080 (MultiMesh for debris/rocks, pooled particles, sensible shadow settings).

## Mandatory visual self-inspection
Render real frames of the demo with Movie Maker, look at them with Read, and do at least 2 full polish passes on lighting, mech silhouette and detail, railgun and orbital beam glow, canyon depth and scale, drone readability, and HUD. Be honest with yourself: if a frame looks like coder art, fix it. Check that the final 1500-frame demo has no black frames, no camera clipping, and that the railgun shot, orbital strike, mech close-up and planet reveal each read clearly.

## Deliverables (in this folder)
- project.godot with main scene, all scenes/scripts/shaders.
- export_presets.cfg with a preset named "Web": platform Web, variant/thread_support=false (single-threaded, no SharedArrayBuffer), variant/extensions_support=false, export_path "../web/index.html". Do NOT run the export yourself.
- NOTES.md: controls, architecture (files and what they do), which Godot MCP tools you used for what, the frame numbers of the best moments in the demo (for: hero wide shot, mech close-up, railgun shot, orbital strike), the BENCH line you measured, and honest known issues.
Work autonomously until it is done and polished. Do not ask questions.

## HARD TIME BUDGET
You have 25 minutes of wall clock total, started at 13:25 CST (check with `date`). Build the core game fast first (by minute ~12 it must run and the demo must render), then polish. At minute 22 stop polishing, make sure the demo renders cleanly and NOTES.md is written, and finish.
